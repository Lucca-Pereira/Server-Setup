"""Small mesh kernel. Millimetres, Y up. Every primitive returns a Mesh of loose triangles with
smooth/flat normals already decided; equal vertices are welded on export."""
import math
import numpy as np
import mapbox_earcut as earcut
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box as rect_
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely import affinity


class Mesh:
    def __init__(s, v, n, uv=None):  # v,n: (tris*3, 3)
        s.v, s.n, s.uv = np.asarray(v, float).reshape(-1, 3), np.asarray(n, float).reshape(-1, 3), uv

    def m(s, R, t=(0, 0, 0)):
        R = np.asarray(R, float)
        return Mesh(s.v @ R.T + t, s.n @ R.T, s.uv)

    def at(s, x=0, y=0, z=0): return Mesh(s.v + (x, y, z), s.n, s.uv)

    def rx(s, d): c, k = _cs(d); return s.m([[1, 0, 0], [0, c, -k], [0, k, c]])
    def ry(s, d): c, k = _cs(d); return s.m([[c, 0, k], [0, 1, 0], [-k, 0, c]])
    def rz(s, d): c, k = _cs(d); return s.m([[c, -k, 0], [k, c, 0], [0, 0, 1]])

    def scale(s, x, y, z):
        k = np.array([x, y, z], float)
        n = s.n / k
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        v = s.v * k
        if x * y * z < 0:
            v, n = v.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3), n.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3)
        return Mesh(v, n, s.uv)

    def mirror_x(s): return s.scale(-1, 1, 1)

    def __add__(s, o):
        uv = np.vstack([s.uv, o.uv]) if s.uv is not None and o.uv is not None else None
        return Mesh(np.vstack([s.v, o.v]), np.vstack([s.n, o.n]), uv)

    def bounds(s): return s.v.min(0), s.v.max(0)


def _cs(d): return math.cos(math.radians(d)), math.sin(math.radians(d))


def join(ms):
    ms = [m for m in ms if m is not None and len(m.v)]
    uv = np.vstack([m.uv for m in ms]) if all(m.uv is not None for m in ms) else None
    return Mesh(np.vstack([m.v for m in ms]), np.vstack([m.n for m in ms]), uv)


def quads(a, b, c, d, na, nb, nc, nd):
    """Rows of quads a-b-c-d, counter-clockwise."""
    v = np.stack([a, b, c, a, c, d], 1).reshape(-1, 3)
    n = np.stack([na, nb, nc, na, nc, nd], 1).reshape(-1, 3)
    return v, n


# ---------- 2D helpers ----------
def rect(x0, y0, x1, y1, r=0, seg=3):
    p = rect_(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
    return p.buffer(-r).buffer(r, quad_segs=seg) if r else p


def crect(w, h, r=0, x=0, y=0, seg=3): return rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, r, seg)


def chamfer(w, h, c, x=0, y=0):
    a, b = w / 2, h / 2
    return Polygon([(x + p, y + q) for p, q in [(a - c, -b), (a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c), (-a + c, -b)]])


def disc(r, x=0, y=0, seg=24, turn=0):
    a = np.arange(seg) * 2 * math.pi / seg + math.radians(turn)
    return Polygon(np.c_[x + r * np.cos(a), y + r * np.sin(a)])


def slot(x, y, w, h, seg=3): return crect(w, h, min(w, h) / 2 - 1e-3, x, y, seg)
def line(pts, w, cap='flat', join_='mitre'): return LineString(pts).buffer(w / 2, cap_style=cap, join_style=join_)
def polys(p): return [q for q in getattr(p, 'geoms', [p]) if isinstance(q, Polygon) and q.area > 1e-6]


def hexes(x0, y0, x1, y1, r, gap):
    """Honeycomb of holes that fit in a rectangle."""
    out, dx, dy, row, y = [], math.sqrt(3) * r + gap, 1.5 * r + gap * .866, 0, y0 + r
    while y + r <= y1 + 1e-6:
        x = x0 + dx / 2 + (dx / 2 if row % 2 else 0)
        while x + dx / 2 <= x1 + 1e-6:
            out.append(disc(r, x, y, 6, 30)); x += dx
        y += dy; row += 1
    return out


