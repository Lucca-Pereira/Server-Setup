import * as THREE from './vendor/three.bundle.js';
import { printing } from './printing.js';

const $ = (id) => document.getElementById(id);
const tags = [...document.querySelectorAll('#tags button')];
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const NAMES = { server: 'Server', ender: 'Ender-3 V3 SE', centauri: 'Centauri Carbon' };
let open = null; // the machine whose panel is showing
let printers = null;
let vitals = null;
let plugs = null; // stays null for everyone but the owner
let asking = null; // the machine whose switch-off waits for a second press
let switching = null;

// ---------- links ----------
// On the LAN each service has its own port. Over Tailscale's HTTPS it has another.
const sameHost = ({ ports }) =>
  `${location.protocol}//${location.hostname}:${ports[location.protocol.slice(0, -1)]}/`;

// ---------- panel ----------
const el = (tag, props = {}, ...kids) => {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...kids);
  return node;
};
const go = (href, text, plain) =>
  el('a', { href, className: plain ? 'go plain' : 'go', textContent: text, target: '_blank', rel: 'noopener' });
const note = (text) => el('p', { className: 'note', textContent: text });

// ---------- print progress ----------
const JOB_TROUBLE = {
  'no-key': 'Progress needs an OctoPrint key in octoprint.secrets.',
  key: 'OctoPrint refused the key in octoprint.secrets.',
  octoprint: 'OctoPrint isn’t sending its progress.',
  printer: 'The printer isn’t sending its progress.',
};
const HOT = 50; // °C: below this it's safe to stop the hot end's fan
const time = (s) => (s < 60 ? 'under a minute' : `${s >= 3600 ? `${Math.floor(s / 3600)} h ` : ''}${Math.floor(s / 60) % 60} min`);
const percent = (job) => (job?.busy && typeof job.percent === 'number' ? Math.floor(job.percent) : null);

function jobPanel(job) {
  if (!job) return [];
  if (job.error) return [note(JOB_TROUBLE[job.error] ?? JOB_TROUBLE.octoprint)];
  if (!job.connected) return [note('OctoPrint isn’t connected to the printer.')];
  const heat = [['Nozzle', job.nozzle], ['Bed', job.bed]].filter(([, t]) => typeof t === 'number').map(([n, t]) => `${n} ${Math.round(t)}°`);
  const warm = heat.length ? [el('p', { className: 'note', textContent: heat.join(' · ') })] : [];
  if (!job.busy) return [el('p', { className: 'job', textContent: job.finished ? 'Print finished' : 'Ready, nothing printing' }), ...warm];
  const layer = job.layers ? ` · layer ${job.layer} of ${job.layers}` : '';
  const left = typeof job.left === 'number' ? ` · ${time(job.left)} left` : '';
  return [el('p', { className: 'job', textContent: job.file ?? 'Printing' }), meter('Done', Math.floor(job.percent ?? 0)),
    note(job.paused ? `Paused${layer}` : `Printing${layer}${left}`), ...warm];
}

function cutWarning(name) {
  const job = printers?.[name]?.job;
  if (job?.busy) return 'It’s printing! Cutting the power ruins the print and stops the fan that cools the hot end.';
  if (job?.connected && job.nozzle >= HOT) return `The nozzle is still at ${Math.round(job.nozzle)}°. Let it cool below ${HOT}° first.`;
  if (job?.connected && typeof job.nozzle === 'number') return 'Nothing is printing and the nozzle is cool, so this is safe.';
  return 'I can’t tell if it’s printing. Only cut the power if the print is done and the nozzle has cooled.';
}

function printerPanel(name) {
  const p = printers?.[name];
  if (!p) return [note(printers === false ? 'The HUD server is not answering.' : 'Checking the printer…')];
  const url = name === 'ender' ? sameHost(p) : p.url;
  if (p.up) return [...jobPanel(p.job), go(url, percent(p.job) === null ? 'Print something' : name === 'ender' ? 'Open OctoPrint' : 'Open the printer')];
  if (name === 'ender')
    return [note('OctoPrint is not running. Start its container, then come back here.'), go(url, 'Try it anyway', true)];
  if (!url) return [note('I don’t know this printer’s address. Set CENTAURI_IP in docker-compose.yml.')];
  return [note('The printer is off, or its address has just changed. A new address can take a few minutes to show up.'),
    go(url, 'Try it anyway', true)];
}

