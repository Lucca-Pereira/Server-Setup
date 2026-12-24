import * as THREE from './vendor/three.bundle.js';

// The real object, from the bytes app/shape.py packs. Units there are 0.01 mm; here metres, with y up.
const UNIT = 1e-5;

/** Each segment becomes one rectangle: four corners, two triangles. */
function rectangles(count, corners) {
  const at = new Float32Array(count * 12);
  const out = new Float32Array(count * 12);
  const faces = new Uint32Array(count * 6);
  for (let i = 0; i < count; i++) {
    corners(i, at, out, i * 12);
    faces.set([0, 1, 2, 0, 2, 3].map((n) => i * 4 + n), i * 6);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(at, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(out, 3));
  g.setIndex(new THREE.BufferAttribute(faces, 1));
  return g;
}

export class Shape {
  constructor(buffer, material) {
    const size = new DataView(buffer).getUint32(0, true);
    const head = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 4, size)));
    this.groups = head.groups.map(([low, high, end, walls, flats]) => ({ low: low / 1000, high: high / 1000, end, walls, flats }));
    const { walls, flats } = this.groups.at(-1);
    this.lines = new Int16Array(buffer, 4 + size, walls * 4);
    const level = new Int16Array(buffer, 4 + size + walls * 8, flats * 4);

    let g = 0;
    const wall = rectangles(walls, (i, at, out, o) => {
      while (i >= this.groups[g].walls) g++;
      const { low, high } = this.groups[g];
      const [x0, y0, x1, y1] = this.segment(i);
      at.set([x0, low, -y0, x1, low, -y1, x1, high, -y1, x0, high, -y0], o);
      const long = Math.hypot(x1 - x0, y1 - y0) || 1; // the outside is on the right of the line
      for (let c = 0; c < 12; c += 3) out.set([(y1 - y0) / long, 0, (x1 - x0) / long], o + c);
    });
    g = 0;
    const flat = rectangles(flats, (i, at, out, o) => {
      while (i >= this.groups[g].flats) g++;
      const { high } = this.groups[g];
      const [x0, y0, x1, y1] = level.subarray(i * 4, i * 4 + 4);
      const long = Math.hypot(x1 - x0, y1 - y0) || 1;
      const w = (head.width * 55) / long; // a little over half a line, so neighbours touch
      const sx = (y1 - y0) * w;
      const sy = -(x1 - x0) * w;
      at.set([x0 + sx, 0, -y0 - sy, x1 + sx, 0, -y1 - sy, x1 - sx, 0, -y1 + sy, x0 - sx, 0, -y0 + sy].map((v) => v * UNIT), o);
      for (let c = 0; c < 12; c += 3) { at[o + c + 1] = high; out.set([0, 1, 0], o + c); }
    });
    this.walls = new THREE.Mesh(wall, material);
    this.flats = new THREE.Mesh(flat, material);
    for (const m of [this.walls, this.flats]) m.castShadow = m.receiveShadow = true;
    this.along = 0;
    this.on = -1;
  }

  segment(i) {
    return [0, 1, 2, 3].map((n) => this.lines[i * 4 + n] * UNIT);
  }

  /** Show what is printed once this share of the file is done. Returns the height reached. */
  grow(share) {
    const at = this.groups.findIndex((g) => g.end > share);
    this.now = share >= 1 || at < 0 ? this.groups.length : at;
    const last = this.groups[this.now - 1];
    this.walls.geometry.setDrawRange(0, (last?.walls ?? 0) * 6);
    this.flats.geometry.setDrawRange(0, (last?.flats ?? 0) * 6);
    return last?.high ?? 0;
  }

  /** Where the head is, following the outline of the layer being printed: [x, y] from the bed's centre. */
  trace(metres) {
    const n = Math.min(this.now, this.groups.length - 1);
    const first = n ? this.groups[n - 1].walls : 0;
    const end = this.groups[n].walls;
    if (end <= first) return [0, 0];
    if (this.on !== n) { this.on = n; this.at = first; this.along = 0; }
    this.along += metres;
    for (;;) {
      const [x0, y0, x1, y1] = this.segment(this.at);
      const long = Math.hypot(x1 - x0, y1 - y0);
      if (this.along <= long) { const k = long ? this.along / long : 0; return [x0 + (x1 - x0) * k, y0 + (y1 - y0) * k]; }
      this.along -= long;
      this.at = this.at + 1 < end ? this.at + 1 : first;
      if (long === 0 && this.at === first) return [x0, y0];
    }
  }

  dispose() { this.walls.geometry.dispose(); this.flats.geometry.dispose(); }
}