def cut(p, holes): return p.difference(unary_union(list(holes)))


# ---------- 3D primitives ----------
def _rings(poly, tol=.01):
    for ring in [poly.exterior, *poly.interiors]:
        p = np.array(ring.coords)[:-1, :2]
        q = np.roll(p, -1, 0)
        p = p[np.hypot(*(q - p).T) > tol]
        if len(p) > 2: yield p


def flat(poly, z=0):
    """A polygon as a thin decal facing +Z."""
    vs = []
    for g in polys(poly):
        rs = list(_rings(orient(g, 1), .002))
        if not rs: continue
        vs.append(_cap(rs))
    if not vs: return None
    v = np.vstack(vs); v = np.c_[v, np.full(len(v), float(z))]
    return Mesh(v, np.tile([0, 0, 1.], (len(v), 1)))


def _cap(rs):
    pts = np.vstack(rs)
    i = earcut.triangulate_float64(pts, np.cumsum([len(r) for r in rs]).astype(np.uint32)).reshape(-1, 3)
    a, b, c = pts[i[:, 0]], pts[i[:, 1]], pts[i[:, 2]]
    neg = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]) < 0
    i[neg] = i[neg][:, ::-1]
    return pts[i.reshape(-1)]


def prism(poly, h, b=0, back=True, crease=38, bottom=True):
    """Extrude a polygon from z=0 to z=h. b bevels the front edge (and the back edge, if back)."""
    V, N = [], []
    for g in polys(poly):
        rs = list(_rings(orient(g, 1)))
        ins = []
        for p in rs:
            nx = np.roll(p, -1, 0) - p
            en = np.c_[nx[:, 1], -nx[:, 0]]; en /= np.linalg.norm(en, axis=1, keepdims=True)
            pn = np.roll(en, 1, 0)
            dot = np.clip((en * pn).sum(1), -1, 1)
            mit = (en + pn) / np.maximum(1 + dot, .3)[:, None]
            ins.append(p - b * mit)
            sm = (en + pn) / (np.linalg.norm(en + pn, axis=1, keepdims=True) + 1e-9)
            soft = dot > math.cos(math.radians(crease))
            na = np.where(soft[:, None], sm, en)                       # at the start of each edge
            nb = np.where(np.roll(soft, -1)[:, None], np.roll(sm, -1, 0), en)  # at its end
            q, z = np.roll(p, -1, 0), lambda a, k: np.c_[a, np.full(len(a), float(k))]
            z0, z1 = (b if back else 0), h - b
            v, n = quads(z(p, z0), z(q, z0), z(q, z1), z(p, z1), z(na, 0), z(nb, 0), z(nb, 0), z(na, 0)); V.append(v); N.append(n)
            if b:
                i, j = ins[-1], np.roll(ins[-1], -1, 0); up = np.tile([0, 0, 1.], (len(p), 1))
                v, n = quads(z(p, z1), z(q, z1), z(j, h), z(i, h), z(na, 0), z(nb, 0), up, up); V.append(v); N.append(n)
                if back:
                    v, n = quads(z(q, z0), z(p, z0), z(i, 0), z(j, 0), z(nb, 0), z(na, 0), -up, -up); V.append(v); N.append(n)
        c = _cap(ins if b else rs)
        V.append(np.c_[c, np.full(len(c), float(h))]); N.append(np.tile([0, 0, 1.], (len(c), 1)))
        if bottom:
            c = (_cap(ins) if b and back else _cap(rs)).reshape(-1, 3, 2)[:, ::-1].reshape(-1, 2)
            V.append(np.c_[c, np.zeros(len(c))]); N.append(np.tile([0, 0, -1.], (len(c), 1)))
    return Mesh(np.vstack(V), np.vstack(N))


def plan(poly, h, b=0, **k):
    """Polygon drawn in (x, z) seen from above, extruded upwards."""
    return prism(affinity.scale(poly, 1, -1, origin=(0, 0)), h, b, **k).rx(-90)


def side(poly, w, b=0, **k):
    """Polygon drawn in (z, y), extruded towards +X."""
    return prism(affinity.scale(poly, -1, 1, origin=(0, 0)), w, b, **k).ry(90)