// ---------- plugs ----------
const PLUG_TROUBLE = {
  'no-login': 'The plugs need your TP-Link login in tapo.secrets.',
  login: 'The plug refused the login. Check tapo.secrets, and Third-Party Compatibility in the Tapo app.',
  'wrong-device': 'Another device now has this plug’s address, so it is locked.',
};
const press = (text, onclick, plain) =>
  el('button', { className: plain ? 'go plain' : 'go', textContent: text, onclick, disabled: !!switching });

function plugPanel(name) {
  const p = plugs?.[name];
  if (!p) return [];
  if (p.error) return [note(PLUG_TROUBLE[p.error] ?? 'The smart plug isn’t answering.')];
  const facts = [`Plug ${p.on ? 'on' : 'off'}`];
  if (typeof p.watts === 'number') facts.push(`${p.watts.toFixed(1)} W`);
  if (typeof p.today === 'number') facts.push(`${p.today.toFixed(2)} kWh today`);
  const line = el('p', { className: 'plug', textContent: facts.join(' · ') });
  if (!p.canSwitch) return [line];
  if (switching === name) return [line, press('Switching…', null, true)];
  if (!p.on) return [line, press('Turn on', () => flip(name, true), true)];
  if (asking !== name) return [line, press('Turn off', () => { asking = name; draw(); }, true)];
  return [line, note(cutWarning(name)),
    press('Cut the power', () => flip(name, false)), press('Keep it on', () => { asking = null; draw(); }, true)];
}

async function flip(name, on) {
  asking = null;
  switching = name;
  draw();
  try {
    const r = await fetch(`api/plugs/${name}`, { method: 'POST', signal: AbortSignal.timeout(30000),
      headers: { 'Content-Type': 'application/json', 'X-Desk-Hud': '1' }, body: JSON.stringify({ on, confirmed: !on }) });
    const facts = await r.json();
    if (plugs) plugs[name] = { canSwitch: true, ...facts };
  } catch { if (plugs) plugs[name] = { canSwitch: true, error: 'unreachable' }; }
  switching = null;
  draw();
}

function meter(label, value, unit = '%') {
  if (typeof value !== 'number') return '';
  const fill = el('span');
  fill.style.transform = `scaleX(${Math.min(value, 100) / 100})`;
  return el('div', { className: 'meter' }, label, el('div', { className: 'bar' }, fill),
    el('b', { textContent: `${Math.round(value)}${unit}` }));
}

function serverPanel() {
  const home = printers ? [go(sameHost(printers.homepage), 'Open Homepage', !!vitals)] : [];
  if (vitals === false) return [note('Live processes need Glances, and it isn’t answering.'), ...home];
  if (!vitals) return [note('Reading processes…'), ...home];
  const head = el('tr', {}, el('th', { textContent: `${vitals.count} processes` }),
    el('th', { textContent: 'CPU', title: '100% is one full core' }), el('th', { textContent: 'RAM' }));
  const rows = vitals.processes.map((p) => el('tr', {}, el('td', { textContent: p.name, title: `${p.name} (${p.pid}, ${p.user})` }),
    el('td', { textContent: `${p.cpu.toFixed(1)}%` }), el('td', { textContent: `${p.mem.toFixed(1)}%` })));
  return [
    el('div', { className: 'meters' }, meter('CPU', vitals.cpu), meter('RAM', vitals.mem), meter('GPU', vitals.gpu), meter('Temp', vitals.temp, '°')),
    ...home, el('table', {}, el('thead', {}, head), el('tbody', {}, ...rows)),
  ];
}

