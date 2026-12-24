import * as THREE from './vendor/three.bundle.js';
import { Shape } from './shape.js';

// Shows a print on the 3D printers: the object grows, and the bed, gantry and head follow it.
// The height and progress are real. The object is too when its file can be read (shape.js);
// otherwise a vase stands in for it.
const SLICES = 90;
const POINTS = 60;
const RADIUS = 0.032;
const TURN = 1.1; // how far the shape twists on its way up
const SPEED = 1.5; // radians per second around the vase
const PACE = 0.05; // metres per second along the real object's outline

const outline = (a) => RADIUS * (1 + 0.13 * Math.cos(5 * a));
const taper = (k) => 1 - 0.28 * Math.sin(k * Math.PI * 0.85);

/** A twisted vase, one unit tall, whose triangles are stored from the bottom up. */
function vase() {
  const at = [];
  const faces = [];
  for (let s = 0; s <= SLICES; s++) for (let p = 0; p < POINTS; p++) {
    const a = (p / POINTS) * 2 * Math.PI;
    const r = outline(a) * taper(s / SLICES);
    const turn = a + (s / SLICES) * TURN;
    at.push(r * Math.cos(turn), s / SLICES, -r * Math.sin(turn));
  }
  for (let s = 0; s < SLICES; s++) for (let p = 0; p < POINTS; p++) {
    const a = s * POINTS + p;
    const b = s * POINTS + (p + 1) % POINTS;
    faces.push(a, b, b + POINTS, a, b + POINTS, a + POINTS);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(at, 3));
  g.setIndex(faces);
  g.computeVertexNormals();
  return g;
}

function lid() {
  const at = [0, 0, 0];
  const faces = [];
  for (let p = 0; p < POINTS; p++) {
    const a = (p / POINTS) * 2 * Math.PI;
    at.push(outline(a) * Math.cos(a), 0, -outline(a) * Math.sin(a));
    faces.push(0, p + 1, (p + 1) % POINTS + 1);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(at, 3));
  g.setIndex(faces);
  g.computeVertexNormals();
  return g;
}

const V = (a) => new THREE.Vector3(...a);

class Printer {
  constructor(scene, nodes, colour, bedRises) {
    const part = (name) => {
      const node = nodes.find((n) => n.userData.part === name);
      if (!node) throw new Error(`the model has no ${name}`);
      const { travel } = node.userData;
      return { node, rest: node.position.clone(), axis: travel && V(travel.axis), min: travel?.min, max: travel?.max, now: 0, goal: 0 };
    };
    this.bed = part('bed');
    this.gantry = part('x_gantry');
    this.head = part('print_head');
    const origin = part('print_origin').node;
    this.origin = origin.position.clone();
    this.tall = origin.userData.buildVolume[1];
    this.x = V(origin.userData.printerAxes.x);
    this.y = V(origin.userData.printerAxes.y);
    this.bedRises = bedRises; // the Centauri lowers its bed; the Ender lifts its gantry
    this.angle = 0;

    // Behind the Centauri's dark glass the object needs some light of its own.
    const material = new THREE.MeshStandardMaterial({ color: colour, roughness: 0.5, emissive: colour, emissiveIntensity: bedRises ? 0.3 : 0 });
    this.body = new THREE.Mesh(vase(), material);
    this.lid = new THREE.Mesh(lid(), material);
    this.object = new THREE.Group();
    this.object.add(this.body, this.lid);
    this.object.visible = false;
    for (const m of [this.body, this.lid]) m.castShadow = m.receiveShadow = true;
    scene.add(this.object);

    const filament = nodes.find((n) => n.userData.part === 'filament');
    if (filament) { // a fixed curve in the model: while the head moves, a straight one takes its place
      const look = [];
      filament.traverse((o) => { if (o.isMesh) look.push(o.material); });
      this.strand = new THREE.Mesh(new THREE.CylinderGeometry(0.0009, 0.0009, 1, 6), look[0]);
      this.strand.visible = false;
      this.spool = V(filament.userData.to);
      this.inlet = filament.position.clone().sub(this.head.rest);
      this.filament = filament;
      scene.add(this.strand);
    }
  }

  /** The bytes of the real object, or null for the vase. */
  setShape(buffer) {
    if (this.shape) { this.object.remove(this.shape.walls, this.shape.flats); this.shape.dispose(); }
    this.shape = null;
    if (buffer) {
      const material = this.body.material.clone();
      material.side = THREE.DoubleSide;
      this.shape = new Shape(buffer, material);
      this.object.add(this.shape.walls, this.shape.flats);
    }
    this.body.visible = this.lid.visible = !this.shape;
  }