def rbox(w, h, d, b=1.0):
    """Centred box whose bevels are shaded as rounded."""
    b = min(b, w / 2.01, h / 2.01, d / 2.01)
    s = np.array([w, h, d]) / 2
    def pt(sg, ax): return np.array([sg[k] * (s[k] if k == ax else s[k] - b) for k in range(3)])
    def nr(sg, ax): return np.eye(3)[ax] * sg[ax]
    V, N = [], []
    def tri(p, n, out):
        if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), out) < 0: p, n = p[::-1], n[::-1]
        V.extend(p); N.extend(n)
    S = (-1, 1)
    for ax in range(3):
        u, w_ = (ax + 1) % 3, (ax + 2) % 3
        for a in S:
            c = []
            for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
                g = [0, 0, 0]; g[ax], g[u], g[w_] = a, i, j; c.append(g)
            P = [pt(g, ax) for g in c]; n = [nr(c[0], ax)] * 4
            for t in ((0, 1, 2), (0, 2, 3)): tri([P[k] for k in t], [n[k] for k in t], n[0])
        for i in S:       # edges parallel to ax
            for j in S:
                g0, g1 = [0] * 3, [0] * 3
                g0[ax], g1[ax] = -1, 1
                for g in (g0, g1): g[u], g[w_] = i, j
                P = [pt(g0, u), pt(g1, u), pt(g1, w_), pt(g0, w_)]; n = [nr(g0, u), nr(g1, u), nr(g1, w_), nr(g0, w_)]
                for t in ((0, 1, 2), (0, 2, 3)): tri([P[k] for k in t], [n[k] for k in t], n[0] + n[2])
    for i in S:
        for j in S:
            for k in S:
                g = [i, j, k]; tri([pt(g, 0), pt(g, 1), pt(g, 2)], [nr(g, 0), nr(g, 1), nr(g, 2)], np.array(g, float))
    return Mesh(V, N)


