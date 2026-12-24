"""Elegoo Centauri Carbon. Local frame: x right, z towards its front, origin under the middle of the body (398 x 404 x 490)."""
from common import *

F = Frame((.3136, .722, .259), 1.5)
E = dict(machine='centauri')
SH, SH2, PRINT = '#3e3f42', '#36373a', '#bfc1c3'      # shell greys and printed line work
NOZ_Y = 372                                      # height of the nozzle tip
GZ = -52                                         # X beam at rest: towards the back, as seen through the lid
HX = -34



def logo(h):
    """Maker's lettering, left aligned: E L E G and two linked rings."""
    w, k = h * .2, h * .74
    E_ = unary_union([rect(0, 0, w, h)] + [rect(0, y, k, y + w) for y in (0, h / 2 - w / 2, h - w)]); L_ = unary_union([rect(0, 0, w, h), rect(0, 0, k, w)])
    r = h / 2; o = lambda x: disc(r, x, r, 28).difference(disc(r - w, x, r, 28))
    G_ = o(r).difference(Polygon([(r, r), (3 * r, r * .9), (3 * r, 1.75 * r)])).union(rect(r, r * .8, 2 * r - .02 * h, r * .8 + w))
    x = lambda p, d: affinity.translate(p, d * h, 0)
    return flat(unary_union([E_, x(L_, .9), x(E_, 1.74), x(G_, 2.62), x(o(r), 3.72), x(o(r), 4.52)]))


