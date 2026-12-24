"""Home server: a printed, bolted frame. Local frame: x right (seen from the graphics card), z towards the viewer."""
from common import *

# All dimensions below were measured from the photos with solved camera positions (front, left, right and back view).
F = Frame((-.3044, .722, .2956), 38.6)
E = dict(machine='server')
W, D, H = 143, 100, 358        # half width, half depth, top plate
PIECE = '#1b1b1d'
HOLE = 14.5


def spin_node(name, x, y, z, axis): return Node(name, {**E, 'spin': F.d(*axis)}, F.p(x, y, z))


def build():
    n = Node('server', E); P = lambda mat, col, *m: F.put(n, mat, col, *m)
    front = lambda poly, z, t, b=.6: prism(poly, t, b).at(0, 0, z)                 # faces +z
    back = lambda poly, z, t, b=.6: prism(poly, t, b).ry(180).at(0, 0, -z)        # drawn as seen from behind

    # ---- perforated corner posts ----
    ys = np.arange(18.5, 350, HOLE); drill = lambda x, y0, y1, r=3.1: [disc(r, x, y, 10) for y in ys if y0 + 5 < y < y1 - 5]
    for sx in (-1, 1):
        for face in (front, back):
            for x, w, dz, y1 in ((135, 15, 0, 337), (119, 15.4, -1.5, 350)):
                P(MATTE, PIECE, face(cut(rect(sx * x - w / 2, 0, sx * x + w / 2, y1, 1), drill(sx * x, 0, y1)), D - 4 + dz, 4))
        for sz in (-1, 1):   # the other leg of each angle, along the side
            P(MATTE, PIECE, side(cut(rect(sz * 72, 0, sz * D, 288, 1), [disc(3.1, sz * 88, y, 10) for y in ys if y < 60]), 4, .6).at(sx * 139 - 2, 0, 0))
    # overlapping flange plates give the stepped outline
    for face, sx, y0, y1 in ((front, -1, 290, 336), (front, 1, 290, 336), (back, -1, 290, 336), (back, 1, 290, 336), (front, 1, 56, 277), (front, -1, 0, 131), (back, 1, 75, 113), (back, -1, 98, 274)):
        P(MATTE, PIECE, face(cut(rect(sx * 126.5, y0, sx * 146, y1, 1.5), drill(sx * 136, y0, y1)), D, 2.4))
    for sx in (-1, 1): P(MATTE, PIECE, back(cut(rect(sx * 111, 226, sx * 130, 283, 1.5), drill(sx * 120, 226, 283)), D - 1, 2))

    # ---- side panels ----
    def grille(z0, z1, y0, y1, k, w): return [slot(z, (y0 + y1) / 2, w, y1 - y0) for z in np.linspace(z0, z1, k)]
    for sx in (-1, 1):
        put = lambda poly: P(MATTE, PIECE, side(poly, 4, .8).at(142 if sx > 0 else -146, 0, 0))
        if sx > 0:
            put(rect(-D - 1, 50, D + 1, 99, 1.5))
            put(cut(rect(-D - 1, 100.5, D + 1, 274, 1.5), [*grille(-44, 50, 162, 248, 15, 4.1), slot(-66, 206, 3.4, 88), slot(68, 206, 3.4, 88)]))
            put(cut(rect(-D - 1, 290, D + 1, 336, 1.5), grille(-68, 68, 302, 324, 19, 4.4)))
            for z in (-54, 60):
                for y in (150, 262): P(METAL, '#77787c', screw(7).ry(90).at(145.6, y, z))
        else:
            put(rect(-D - 1, 50, D + 1, 131, 1.5))
            put(cut(rect(-D - 1, 137, D + 1, 334, 1.5), [*grille(-72, 60, 180, 265, 20, 4), *grille(-72, 60, 301, 322, 19, 4), slot(-6, 273, 144, 1.8), slot(-6, 292, 144, 1.8), slot(-6, 329, 144, 1.8)]))
            P(MATTE, '#101011', block(-146.3, 281.4, -D - 1, -146, 282, D + 1, .1))

    # ---- handles ----
    for sx in (-1, 1):
        out = Polygon([(-D - 1, 338), (D + 1, 338), (D + 1, 362), (87, 416), (-87, 416), (-D - 1, 362)])
        hole = Polygon([(-84, 365), (84, 365), (75, 402), (-75, 402)]).buffer(-5).buffer(5, quad_segs=3)
        P(SATIN, PIECE, side(cut(out, [hole, rect(-78, 330, 78, 344, 0)]), 14, 3).at(sx * 136.5 - 7, 0, 0))

    # ---- top plate: honeycomb around a round fan grille ----
    zones = [(-124, -92, -78, -62), (-68, -92, 68, -66), (78, -92, 124, -62), (-124, -52, -72, 52), (72, -52, 124, 52), (-124, 62, -78, 92), (-68, 66, 68, 92), (78, 62, 124, 92)]
    hx = [h for z in zones for h in hexes(*z, 4.4, 2)]
    rings_ = [disc(r1, seg=40).difference(disc(r0, seg=40)) for r0, r1 in ((17, 24.5), (27, 34.5), (37, 44.5), (47, 55))]
    arms = unary_union([affinity.rotate(rect(12, -1.2, 60, 1.2), a, origin=(0, 0)) for a in range(0, 360, 30)])
    P(MATTE, PIECE, plan(cut(rect(-129, -D + 2, 129, D - 2, 2), hx + [r.difference(arms) for r in rings_]), 5, .7).at(0, H - 5, 0))
    for x in (-1, 1):
        for z in (-1, 1): P(DARKM, '#303034', cyl(4, 2, 12, .6).at(x * 44, H, z * 44))
        P(MATTE, PIECE, block(x * 129, H - 16, -D + 2, x * 125, H - 4, D - 2, .8))
    P(MATTE, PIECE, block(-129, H - 8, D - 6, 129, H - .6, D - 2, .8), block(-129, H - 8, -D + 2, 129, H - .6, -D + 6, .8))
    P(MATTE, '#141416', plan(cut(rect(-60, -60, 60, 60, 4), [disc(56, seg=40)]), 14, .8).at(0, 334, 0), *[rbox(44, 4, 4, .8).at(40, 0, 0).ry(a).at(0, 326, 0) for a in (45, 135, 225, 315)])

    # ---- front and back upper panels, in the sparkly textured finish ----
    P(SPECK, '#ffffff', front(cut(rect(-127, 257, 127, 349, 2), [disc(3.1, sx * 120, y, 10) for sx in (-1, 1) for y in (298, 312.5, 327, 268)]), D, 3.4))
    P(MATTE, INK, block(-126, 258, D - 1, 126, 348, D + .3, .1))
    P(SPECK, '#ffffff', back(rect(-123, 291, 123, 335, 2), D, 3.4))
    hexf = lambda x, y: P(METAL, STEEL, bolt_hex().at(x, y, D + 3.2)); panf = lambda x, y, c=STEEL: P(METAL, c, bolt_pan().at(x, y, D + (2.2 if abs(x) > 126 else -.6)))
    for x in (-120, 120): hexf(x, 342); hexf(x, 283)
    for x, y in ((137, 329), (136, 297), (135, 252), (134, 162), (134, 118), (118, 208), (118, 120), (118, 63), (118, 33), (-137, 329), (-136, 297), (-117, 120), (-133, 63)): panf(x, y)
    for x, y in ((-119, 179), (-117, 64), (-117, 33)): panf(x, y, '#c9b98c')
    for x in (-1, 1):
        for y in (330, 297): P(METAL, STEEL, bolt_hex().ry(180).at(x * 120, y, -D - 3.2), bolt_pan().ry(180).at(x * 137.5, y, -D - 2.2))
    P(METAL, STEEL, bolt_hex().ry(180).at(120, 239, -D - .8), bolt_hex().ry(180).at(-120, 239, -D - .8), *[bolt_pan().ry(180).at(x, y, -D - (2.2 if abs(x) > 126 else 0) + .4) for x, y in ((137, 252), (137, 76), (121, 120), (121, 77), (-135, 107))])
    P(METAL, '#c9b98c', bolt_pan().ry(180).at(137, 164, -D + .4))

    # ---- shelves ----
    P(MATTE, PIECE, plan(cut(rect(-118, -96, 118, 94), hexes(-112, -92, 112, 90, 8.5, 3)), 4).at(0, 236, 0))
    P(MATTE, PIECE, block(-118, 230, -100, 118, 241, -96), block(-111, 241, D - 9, 111, 252, D - 4))
    P(MATTE, PIECE, plan(cut(rect(-118, -96, 118, 96), [disc(3, x, z, 8) for x in range(-98, 104, 14) for z in range(-84, 90, 14)]), 4).at(0, 30, 0))
    P(MATTE, PIECE, block(-112, 18, D - 9, 112, 30, D - 4), block(-112, 28, -D, 112, 42, -D + 5))
    P(SPECK, '#a89c92', block(-98, 70, -D + 2, 98, 120, -D + 5))
    P(MATTE, PIECE, block(-118, 116, -94, 118, 120, 80))

    # ---- drives on the upper shelf ----
    P(DARKM, '#3a3b40', block(-86, 241, -66, 14, 265, 80, 2)); P(MATTE, '#d5d5d2', block(-70, 265, -36, -4, 265.6, 44, .2))
    P(DARKM, '#1c1d21', block(30, 241, -60, 100, 250, 40, 1.5)); P(SATIN, '#335a9a', block(40, 250, -40, 90, 250.6, 10, .2))

    # ---- power supply ----
    P(DARKM, '#28272a', block(-100, 34, 93, 41, 108, -40, 1.5))
    mesh_ = hexes(-34, 40, 36, 104, 3.0, 1.2)
    P(DARKM, '#3a393b', front(cut(rect(-100, 34, 41, 108, 1), mesh_ + [rect(-88, 54, -58, 80, 2), rect(-52, 60, -38, 78, 1)]), 93, 1.6, .3))
    P(SATIN, INK, block(-88, 54, 89, -58, 80, 93.5, .5), block(-51.5, 61, 91, -38.5, 77, 96, 1.2))
    P(SATIN, WHITE, flat(rect(-45.6, 71, -44.4, 75), 96.2), flat(disc(2, -45, 65, 12).difference(disc(1.2, -45, 65, 12)), 96.2))
    P(SATIN, BLACK, block(-86, 56, 93, -60, 78, 115, 3), tube([(-73, 67, 111), (-73, 62, 131)], 6, 10, raw=True))

    P0 = P; P = lambda mat, col, *m: P0(mat, col, *[q.at(0, 0, 12) for q in m if q is not None])
    # ---- motherboard with cooler, memory and connectors (seen from behind and through the grille) ----
    by = 124
    P(SATIN, '#17181b', block(-104, by - 1.6, -110, 106, by, 80, .4))
    rng = np.random.default_rng(3)
    for _ in range(60):
        x, z = rng.uniform(-96, 98), rng.uniform(-110, 60)
        if abs(x + 16) < 54 and abs(z + 10) < 56: continue
        s = rng.uniform(3, 9); P(SATIN, ['#2a2c31', '#6d6f75', '#101113'][rng.integers(3)], block(x, by, z, x + s, by + rng.uniform(1, 4), z + s * .8, .4))
    for i in range(8): P(METAL, '#9b9da3', cyl(3.2, 8, 10, .6).at(-60 + i * 11, by, -98 + (i % 2) * 7))
    P(SATIN, '#8a8d95', *[flat(line([(x, 0), (x + 16, 22), (x + 16, 40)], 2.2)).rx(-90).at(0, by + .3, -70) for x in (10, 18, 26)])
    for i, z in enumerate((60, 71)):       # memory
        z = 52 + i * 11
        P(SATIN, '#1e5a35', block(z, by + 5, -92, z + 1.4, by + 35, 40, .2)); P(SATIN, '#0d0d10', *[block(z + 1.4, by + 11, -84 + k * 15, z + 2.6, by + 27, -73 + k * 15, .3) for k in range(8)])
    P(SATIN, '#26272b', *[block(50 + i * 11, by, -98, 57 + i * 11, by + 8, 46, .8) for i in range(4)])
    P(SATIN, '#5f86b8', *[block(50 + i * 11, by, -106, 57 + i * 11, by + 13, -98, .8) for i in range(4)])
    P(METAL, '#b8bac0', block(-104, by, -94, -76, by + 30, -74, 1), block(-104, by, -70, -78, by + 26, -54, 1), block(-104, by, -28, -78, by + 14, -12, 1), block(-104, by, -8, -78, by + 16, 24, 1))
    P(SATIN, INK, block(-74, by, -104, -48, by + 22, -84, 1.5), block(-72, by, -76, -52, by + 14, -50, 1.5), block(80, by, 0, 90, by + 12, 52, 1))
    P(METAL, '#b9bbc0', *[rbox(1.0, 28, 76, .2).at(-34 + k * 4.0, by + 20, -10) for k in range(10)], *[rbox(76, 28, 1.0, .2).at(-16, by + 20, -46 + k * 8) for k in range(10)])
    P(SATIN, '#1c1d20', ring(43, 47, 24, 40, 1).at(-16, by + 33, -10), *[rbox(4, 20, 14, 1).at(-16 + 47 * c, by + 40, -10 + 47 * s) for c, s in ((1, 0), (-1, 0), (0, 1), (0, -1))])
    for x in (-54, 22):
        for z in (-52, 32): P(METAL, STEEL, cyl(3, 34, 12).at(x, by, z), cyl(5, 5, 12, 1).at(x, by + 30, z))

    P = lambda mat, col, *m: P0(mat, col, *[q.at(0, 0, -23) for q in m if q is not None])
    # ---- graphics card: PCB, fins, shroud, bracket ----
    gx, gy = 0, 203
    P(SATIN, '#16171a', block(-104, 149, 126, 92, 257, 127.6, .3))
    P(METAL, '#d3a94a', *[block(-58 + k * 2.4, 143, 126.2, -56.6 + k * 2.4, 150, 128, .1) for k in range(34)])
    P(METAL, '#303236', *[block(-96 + k * 3.1, 159, 128, -95 + k * 3.1, 255, 146, .1) for k in range(60)])
    outl = affinity.translate(Polygon([(-103, 146), (-96, 138), (-30, 138), (-22, 144), (12, 144), (20, 137), (88, 137), (100, 150), (100, 226), (88, 241), (22, 241), (12, 234), (-20, 234), (-30, 242), (-96, 242), (-103, 236)]), 0, 13)
    fans = [(-45, gy), (42, gy)]
    P(DARKM, '#4b4c52', front(cut(outl, [chamfer(80, 80, 17, *c) for c in fans]), 144, 21, 3.5))
    skin = outl.buffer(-4).difference(unary_union([chamfer(84, 84, 18, *c) for c in fans]))
    red = unary_union([line([(-104, gy + 27), (-66, gy + 45), (-42, gy + 45), (14, gy + 25), (30, gy + 8)], 12), line([(-104, gy - 45), (-60, gy - 47), (-34, gy - 45), (0, gy - 27), (20, gy - 24), (40, gy - 48)], 12), line([(84, gy + 13), (104, gy + 5)], 7), line([(84, gy - 13), (104, gy - 5)], 7)])
    P(SATIN, '#c23420', flat(red.intersection(skin), 165.2))
    grooves = unary_union([line([(-6 + k * 5, gy + 50), (26 + k * 3, gy + 26 - k * 2)], 1) for k in range(4)] + [line([(-100, gy - 22 - 4 * k), (-84, gy - 20 - 4 * k)], 1) for k in range(4)] + [line([(-6, gy - 32 - 4 * k), (30, gy - 32 - 4 * k)], 1) for k in range(3)])
    P(MATTE, '#17181a', flat(grooves.intersection(skin).difference(red), 165.1))
    P(DARKM, '#7b7d84', flat(Polygon([(64, gy + 48), (86, gy + 48), (96, gy + 36), (80, gy + 41)]).intersection(skin), 165.1))
    P(SATIN, '#d9dade', text('GEFORCE GTX', 4.2, track=.2).at(-54, 249, 165.3), text('ASUS', 6, 'LiberationSans-BoldItalic', track=.6, stretch=1.3).at(31, 249, 165.3))
    for x, y in fans:
        P(SATIN, '#101113', cyl(40, 1.2, 32).rx(90).at(x, y, 145), prism(disc(39.6, x, y, 40).difference(disc(38, x, y, 40)), 18).at(0, 0, 146))
        P(SATIN, '#1a1a1d', *[rbox(36, 3, 3, .5).at(22, 0, 0).rz(a).at(x, y, 147) for a in (30, 150, 270)])
    P(METAL, '#8f8574', front(rect(-108.6, 138, -107.4, 262), 118, 46, .2))
    P(SATIN, '#101012', *[block(-109, 163 + k * 5.4, 150, -106.9, 166 + k * 5.4, 161, .2) for k in range(14)], block(-110, 193, 128, -107, 211, 138), block(-110, 219, 128, -107, 235, 138), block(-110, 159, 128, -107, 185, 138))
    P(METAL, '#c9a24c', cyl(3.2, 3, 12, .5).rx(90).at(-98, 253, 127))

    P = lambda mat, col, *m: P0(mat, col, *[q.at(0, 5, 12) for q in m if q is not None])
    # ---- sleeved cables on the back, each with a few coloured strands ----
    def loom(pts, r, cols):
        c = spline(pts, 7); P(BRAID, '#ffffff', tube(c, r, 10, raw=True))
        for k, col in enumerate(cols):
            a = np.linspace(0, 2.2, len(c)) + k * 2.1
            off = np.c_[np.cos(a), np.sin(a) * .4, np.sin(a)] * (r * .82); P(SATIN, col, tube(c + off, r * .27, 5, raw=True))
    loom([(98, 238, -70), (100, 226, -122), (102, 190, -136), (98, 150, -146), (94, 90, -150), (100, 54, -146), (96, 48, -122), (70, 48, -90)], 8, ['#8e1f1f', '#b9962c', '#b04a20'])
    loom([(-60, 156, -96), (-64, 160, -124), (-80, 140, -136), (-86, 100, -138), (-74, 62, -122), (-40, 48, -80)], 5.5, ['#b9962c', '#3b3b3f'])
    loom([(-30, 246, -60), (-70, 252, -100), (-98, 232, -132), (-102, 180, -140), (-100, 100, -138), (-88, 54, -122), (-50, 46, -80)], 4.5, ['#a02222', '#c09a30'])
    loom([(96, 244, -80), (60, 240, -116), (20, 243, -112), (-10, 241, -114), (-50, 244, -110), (-78, 250, -100)], 4, ['#a02222', '#c0a030'])
    for x, col in ((78, '#d06a1e'), (83, '#c9a52c'), (88, '#a02020'), (-86, '#d06a1e'), (-82, '#c9a52c')): P(SATIN, col, tube([(x, 244, -84), (x * .97, 254, -98), (x * .9, 246, -112)], 1.3, 6, 5))
    P(SATIN, BLACK, tube([(40, 240, -96), (64, 226, -128), (84, 180, -134), (90, 150, -126)], 2.6, 6), tube([(20, 262, -80), (70, 236, -130), (92, 190, -138), (70, 140, -120)], 2.2, 6))
    P(SATIN, '#e4e2d8', ring(9.5, 11, 4, 16).rx(80).at(96, 140, -148), ring(6, 7.4, 4, 14).rx(80).at(-101, 190, -139), rbox(3, 3, 14, .5).at(108, 140, -150))
    P = P0
    # loose cable behind the power supply
    P(BRAID, '#ffffff', tube([(50, 40, 60), (80, 44, 92), (100, 52, 70), (78, 60, 40), (52, 56, 70), (84, 70, 88), (104, 66, 50)], 5, 10, 7))
    P(SATIN, '#6f5f22', tube([(52, 46, 66), (84, 50, 95), (102, 58, 72)], 1.6, 5))

    # ---- fans; the red ones are lit from inside, so a pale red disc behind the blades keeps them bright through the grille ----
    RED, HUB = '#ff1d10', '#141416'
    top = spin_node('server_top_rotor', 0, 344, 0, (0, 1, 0))
    F.put(top, BLADE, RED, fan(18, 54, 9, 10).at(0, 340, 0)); F.put(top, SATIN, HUB, cyl(18, 11, 28, 2).at(0, 340, 0)); F.put(top, BLADE, '#ff5a40', ring(18.1, 31, 1, 28).at(0, 350.4, 0))
    P(BLADE, '#c01008', cyl(55, .8, 40).at(0, 336, 0))
    sr = spin_node('server_side_rotor', 134, 206, 0, (1, 0, 0)); R = lambda m: m.rz(-90).at(128, 206, 0)
    F.put(sr, BLADE, RED, R(fan(18, 54, 9, 11))); F.put(sr, SATIN, HUB, R(cyl(18, 12, 28, 2))); F.put(sr, BLADE, '#ff5a40', R(ring(18.1, 31, 1, 28).at(0, 11.4, 0)))
    P(BLADE, '#c01008', cyl(55, .8, 40).rz(-90).at(125.5, 206, 0)); P(MATTE, '#141416', side(cut(rect(-60, 146, 60, 266, 5), [disc(56, 0, 206, 40)]), 14, 1).at(125, 0, 0))
    nodes = [n, top, sr]
    for nm, (x, y) in zip('ab', fans):
        q = spin_node('server_card_fan_' + nm, x, y, 131, (0, 0, 1)); R = lambda m: m.rx(90).at(x, y, 125)
        F.put(q, BLADE, '#5a5651', R(fan(14, 37.4, 11, 11, 34))); F.put(q, SATIN, '#18181a', R(cyl(15, 13, 28, 1.5)))
        F.put(q, SATIN, '#c4452f', R(ring(11.4, 13, .4, 28).at(0, 13, 0)))
        F.put(q, SATIN, '#b8261a', flat(chamfer(12, 9, 3), 138.6).at(x, y, 0)); F.put(q, SATIN, '#d9d9da', flat(Polygon([(-4, 3), (0, 1), (4, 3), (2, -1), (0, -4), (-2, -1)]), 138.8).at(x, y, 0))
        nodes.append(q)
    c = spin_node('server_cpu_fan', -16, by + 42, 2, (0, 1, 0)); M = lambda m: m.at(-16, by + 36, 2)
    F.put(c, BLADE, '#26272b', M(fan(17, 42, 7, 13, 30))); F.put(c, SATIN, '#1a1b1e', M(cyl(18, 16, 28, 3)))
    return nodes + [c]