def block(x0, y0, z0, x1, y1, z1, b=1.0):
    return rbox(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0), b).at((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)


def lathe(prof, seg=32, crease=40, turn=0):
    """Revolve [(radius, y), ...] (outside of the solid on the right-hand side going up) around Y."""
    p = np.array(prof, float)
    d = np.diff(p, axis=0); en = np.c_[d[:, 1], -d[:, 0]]; en /= np.linalg.norm(en, axis=1, keepdims=True) + 1e-12
    a = np.arange(seg + 1) * 2 * math.pi / seg + math.radians(turn); C, S = np.cos(a), -np.sin(a)
    flatside = seg <= 8
    V, N = [], []
    for i in range(len(d)):
        def nn(k, e):
            if 0 <= k < len(d) and np.dot(en[k], en[e]) > math.cos(math.radians(crease)):
                m = en[k] + en[e]; return m / np.linalg.norm(m)
            return en[e]
        n0, n1 = nn(i - 1, i), nn(i + 1, i)
        f = lambda r, y, k: np.c_[r * C[k], np.full(seg, y), r * S[k]]
        A, B = np.arange(seg), np.arange(1, seg + 1)
        (r0, y0), (r1, y1) = p[i], p[i + 1]
        if flatside:
            am = (a[:-1] + a[1:]) / 2; g = lambda n, k: np.c_[n[0] * np.cos(am), np.full(seg, n[1]), -n[0] * np.sin(am)]
        else: g = lambda n, k: f(n[0], n[1], k)
        P = [f(r0, y0, A), f(r0, y0, B), f(r1, y1, B), f(r1, y1, A)]; Q = [g(n0, A), g(n0, B), g(n1, B), g(n1, A)]
        if r0 > 1e-6: V.append(np.stack([P[0], P[1], P[2]], 1).reshape(-1, 3)); N.append(np.stack([Q[0], Q[1], Q[2]], 1).reshape(-1, 3))
        if r1 > 1e-6: V.append(np.stack([P[0], P[2], P[3]], 1).reshape(-1, 3)); N.append(np.stack([Q[0], Q[2], Q[3]], 1).reshape(-1, 3))
    return Mesh(np.vstack(V), np.vstack(N))


def cyl(r, h, seg=24, b=0, turn=0):
    """Capped cylinder from y=0 to y=h."""
    if b: return lathe([(0, 0), (r - b, 0), (r, b), (r, h - b), (r - b, h), (0, h)], seg, 50, turn)
    return lathe([(0, 0), (r, 0), (r, h), (0, h)], seg, 40, turn)


def ring(r0, r1, h, seg=32, b=0):
    if b: return lathe([(r0, h - b), (r0, b), (r0 + b, 0), (r1 - b, 0), (r1, b), (r1, h - b), (r1 - b, h), (r0 + b, h), (r0, h - b)], seg, 50)
    return lathe([(r0, h), (r0, 0), (r1, 0), (r1, h), (r0, h)], seg)


def ball(rx, ry=None, rz=None, seg=20, rows=12):
    a = np.linspace(-math.pi / 2, math.pi / 2, rows + 1)
    return lathe([(max(math.cos(t), 0) if 0 < i < rows else 0, math.sin(t)) for i, t in enumerate(a)], seg, 60).scale(rx, ry or rx, rz or rx)


def spline(pts, n=8, closed=False):
    p = np.array(pts, float)
    if len(p) < 3: return p
    q = np.vstack([p[-1], p, p[0], p[1]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = q[i - 1:i + 3]
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed: out.append(p[-1])
    return np.array(out)


def tube(pts, r, seg=8, n=8, raw=False, up=None, ry=None, caps=True):
    """Sweep a circle (or an ellipse r x ry, ry along `up`) along a smooth curve."""
    c = np.array(pts, float) if raw else spline(pts, n)
    t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    f = np.zeros_like(c)
    ref = np.array(up if up is not None else ([0, 1, 0] if abs(t[0, 1]) < .9 else [1, 0, 0]), float)
    for i in range(len(c)):
        u = ref - t[i] * np.dot(ref, t[i]); f[i] = u / (np.linalg.norm(u) + 1e-9)
        if up is None: ref = f[i]
    g = np.cross(t, f)
    a = np.arange(seg + 1) * 2 * math.pi / seg
    ry = ry or r
    P = c[:, None] + g[:, None] * (r * np.cos(a))[None, :, None] + f[:, None] * (ry * np.sin(a))[None, :, None]
    M = g[:, None] * (np.cos(a) / r)[None, :, None] + f[:, None] * (np.sin(a) / ry)[None, :, None]
    M /= np.linalg.norm(M, axis=2, keepdims=True)
    ix = lambda X, i, j: X[i:len(c) - 1 + i, j:seg + j].reshape(-1, 3)
    v, nn = quads(ix(P, 0, 0), ix(P, 0, 1), ix(P, 1, 1), ix(P, 1, 0), ix(M, 0, 0), ix(M, 0, 1), ix(M, 1, 1), ix(M, 1, 0))
    # texture coordinates: round and along, one repeat per 16 mm
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))] / 16
    k = max(1, round(math.pi * (r + ry) / 16)) / seg
    U = np.stack(np.broadcast_arrays((np.arange(seg + 1) * k)[None], L[:, None]), 2)
    iu = lambda i, j: U[i:len(c) - 1 + i, j:seg + j].reshape(-1, 2)
    uv = np.stack([iu(0, 0), iu(0, 1), iu(1, 1), iu(0, 0), iu(1, 1), iu(1, 0)], 1).reshape(-1, 2)
    if np.dot(np.cross(v[1] - v[0], v[2] - v[0]), nn[0]) < 0:
        v, nn, uv = [q.reshape(-1, 3, q.shape[1])[:, ::-1].reshape(-1, q.shape[1]) for q in (v, nn, uv)]
    if caps:
        for e, sg in ((0, -1), (len(c) - 1, 1)):
            A, B = P[e, :-1], P[e, 1:]; C = np.tile(c[e], (seg, 1))
            tri = np.stack([C, A, B], 1); nn2 = np.tile(sg * t[e], (seg * 3, 1))
            if np.dot(np.cross(tri[0, 1] - tri[0, 0], tri[0, 2] - tri[0, 0]), nn2[0]) < 0: tri = tri[:, ::-1]
            v, nn = np.vstack([v, tri.reshape(-1, 3)]), np.vstack([nn, nn2])
    return Mesh(v, nn, np.vstack([uv, np.zeros((len(v) - len(uv), 2))]))