function draw() {
  for (const t of tags) {
    const up = t.dataset.machine === 'server' ? printers : printers?.[t.dataset.machine]?.up;
    t.classList.toggle('up', !!up);
    t.setAttribute('aria-expanded', t.dataset.machine === open);
    t.title = up ? 'Online' : 'Offline';
    const done = percent(printers?.[t.dataset.machine]?.job);
    const label = NAMES[t.dataset.machine] + (done === null ? '' : ` · ${done}%`);
    if (t.lastChild.data !== label) t.lastChild.data = label;
  }
  $('panel').hidden = !open;
  if (!open) return;
  $('panel').dataset.machine = open;
  $('title').textContent = NAMES[open];
  // Rebuilding a link while it's focused or pressed would lose the click, so keep it if nothing changed.
  const fresh = el('div', {}, ...(open === 'server' ? serverPanel() : printerPanel(open)), ...plugPanel(open));
  const now = [...$('content').children];
  [...fresh.children].forEach((kid, i) => {
    if (!now[i]) $('content').append(kid);
    else if (!now[i].isEqualNode(kid)) now[i].replaceWith(kid);
    now[i] = null;
  });
  now.forEach((extra) => extra?.remove());
}

function show(machine) {
  const from = open;
  open = machine;
  asking = null;
  $('content').replaceChildren();
  draw();
  if (machine) { $('panel').focus({ preventScroll: true }); if (machine === 'server') readVitals(); readPlugs(); }
  else if (from) tags.find((t) => t.dataset.machine === from).focus({ preventScroll: true });
  aim();
}
for (const t of tags) t.onclick = () => show(t.dataset.machine === open ? null : t.dataset.machine);
$('close').onclick = () => show(null);
addEventListener('keydown', (e) => { if (e.key === 'Escape' && open) show(null); });

// ---------- live data ----------
const get = async (path) => {
  const r = await fetch(path, { signal: AbortSignal.timeout(15000) });
  if (!r.ok) throw new Error(r.status);
  return r.json();
};
async function readPrinters() {
  try { printers = await get('api/printers'); } catch { printers = false; }
  stage?.show(printers);
  for (const name in shapes) readShape(name, printers?.[name]?.job);
  draw();
}
async function readShape(name, job) {
  const id = (job?.busy || job?.finished || job?.percent >= 100) ? job.shape ?? null : null;
  if (id === shapes[name].id) return;
  const mine = shapes[name] = { id, bytes: null };
  stage?.shape(name, null);
  if (!id) return;
  try {
    const r = await fetch(`api/shape/${id}`, { signal: AbortSignal.timeout(180000) });
    if (!r.ok) throw new Error(r.status);
    const bytes = await r.arrayBuffer();
    if (shapes[name] !== mine) return; // another print started meanwhile
    mine.bytes = bytes;
    stage?.shape(name, bytes);
  } catch (error) { console.warn('Showing a stand-in, since the object could not be read:', error); }
}
let reading = false;
async function readVitals() {
  if (reading) return;
  reading = true;
  try { vitals = await get('api/vitals'); } catch { vitals = false; }
  reading = false;
  if (open === 'server') draw();
}
async function readPlugs() {
  if (switching) return;
  let fresh = null;
  try { fresh = await get('api/plugs'); } catch { /* not the owner, or no plug service */ }
  if (switching) return; // a press during the read knows better
  plugs = fresh;
  if (open) draw();
}
readPrinters();
setInterval(() => document.hidden || !open || readPlugs(), 5000);
setInterval(() => document.hidden || readPrinters(), 5000);
setInterval(() => document.hidden || open !== 'server' || readVitals(), 2000);

// ---------- 3D ----------
let aim = () => {};
let stage = null; // the prints on the 3D printers
const shapes = { ender: { id: null, bytes: null }, centauri: { id: null, bytes: null } }; // the real objects
try { await desk(); } catch (error) {
  console.warn('Showing the plain menu, since the 3D view could not start:', error);
  document.body.classList.add('flat');
  $('scene').hidden = true;
}
$('loading').hidden = true;