def build():
    n = Node('centauri', E); P = lambda mat, col, *m: F.put(n, mat, col, *m)
    body = chamfer(398, 404, 25).buffer(-9).buffer(9, quad_segs=4)
    x0, x1, z1 = -158, 171, 202                    # door opening
    # ---- shell ----
    P(MATTE, INK, *[cyl(15, 5, 18).at(x, 0, z) for x in (-165, 165) for z in (-165, 165)])
    P(MATTE, SH, plan(body, 72, 2.5).at(0, 4, 0))
    P(MATTE, SH, plan(body.difference(rect(-168, -172, 170, 176, 8)), 45, 1.2).at(0, 435, 0))
    inner = rect(-172, -176, 174, 179)
    corner = lambda c: body.intersection(c).difference(inner)
    P(MATTE, SH, plan(corner(rect(-200, 160, x0, 203)).union(rect(-198.9, 160, x0, 179).intersection(body).difference(rect(-172, 150, x0, 179))), 358, .8).at(0, 76.5, 0))
    P(MATTE, SH, plan(body.intersection(rect(x1, 160, 200, 203)).union(rect(174, 160, 198.9, 179).intersection(body)), 358, .8).at(0, 76.5, 0))
    for s in (-1, 1):
        P(MATTE, SH, plan(body.intersection(rect(s * 200, -203, s * 164, -170)), 358, .8).at(0, 76.5, 0))
        P(DARKM, SH2, block(s * 193, 62, -170, s * 199.3, 434, 169, .5))
        P(MATTE, INK, *[screw(5).ry(s * 90).at(s * 199, y, z) for y in (75, 242, 408) for z in (-164, 166)], screw(5).ry(s * 90).at(s * 199, 429, 0))
    P(DARKM, SH2, block(-166, 78, -202.6, 166, 434, -196, .8))
    # sloped collar and the glass lid
    cap = Polygon(body.buffer(-1).exterior)
    P(MATTE, SH, plan(cap.difference(rect(-172, -178, 172, 178, 10)), 8, 6, back=False).at(0, 480, 0))
    P(MATTE, INK, plan(rect(-173, -179, 173, 179, 12).difference(rect(-160, -166, 160, 160, 6)), 3).at(0, 483, 0))
    P(GLASS, '#050506', plan(rect(-171, -177, 171, 177, 11), 3.4, .8).at(0, 486.2, 0))
    grip = [(-13, 0), (13, 0), (13, 2), (8, 4), (5, 9), (6, 12), (11, 13), (10, 15.5), (4, 14.5), (1, 9), (-3, 3), (-13, 2)]
    P(SATIN, '#3a3a3d', side(Polygon(grip), 62, .5).at(-31, 489, 156))
    up = lambda m, x, z: m.rx(-90).at(x, 489.9, z)
    P(SATIN, '#9da0a3', up(flat(disc(4.2, seg=20).difference(disc(3.6, seg=20)).union(rect(-.4, -.6, .4, 2.4)).union(rect(-.4, -2.2, .4, -1.4))), -150, 156), *[up(flat(rect(0, 0, w, 1.3)), -142, z) for w, z in ((92, 153), (52, 156.4), (88, 160))])
    # ---- interior ----
    dark = '#242428'
    P(MATTE, dark, block(-172, 70, -178, 174, 78, 190, 1), block(-172, 78, -180, 174, 428, -176, .5), block(-173, 78, -178, -170, 428, 178, .5), block(172, 78, -178, 175, 428, 178, .5))
    P(MATTE, '#38383d', block(-150, 100, -176, -60, 170, -173, 1)); P(MATTE, INK, *[block(-144 + k * 8, 106, -173, -140 + k * 8, 164, -172.4, .2) for k in range(10)])
    P(MATTE, '#3a3a40', block(40, 330, -176, 120, 410, -172, 1)); P(MATTE, INK, *[ring(6 + 6 * k, 9 + 6 * k, 1, 28).rx(90).at(80, 370, -172) for k in range(5)])
    P(SATIN, '#f4f3ea', block(-168.8, 396, -120, -166, 404, 120, 1))                        # chamber light bar
    P(METAL, '#c6c8cc', *[cyl(4, 330, 14).at(x, 82, z) for x, z in ((-158, -120), (-158, 120), (162, 0))])      # Z screws
    P(METAL, '#c6c8cc', *[between((x, 400, -168), (x, 400, 172), 4, 14) for x in (-157, 160)])                    # Y rods
    P(MATTE, '#17171a', *[block(x - 9, 390, z - 6, x + 9, 412, z + 6, 1.5) for x in (-157, 160) for z in (-166, 170)])
    P(MATTE, INK, *[block(x, 408, -166, x + 1.4, 414, 170, .2) for x in (-149, 151)], block(-149, 408, -168, 152, 414, -166.6, .2))
    P(MATTE, '#17171a', block(-60, 79, -174, 60, 92, -140, 2))
    # ---- door ----
    dz = 197.5
    P(SATIN, INK, prism(rect(x0, 77, x1, 434).difference(rect(x0 + 12, 93, x1 - 10, 422, 3)), 3).at(0, 0, dz - 3))
    P(GLASS, '#050506', prism(rect(x0 + .8, 77.8, x1 - .8, 433.2, 1.5), 4, .8).at(0, 0, dz))
    fz = dz + 4.25; ft = lambda poly, z=0: flat(poly, fz + z)
    for y in (88, 423):
        P(SATIN, '#1f1f22', *[cyl(6.4, 1.6, 20, .5).rx(90).at(x, y, fz - .4) for x in (-130, -103)]); P(METAL, '#6b6d72', *[ring(2, 4, .4, 16).rx(90).at(x, y, fz + 1.2) for x in (-130, -103)])
    P(SATIN, '#dcdddd', text('Centauri Carbon', 5.6, stretch=1.12, align='r').at(130, 406, fz))
    trace = [(138.3, 412), (138.3, 310), (120.2, 294), (120.2, 216.4), (137, 200.5), (137, 108.5), (128, 98.4), (84.7, 98)]
    P(SATIN, '#dcdddd', ft(line(trace, 1.1)), ft(line([(120.6, 271), (122, 269), (122, 242), (120.6, 240)], 2.2)), ft(disc(1.5, 138.3, 412, 12)), ft(disc(1.5, 84.7, 98, 12)), ft(Polygon([(133, 99), (138, 99), (136.5, 103)])))
    P(SATIN, '#dcdddd', *[ft(Polygon([(132, y + 7), (132, y + 3.4), (120, y - 4), (120, y - .4)])) for y in np.arange(110, 204, 7.4)])
    lip = Polygon([(0, 0), (4, 2), (13, 4), (19, 9), (20, 15), (17, 15.5), (15, 11), (10, 8), (0, 6)])
    P(SATIN, '#38383b', plan(affinity.translate(lip, 134.5, 0), 76, 1).at(0, 212, 0).at(0, 0, fz - .2))
    P(SATIN, INK, ft(rect(133, 210, 158, 290, 6), -.05))
    # ---- front lettering, base trace with USB, side graphics ----
    zf = 202.2
    P(SATIN, PRINT, logo(11.4).at(-159.5, 450, zf))
    P(SATIN, '#1c1c1e', *[flat(Polygon([(x, 461.4), (x + 3, 461.4), (x + 8, 450), (x + 5, 450)]), zf) for x in np.arange(-94, -78, 4.4)]); P(SATIN, PRINT, flat(Polygon([(-96.5, 457), (-96.5, 450), (-92.5, 450)]), zf))
    P(SATIN, PRINT, flat(line([(-105, 25.3), (-26, 25.3), (-18, 35), (19, 35), (28, 25.3), (46, 25.3)], .8), zf), flat(disc(1.4, -105, 25.3, 10), zf))
    P(METAL, '#c3c5c9', block(-6.5, 23, 201, 7.5, 29.5, 202.8, .5)); P(SATIN, INK, block(-5.1, 24.2, 202, 6.1, 28.3, 203, .1)); P(SATIN, '#ececec', block(-4.1, 26.4, 202, 5.1, 27.8, 203.2, .1)); P(SATIN, PRINT, text('USB', 2.2).at(.5, 18, zf))
    for s in (-1, 1):
        R = lambda m: m.ry(s * 90).at(s * 199.5, 0, 0)      # drawn as seen from that side; u runs left to right
        P(SATIN, '#a9abad', R(flat(line([(-149, 419.6), (-46.5, 419.6), (-38, 410.6), (38, 410.6), (46.5, 419.6), (149, 419.6)], .9))), R(text('Centauri Carbon', 5.8, 'LiberationSans-Bold').at(0, 415, 0)), *[R(flat(disc(1.6, u, 419.6, 10))) for u in (-149, 149)])
        v = text('CREATE THE FUTURE', 11, track=-.1, stretch=.93).rz(-s * 90)
        P(SATIN, PRINT, R(v.at(-s * 155.8, 131, 0)), *[R(flat(Polygon([(-s * 144.5, y), (-s * 144.5, y + 2.6), (-s * 155.5, y + 8), (-s * 155.5, y + 5.4)]))) for y in np.arange(214, 246, 5.2)])
    P(SATIN, '#1b1b1d', block(-207, 338, 46, -198, 360, 68, 3), block(-212, 342, 50, -206, 356, 64, 2))
    # ---- tilted touch screen on its foot ----
    T = lambda m: m.rx(-24).at(105, 45, 238)
    P(MATTE, SH2, T(prism(chamfer(125, 92, 12), 11, 2).at(0, 0, -8))); P(MATTE, INK, T(prism(chamfer(121, 88, 11), 1.2, .5).at(0, 0, 2.8))); P(MATTE, '#17191b', T(flat(rect(-47, -30, 47, 38), 4.2)))
    P(SATIN, PRINT, T(logo(4.4).at(-13, -40, 4.2)))
    P(MATTE, SH2, side(Polygon([(198, 10), (228, 3), (250, 3), (226, 70), (212, 74), (198, 62)]), 92, 3).at(59, 0, 0))
    # ---- spool on the right side, runout sensor and filament tube ----
    sy, sz = 133, -50
    P(MATTE, '#2a2a2d', cyl(17, 86, 24, 2).rz(-90).at(196, sy + 9, sz), cyl(26, 6, 24, 2).rz(-90).at(198, sy + 9, sz))
    def label(M):
        rays = unary_union([line([(34 * math.cos(a), 34 * math.sin(a)), (q * math.cos(a), q * math.sin(a))], .5) for a, q in ((k * .105 + .02 * (k * 7 % 5), 58 + (k * 37 % 38)) for k in range(60)) if not (.9 < a < 2.3)])
        P(SATIN, '#dccfb8', M(flat(rays).rx(-90).at(0, 68.15, 0)), M((text('ELEGOO', 6, 'DejaVuSans-Bold').at(0, 76, 0) + text('RAPID PETG', 9).at(0, 62, 0)).rx(-90).at(0, 68.16, 0)))
    spool(F, n, lambda m: m.ry(25).rz(-90).at(205, sy, sz), '#141416', 68, 100, 82, 28, label=label)
    P(MATTE, '#1d1d1f', rbox(28, 44, 38, 4).rx(20).at(216, 304, -146), block(198, 282, -172, 204, 328, -124, 1.5))
    P(SATIN, '#e8eaec', tube([(214, 328, -152), (213, 368, -178), (205, 420, -203), (178, 452, -211), (120, 440, -204)], 2.2, 8, 9)); P(SATIN, '#141416', tube([(236, sy + 78, sz - 26), (228, 252, -104), (216, 284, -140)], .9, 6, 6))
    P(MATTE, '#1d1d1f', block(110, 430, -210, 130, 448, -200, 2))
    # ---- moving parts ----
    bed = Node('centauri_bed', {**E, 'part': 'bed', 'travel': dict(axis=[0., 1., 0.], min=-.256, max=0.)}, F.p(2, NOZ_Y, 0))
    B = lambda mat, col, *m: F.put(bed, mat, col, *[q.at(2, NOZ_Y, 0) for q in m])
    B(SPECK, '#ffffff', plan(unary_union([crect(263, 263, 5), rect(-30, 128, 30, 141, 3)]), 1.4, .3).at(0, -1.4, 0)); B(METAL, '#aeb0b5', plan(crect(260, 260, 4), 5, .6).at(0, -6.5, 0))
    B(DARKM, '#2c2c30', plan(cut(crect(272, 272, 12), [rect(-100, 14, -14, 100, 6), rect(14, 14, 100, 100, 6), rect(-100, -100, -14, -14, 6), rect(14, -100, 100, -14, 6)]), 10, 1).at(0, -18, 0))
    B(MATTE, '#1c1c1f', *[block(x - 14, -26, z - 14, x + 14, -4, z + 14, 2) for x, z in ((-150, -120), (-150, 120), (150, 0))]); B(METAL, '#c9a24c', *[cyl(8, 10, 16, 1).at(x, -34, z) for x, z in ((-160, -120), (-160, 120), (160, 0))])
    B(SATIN, '#b9bbbc', text('ELEGOO', 7, 'DejaVuSans-Bold').rx(-90).at(0, .15, 124))
    gan = Node('centauri_x_gantry', {**E, 'part': 'x_gantry', 'travel': dict(axis=F.d(0, 0, 1), min=round((-148 - GZ) / 1000, 4), max=round((108 - GZ) / 1000, 4))}, F.p(2, 400, GZ))  # the nozzle hangs 20 mm in front of the beam
    G = lambda mat, col, *m: F.put(gan, mat, col, *[q.at(2, 400, GZ) for q in m])
    G(DARKM, '#55575c', block(-146, -7, -20, 146, 7, -8, 1)); G(METAL, '#c6c8cc', block(-140, -4, -8, 140, 4, -4, .5)); G(MATTE, INK, block(-146, 9, -16, 146, 15, -14.6, .2))
    G(MATTE, '#1f1f22', *[block(s * 142, -13, -26, s * 168, 14, 18, 3) for s in (-1, 1)]); G(METAL, '#8f9196', *[cyl(7, 8, 18, 1).at(s * 150, 14, z) for s in (-1, 1) for z in (-16, 8)])
    o = (2 + HX, NOZ_Y, GZ + 20)
    head = Node('centauri_print_head', {**E, 'part': 'print_head', 'follows': 'centauri_x_gantry', 'travel': dict(axis=F.d(1, 0, 0), min=round((-128 - HX) / 1000, 4), max=round((128 - HX) / 1000, 4))}, F.p(*o))
    H = lambda mat, col, *m: F.put(head, mat, col, *[q.at(*o) for q in m])
    H(SATIN, '#2b2b2f', side(Polygon([(-22, 14), (-10, 8), (22, 8), (30, 18), (30, 66), (22, 82), (-22, 82)]), 58, 4).at(-29, 0, 0)); H(MATTE, INK, cyl(20, 1, 32).rx(90).at(0, 44, 30)); H(SATIN, '#45464b', fan(8, 18, 9, 2, rows=3, cols=2).rx(90).at(0, 44, 30.6), cyl(8, 3, 20, 1).rx(90).at(0, 44, 30))
    H(SATIN, PRINT, text('ELEGOO', 4, 'DejaVuSans-Bold').at(0, 68, 30.2)); H(METAL, '#9b9da2', rbox(18, 8, 14, 1).at(0, 8, 0)); H(METAL, '#c9a24c', lathe([(0, 0), (1, 0), (4, 5), (0, 5)], 14)); H(MATTE, '#1c1c1f', block(-18, 82, -20, 18, 92, 12, 3), block(-24, 20, -34, 24, 50, -22, 2))
    H(SATIN, '#dfe2e4', tube([(0, 90, -6), (6, 100, -20), (34, 103, -48), (66, 102, -70), (96, 100, -76)], 2.1, 8)); H(BRAID, '#ffffff', tube([(-8, 90, -10), (0, 99, -26), (30, 102, -56), (64, 100, -76), (90, 98, -84)], 4, 8, 8))
    org = Node('centauri_print_origin', {**E, 'part': 'print_origin', 'follows': 'centauri_bed', 'buildVolume': [.256, .256, .256], 'buildVolumeAxes': 'along printerAxes x, z (up), y', 'printerAxes': dict(x=F.d(1, 0, 0), y=F.d(0, 0, -1), z=[0., 1., 0.])}, F.p(2, NOZ_Y, 0))
    return [n, bed, gan, head, org]