def between(a, b, r, seg=16):
    return tube([a, b], r, seg, raw=True)


def fan(hub, tip, blades, depth, sweep=28, twist=.8, rows=5, cols=4, thick=.9):
    """Blades only; spins about Y, spans y=0..depth."""
    out = []
    for k in range(blades):
        g = np.zeros((rows + 1, cols + 1, 3)); base = k * 2 * math.pi / blades
        for i in range(rows + 1):
            u = i / rows; r = hub * .97 + (tip - hub * .97) * u
            w = 2 * math.pi / blades * (.80 + .12 * u)
            for j in range(cols + 1):
                s = j / cols; th = base + math.radians(sweep) * u ** 1.4 + (s - .5) * w
                y = depth * (.5 + (s - .5) * twist * (1.1 - .35 * u) + .10 * math.sin(math.pi * s))
                g[i, j] = [r * math.cos(th), y, -r * math.sin(th)]
        dn = np.cross(np.gradient(g, axis=0), np.gradient(g, axis=1)); dn /= np.linalg.norm(dn, axis=2, keepdims=True)
        for sg in (1, -1):
            h = g + dn * sg * thick / 2; e = lambda X, a, b: X[a:rows + a, b:cols + b].reshape(-1, 3)
            o = [(0, 0), (1, 0), (1, 1), (0, 1)]
            if sg < 0: o = o[::-1]
            out.append(Mesh(*quads(*[e(h, *q) for q in o], *[e(dn * sg, *q) for q in o])))
    return join(out)


# ---------- lettering, as geometry so that it stays sharp and needs no texture ----------
_fonts = {}
def text(s, size, font='LiberationSans-Bold', track=0, z=0, align='c', shear=0, stretch=1):
    """Flat lettering facing +Z; size is the cap height in mm."""
    return flat(text2d(s, size, font, track, align, shear, stretch), z)


def text2d(s, size, font='LiberationSans-Bold', track=0, align='c', shear=0, stretch=1):
    import glob
    from fontTools.ttLib import TTFont
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    if font not in _fonts:
        f = TTFont(glob.glob(f'/usr/share/fonts/truetype/*/{font}.ttf')[0]); _fonts[font] = (f, f.getGlyphSet(), f.getBestCmap())
    f, gs, cm = _fonts[font]
    k = size / f['glyf'][cm[ord('H')]].yMax; x, out = 0, []
    for ch in s:
        g = cm.get(ord(ch), '.notdef'); pen = DecomposingRecordingPen(gs); gs[g].draw(pen)
        rs, cur = [], []
        for op, a in pen.value:
            if op == 'moveTo': cur = [a[0]]
            elif op == 'lineTo': cur.append(a[0])
            elif op == 'qCurveTo':
                a = list(a); p0 = cur[-1]
                for i in range(len(a) - 1):
                    c = a[i]; e = a[i + 1] if i == len(a) - 2 else ((a[i][0] + a[i + 1][0]) / 2, (a[i][1] + a[i + 1][1]) / 2)
                    for t in (.5, 1): cur.append(tuple((1 - t) ** 2 * p0[q] + 2 * t * (1 - t) * c[q] + t * t * e[q] for q in (0, 1)))
                    p0 = e
            elif op in ('closePath', 'endPath') and len(cur) > 2: rs.append(Polygon(cur).buffer(0))
        shp = None
        for r in sorted(rs, key=lambda r: -r.area): shp = r if shp is None else shp.symmetric_difference(r)
        if shp is not None: out.append(affinity.translate(shp, x, 0))
        x += gs[g].width + track / k
    shp = affinity.affine_transform(MultiPolygon([q for o in out for q in polys(o)]), [k * stretch, k * shear, 0, k, 0, 0])
    w = x * k * stretch
    return affinity.translate(shp, {'c': -w / 2, 'l': 0, 'r': -w}[align], 0)