async function desk() {
  const renderer = new THREE.WebGLRenderer({ canvas: $('scene'), antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  const scene = new THREE.Scene();
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new THREE.RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.45;
  const sun = new THREE.DirectionalLight('#fff2dd', 2.4);
  sun.position.set(2.2, 3.4, 2.4);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.normalBias = 0.004;
  Object.assign(sun.shadow.camera, { left: -1.6, right: 1.6, top: 1.6, bottom: -1.6, near: 0.5, far: 8 });
  const rim = new THREE.DirectionalLight('#8fb4ff', 1.4); // picks the black machines out of the background
  rim.position.set(-2, 2, -2.5);
  scene.add(sun, sun.target, rim);

  const model = (await new THREE.GLTFLoader().loadAsync('desk.glb')).scene;
  scene.add(model);
  const machines = {};
  const fans = [];
  for (const node of [...model.children]) {
    const { machine, spin } = node.userData;
    (machines[machine] ??= []).push(node);
    if (spin) fans.push({ node, axis: new THREE.Vector3(...spin), rest: node.quaternion.clone(), angle: 0 });
    node.traverse((o) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; o.material = o.material.clone(); } });
  }
  const boxOf = (nodes) => nodes.reduce((b, n) => b.expandByObject(n), new THREE.Box3());
  const boxes = Object.fromEntries(Object.entries(machines).map(([k, n]) => [k, boxOf(n)]));
  const all = boxOf([model]);
  const tone = (m) => getComputedStyle(document.body).getPropertyValue(`--${m}`).trim();
  stage = printing(scene, machines, { ender: tone('ender'), centauri: tone('centauri') });
  stage.show(printers);
  for (const [name, { bytes }] of Object.entries(shapes)) if (bytes) stage.shape(name, bytes);
  sun.target.position.copy(all.getCenter(new THREE.Vector3()));
  const floor = new THREE.Mesh(new THREE.CircleGeometry(1.7, 64), new THREE.ShadowMaterial({ opacity: 0.35 }));
  floor.rotation.x = -Math.PI / 2;
  floor.position.set(sun.target.position.x, all.min.y - 0.001, sun.target.position.z);
  floor.receiveShadow = true;
  scene.add(floor);

  const camera = new THREE.PerspectiveCamera(32, 1, 0.05, 30);
  const controls = new THREE.OrbitControls(camera, renderer.domElement);
  Object.assign(controls, { enableDamping: !calm, maxPolarAngle: 1.5, minDistance: 0.7, maxDistance: 9 });

  // Right-drag (or two fingers) slides the view. Its centre stays near the desk, so the model can't get lost.
  const reach = all.clone().expandByScalar(0.3);
  const slid = new THREE.Vector3();
  const keepNear = () => {
    slid.copy(controls.target);
    reach.clampPoint(controls.target, controls.target);
    camera.position.add(controls.target).sub(slid);
  };

  // ---------- camera ----------
  // Each view: what to frame, and from where. The desk opens toward +X and +Z.
  const top = all.clone();
  top.min.y = Math.min(boxes.server.min.y, boxes.ender.min.y) - 0.25;
  const VIEWS = { all: [top, [0.75, 0.62, 1]], server: [boxes.server, [0.8, 0.35, 1]], ender: [boxes.ender, [1, 0.45, 0.45]], centauri: [boxes.centauri, [-0.3, 0.35, 1]] };
  const goal = { at: new THREE.Vector3(), from: new THREE.Vector3(), moving: false };
  const corner = new THREE.Vector3();
  aim = (snap = false) => {
    const [box, dir] = VIEWS[open ?? 'all'];
    const phone = innerWidth <= 700;
    const free = { w: innerWidth, h: innerHeight };
    if (open) { if (phone) free.h *= 0.42; else free.w -= 420; }
    camera.setViewOffset(innerWidth, innerHeight, (innerWidth - free.w) / 2, (innerHeight - free.h) / 2, innerWidth, innerHeight);
    box.getCenter(goal.at);
    // Step back until every corner of the box is inside the free part of the screen.
    const probe = camera.clone();
    const spill = open ? 1 : 1.1; // the L leaves the corners of its own box empty
    const away = new THREE.Vector3(...dir).normalize();
    let far = 0.8;
    for (; far < 9; far += 0.05) {
      probe.position.copy(goal.at).addScaledVector(away, far);
      probe.lookAt(goal.at);
      probe.clearViewOffset();
      probe.updateMatrixWorld();
      let fits = true;
      for (let i = 0; i < 8 && fits; i++) {
        corner.set(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).project(probe);
        fits = Math.abs(corner.x) * innerWidth < free.w * 0.94 * spill && Math.abs(corner.y) * innerHeight < free.h * 0.86 * spill;
      }
      if (fits) break;
    }
    goal.from.copy(goal.at).addScaledVector(away, far);
    goal.moving = true;
    if (snap === true || calm) { camera.position.copy(goal.from); controls.target.copy(goal.at); goal.moving = false; }
  };
  controls.addEventListener('start', () => { goal.moving = false; });

  // ---------- pointing ----------
  const ray = new THREE.Raycaster();
  const at = new THREE.Vector2();
  const pick = (e) => {
    at.set((e.clientX / innerWidth) * 2 - 1, 1 - (e.clientY / innerHeight) * 2);
    ray.setFromCamera(at, camera);
    let best = null; // boxes are quick, and forgiving for thin parts like the Ender's frame
    let near = Infinity;
    for (const m of Object.keys(NAMES)) {
      const hit = ray.ray.intersectBox(boxes[m], corner);
      if (hit && hit.distanceTo(camera.position) < near) { near = hit.distanceTo(camera.position); best = m; }
    }
    return best;
  };
  let lit = null;
  const light = (m) => {
    if (m === lit) return;
    lit = m;
    renderer.domElement.style.cursor = m ? 'pointer' : 'grab';
    for (const k of Object.keys(NAMES)) for (const n of machines[k])
      n.traverse((o) => { if (o.isMesh) { o.material.emissive.set(getComputedStyle(document.body).getPropertyValue(`--${k}`)); o.material.emissiveIntensity = k === m ? 0.16 : 0; } });
    for (const t of tags) t.classList.toggle('lit', t.dataset.machine === m);
  };
  let down = null;
  const view = renderer.domElement;
  view.addEventListener('pointerdown', (e) => { down = e.isPrimary && e.button === 0 ? [e.clientX, e.clientY] : null; });
  view.addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse' && !e.buttons) light(pick(e)); });
  view.addEventListener('pointerleave', () => light(null));
  view.addEventListener('pointerup', (e) => {
    if (down && Math.hypot(e.clientX - down[0], e.clientY - down[1]) < 8) show(pick(e));
    down = null;
  });
  for (const t of tags) {
    t.onpointerenter = t.onfocus = () => light(t.dataset.machine);
    t.onpointerleave = t.onblur = () => light(null);
  }

  // ---------- loop ----------
  const resize = () => {
    renderer.setSize(innerWidth, innerHeight, false);
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    aim(true);
  };
  addEventListener('resize', resize);
  resize();
  light(null);
  const spot = new THREE.Vector3();
  let last = performance.now();
  renderer.setAnimationLoop((t) => {
    const dt = Math.min((t - last) / 1000, 0.1);
    last = t;
    if (goal.moving) {
      const k = 1 - Math.exp(-dt * 5);
      camera.position.lerp(goal.from, k);
      controls.target.lerp(goal.at, k);
      if (camera.position.distanceTo(goal.from) < 0.002) goal.moving = false;
    }
    controls.update();
    keepNear();
    stage.step(dt, calm);
    if (!calm) for (const f of fans) { // the busier the CPU, the faster they turn
      f.angle += dt * (4 + ((vitals && vitals.cpu) || 0) * 0.12);
      f.node.quaternion.setFromAxisAngle(f.axis, f.angle).multiply(f.rest);
    }
    renderer.render(scene, camera);
    const placed = [];
    for (const tag of tags) {
      const box = boxes[tag.dataset.machine];
      box.getCenter(spot).setY(box.max.y + 0.03).project(camera);
      const w = tag.offsetWidth; const h = tag.offsetHeight;
      let x = Math.min(Math.max((spot.x + 1) / 2 * innerWidth - w / 2, 8), innerWidth - w - 12);
      let y = Math.min(Math.max((1 - spot.y) / 2 * innerHeight - h, 8), innerHeight - h - 12);
      for (const p of placed) if (Math.abs(p.x - x) < (p.w + w) / 2 + 8 && Math.abs(p.y - y) < h + 8 && x < p.x + p.w + 8 && p.x < x + w + 8) y = p.y > h + 20 ? p.y - h - 10 : p.y + h + 10;
      placed.push({ x, y, w });
      tag.style.transform = `translate(${x}px, ${y}px)`;
      tag.style.visibility = open ? 'hidden' : 'visible';
    }
  });
}