  /** job: what /api/printers says, or null when nothing is known. */
  show(job) {
    const share = job?.layers ? job.layer / job.layers : (job?.percent ?? 0) / 100;
    this.done = !!job && !job.busy && (job.finished || job.percent >= 100);
    this.active = !!job?.busy;
    this.moving = this.active && !job.paused;
    const height = (job?.height ?? (job?.layers ? job.layers * 0.2 : 50)) / 1000;
    this.height = Math.min(Math.max(height, 0.004), this.tall);
    // How far into the real object: the Ender tells its place in the file, the Centauri its layer.
    this.file = this.done ? 1 : job?.layers ? job.layer / job.layers : (job?.percent ?? 0) / 100;
    this.share = this.done ? 1 : Math.min(Math.max(share || 0, 0), 1);
  }

  step(dt, calm) {
    const { bed, gantry, head } = this;
    const slice = Math.floor(this.share * SLICES);
    const level = slice / SLICES;
    const top = this.shape ? this.shape.grow(this.file) : level * this.height;
    this.object.visible = (this.active || this.done) && (top > 0);
    if (this.active) {
      if (this.moving && !calm) this.angle += dt * SPEED;
      const r = outline(this.angle) * taper(level);
      const turn = this.angle + level * TURN;
      const [u, v] = this.shape ? this.shape.trace(this.moving && !calm ? dt * PACE : 0) : [r * Math.cos(turn), r * Math.sin(turn)];
      const spot = this.origin.clone().addScaledVector(this.x, u).addScaledVector(this.y, v);
      const reach = spot.clone().sub(head.rest);
      head.goal = reach.dot(head.axis);
      if (this.bedRises) { // the head goes everywhere, the bed only down
        gantry.goal = reach.dot(gantry.axis);
        bed.goal = -top;
      } else { // the bed brings the spot under the nozzle
        gantry.goal = this.origin.y - head.rest.y + top;
        bed.goal = head.rest.clone().addScaledVector(head.axis, head.goal).sub(spot).dot(bed.axis);
      }
    } else {
      head.goal = 0;
      gantry.goal = this.done && !this.bedRises ? Math.min(top + 0.01, gantry.max) : 0;
      bed.goal = this.done && this.bedRises ? -top : 0;
    }
    const near = calm ? 1 : 1 - Math.exp(-dt * 6);
    for (const p of [bed, gantry, head]) {
      p.now += (Math.min(Math.max(p.goal, p.min), p.max) - p.now) * near;
      p.node.position.copy(p.rest).addScaledVector(p.axis, p.now);
    }
    head.node.position.addScaledVector(gantry.axis, gantry.now); // the head rides on the gantry

    this.object.position.copy(this.origin).addScaledVector(bed.axis, bed.now);
    this.object.rotation.y = Math.atan2(-this.x.z, this.x.x);
    this.body.scale.y = this.height;
    this.body.geometry.setDrawRange(0, slice * POINTS * 6);
    this.lid.position.y = top;
    this.lid.rotation.y = level * TURN;
    this.lid.scale.setScalar(taper(level));

    if (this.strand) {
      const moved = Math.abs(head.now) + Math.abs(gantry.now) > 0.001;
      this.filament.visible = !moved;
      this.strand.visible = moved;
      const from = this.inlet.clone().add(head.node.position);
      const line = this.spool.clone().sub(from);
      this.strand.scale.y = line.length();
      this.strand.position.copy(from).addScaledVector(line, 0.5);
      this.strand.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), line.normalize());
    }
  }
}

/** Returns { show(printers), step(seconds, calm) }. A model without moving parts simply stays still. */
export function printing(scene, machines, colours) {
  const all = {};
  for (const [name, bedRises] of [['ender', false], ['centauri', true]]) {
    try { all[name] = new Printer(scene, machines[name], colours[name], bedRises); } catch (e) { console.warn(`${name}:`, e.message); }
  }
  // The Centauri is dark inside, so its lamp comes on with the print.
  const lamp = new THREE.PointLight('#fff4e0', 0, 0.6, 1.5);
  if (all.centauri) { lamp.position.copy(all.centauri.origin).add(new THREE.Vector3(0.05, 0.06, 0.1)); scene.add(lamp); }
  const glass = [];
  for (const n of machines.centauri ?? []) n.traverse((o) => {
    if (o.isMesh && o.material.transparent && o.material.opacity < 1) glass.push([o.material, o.material.opacity]);
  });
  const show = (printers) => {
    for (const [name, p] of Object.entries(all)) p.show(printers?.[name]?.up ? printers[name].job : null);
    const lit = !!(all.centauri?.active || all.centauri?.done);
    lamp.intensity = lit ? 0.6 : 0;
    for (const [material, opacity] of glass) material.opacity = lit ? opacity * 0.3 : opacity; // the real glass is nearly black
  };
  show(null);
  const shape = (name, buffer) => all[name]?.setShape(buffer);
  return { show, shape, step: (dt, calm) => Object.values(all).forEach((p) => p.step(dt, calm)) };
}
