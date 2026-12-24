"""The L-shaped desk and what lies on it. World frame in millimetres; the desktop is at y=722."""
from common import *
import server, ender

F = Frame((0, 0, 0))
T = 722


def build():
    n = Node('desk', dict(machine='desk')); P = lambda mat, col, *m: F.put(n, mat, col, *m)
    top = lambda *m: [q.at(0, T, 0) for q in m]
    # ---- boards: varnished face, raw edge; the short piece on the right is separate ----
    hole = disc(29, -616, 60, 32)
    left = Polygon([(-675, 0), (386, 0), (386, 630), (-45, 630), (-45, 1600), (-675, 1600)]).difference(hole)
    for poly in (left, rect(388, 0, 675, 630)):
        P(WOOD, '#ffffff', *top(plan(poly, 1.2, .6, back=False).at(0, -1.2, 0))); P(MATTE, '#b59a72', *top(plan(poly, 21.5, .8).at(0, -22.7, 0)))
    P(MATTE, '#c9c1ae', *top(ring(26, 34, 4, 32, 1).at(-616, -.5, 60), ring(25.5, 27, 30, 32).at(-616, -30, 60)))
    # ---- supports: only the drawer unit and a low white table can be seen in the photos; the wall battens and end legs are a guess ----
    fr = '#d8d5d0'
    P(MATTE, fr, block(-672, 640, 20, -640, 699, 1590, 2), block(-640, 655, 8, 288, 699, 40, 2), block(-660, 0, 1545, -616, 660, 1589, 2), block(-110, 0, 1545, -66, 699, 1589, 2), block(-616, 655, 1550, -110, 699, 1584, 2))
    P(SATIN, '#e2dfda', block(-657, 374, 931, -107, 424, 1481, 2), *[block(x, 0, z, x + 50, 375, z + 50, 1.5) for x in (-657, -157) for z in (931, 1431)])
    P(SATIN, '#a51d17', block(-420, 424, 985, -190, 470, 1240, 4))
    dx0, dx1, dz = 290, 650, 596
    P(MATTE, '#161618', block(dx0, 20, 40, dx1, 699, 575, 2)); P(MATTE, INK, *[block(x - 25, 0, z - 25, x + 25, 20, z + 25, 2) for x in (dx0 + 30, dx1 - 30) for z in (75, 540)])
    ys = [30, 160, 290, 420, 550, 692]
    for a, b in zip(ys, ys[1:]):
        x = np.linspace(dx0 + 4, dx1 - 4, 25); c = (dx0 + dx1) / 2; dip = 20 * np.clip((1 + np.cos(np.clip((x - c) / 95, -1, 1) * np.pi)) / 2 * 1.25, 0, 1)
        P(MATTE, '#1b1b1d', prism(Polygon([(dx0 + 4, a), (dx1 - 4, a), *list(zip(x, b - 5 - dip))[::-1]]), 18, 1.2, crease=60).at(0, 0, 576))
    # ---- power strip with smart plugs along the wall, waste pipe behind it ----
    P(SATIN, '#dedcd2', *top(ring(23, 27, 440, 28, .6).rx(90).at(-646, 27, 84)))
    P(SATIN, '#e4e3df', *top(block(-612, 0, 250, -552, 30, 490, 5)))
    for z in (300, 367, 434): plug_cube(F, n, -582, T + 28, z)
    K = lambda pts, r=3.4, col=BLACK, s=8, k=8: P(SATIN, col, tube([(x, T + y, z) for x, y, z in pts], r, s, k))
    fr2 = server.F; sv = lambda x, y, z: tuple(fr2.p(x, y, z) * 1000 - (0, T, 0))
    e = ender.F; ev = lambda x, y, z: tuple(e.p(x, y, z) * 1000); el = lambda x, y, z: tuple(e.p(x, y, z) * 1000 - (0, T, 0))
    # server: inlet, a wide loop on the desk, front plug
    K([sv(-73, 62, 126), sv(-74, 40, 144), sv(-76, 9, 165), (-262, 4.5, 500), (-277, 4.5, 545), (-335, 4.5, 572), (-411, 4.5, 540), (-468, 4.5, 495), (-505, 10, 452), (-540, 70, 442), (-562, 104, 436), (-576, 108, 434)], 4)
    # printer: middle plug, along the wall behind it, inlet at its rear left
    K([(-575, 108, 367), (-540, 98, 385), (-508, 30, 440), (-520, 4.5, 520), (-560, 4.5, 640), (-590, 4.5, 860), (-590, 4.5, 1040), el(-262, 10, -196), el(-232, 20, -150), el(-194, 24, -131)], 4)
    K([(-576, 108, 300), (-560, 114, 280), (-590, 40, 220), (-622, 4, 120), (-616, -20, 60)], 4)
    K([(-200, 4, 60), (-120, 4, 36), (0, 4, 30), (110, 4, 40), (180, 14, 46)], 3.6)
    K([sv(-140, 134, -40), sv(-190, 128, -30), sv(-230, 70, -10), (-600, 60, 232), (-622, 6, 110), (-616, -20, 60)], 3, '#c3c5c6')
    # white USB lead: server to the printer's right rear, and round to its left side
    K([sv(-140, 134, 10), sv(-190, 100, 40), (-525, 40, 480), (-512, 4, 560), (-545, 3, 660), (-530, 3, 725), (-480, 3, 742), (-430, 3, 728), (-400, 8, 738)], 2.4, '#e2e2e0')
    K([(-112, 20, 108), (-160, 4, 80), (-220, 3, 50), (-330, 3, 30), (-560, 3, 40), (-612, -10, 58)], 1.8)
    # ---- printer's flat loom at its left side: from the gantry out in a loop and back under the base ----
    P(BRAID, '#ffffff', tube([ev(-168, 178, -100), ev(-240, 186, -108), ev(-318, 160, -128), ev(-368, 90, -140), ev(-352, 26, -132), ev(-300, 5, -88), ev(-240, 3.6, -48), ev(-160, 3.4, -30)], 2.6, 10, 10, up=(.75, .15, .6), ry=12))
    # ---- lamp standing on two spools ----
    lx, lz = -36, 166; L = lambda y: (lambda m: m.at(lx, T + y, lz))
    spool(F, n, L(0), '#8d1420', 62, 100, 74); spool(F, n, L(62), '#161618', 66, 100, 80)
    P(MATTE, '#2c2d30', prism(crect(158, 148, 42, seg=6), 17, 7).rx(-90).at(-80, T + 128, 160))
    j = (-90, T + 144, 128)
    P(MATTE, '#2c2d30', lathe([(17, 0), (13, 6), (8, 24), (6.5, 40), (0, 40)], 20, 60).at(*j), tube([(j[0], T + 170, j[2]), (j[0], T + 270, j[2]), (j[0], T + 312, j[2] + 6), (j[0] + 3, T + 333, j[2] + 26), (j[0] + 8, T + 332, j[2] + 52)], 6.3, 12, 8))
    hd = lambda m: m.rx(24).ry(16).at(-72, T + 306, 226)
    P(MATTE, '#1f2023', hd(prism(crect(88, 118, 24, seg=5), 9, 3).rx(-90))); P(SATIN, '#fff6e4', hd(prism(crect(74, 104, 19, seg=5), 1.2, .4).rx(90)))
    P(METAL, '#b9bbbf', hd(cyl(8, .8, 20).at(0, 9, -30)))
    # ---- bench-boat shelf in front of the server ----
    S = lambda mat, col, *m: fr2.put(n, mat, col, *m)
    S(SPECK, '#ffffff', block(-88, 14, 117, 122, 20, 189, 1.5)); S(MATTE, '#1b1b1d', *[block(x, 0, 117, x + 5, 15, 189, 1) for x in (-86, 115)], block(-88, 8, 185, 122, 22, 189, 1))
    for x, col in ((-52, '#b01226'), (-4, '#e09a2c'), (50, '#1b1c1f'), (94, '#dfe0dc')): boat(lambda c, *m: S(SATIN, c, *[q.at(x, 20, 155) for q in m]), col)
    # ---- small cassette player on top of the server ----
    W = lambda m: m.ry(-8).at(62, 358, 50)
    S(DARKM, '#75776f', W(rbox(108, 26, 82, 7).at(0, 13, 0))); S(SATIN, '#c9cbc4', W(rbox(108.6, 3, 82.6, 1).at(0, 13, 0))); S(SATIN, '#26282a', W(rbox(44, 1.4, 26, .5).at(0, 26.2, -4)), W(rbox(60, 8, 1, .3).at(8, 13, 41.2)))
    S(SATIN, '#b9bbb2', *[W(rbox(100, 1, 1.6, .3).at(0, 26.3, z)) for z in (-32, -28, 20, 24, 28)]); S(SATIN, '#a83226', W(rbox(7, 1.4, 4, .4).at(-6, 27, -4))); S(SATIN, '#d8d8d2', W(rbox(30, 1, 12, .3).at(0, 27, -4)))
    # ---- loose bolts ----
    for i, (x, z, a) in enumerate(((-448, 470, 20), (-434, 486, 75), (-420, 468, 130), (-436, 458, -20), (-416, 490, 45))):
        q = lambda m: m.rx(90).ry(a).at(x - 12, T + 5 + (i % 2) * 5, z); P(METAL, STEEL, q(cyl(5, 4.5, 6, .6).at(0, -22, 0)), q(cyl(2.4, 40, 10).at(0, -18, 0)), q(cyl(4.6, 4, 6, .5).at(0, 8, 0)))
    pliers(P)
    # ---- printed cat on the enclosed printer ----
    C = lambda *m: P(MATTE, '#131315', *[q.ry(70).at(254, 1211.6, 217) for q in m])
    C(ball(5, 4.5, 11).at(0, 13, 0), ball(4.3, 4.2, 4.4).at(0, 19, 11), *[between((x, 0, z), (x * .7, 12, z * .9), 1.5, 8) for x in (-3, 3) for z in (-8, 8)], *[lathe([(1.5, 0), (0, 4)], 6).at(x, 21.5, 11) for x in (-2.4, 2.4)], tube([(0, 15, -10), (0, 22, -16), (0, 30, -15), (0, 33, -18)], 1.1, 6, 5))
    keepsakes(P)
    # ---- spare spools stored under the long arm ----
    y = 0
    for i, (col, w) in enumerate((('#161618', 60), ('#c8604c', 60), ('#161618', 60), ('#161618', 62))):
        spool(F, n, lambda m, y=y, i=i: m.ry(i * 37).at((-372, -380, -366, -378)[i], y, (666, 654, 662, 656)[i]), col, w, 100, 58, ribs=8, seg=32); y += w
        if i == 0: P(MATTE, '#19191b', cyl(101, 3.4, 32).at(-370, y - 1, 662))
    cl = lambda m: m.ry(-30).at(-300, 0, 706)   # green cloth between the two upper spools
    P(MATTE, '#a9bf7c', cl(rbox(70, 4, 64, 1.5).at(-10, 184, 0)), cl(rbox(60, 46, 3, 1.2).rx(12).rz(6).at(2, 164, 30)), cl(rbox(30, 58, 3, 1.2).rx(20).rz(-14).at(-22, 160, 27)))
    return [n]


def boat(put, col):
    """A little tugboat, 48 mm high."""
    hull = lambda k, bow: Polygon([(-11 * k, -24 * k), (11 * k, -24 * k), (14 * k, -8), (14 * k, 6), (9 * k, 20 * k), (0, bow), (-9 * k, 20 * k), (-14 * k, 6), (-14 * k, -8)])
    put(col, plan(hull(.78, 20), 6, 0, back=False), plan(hull(.9, 25), 5).at(0, 6, 0), plan(hull(1, 30), 6, .8).at(0, 11, 0), plan(hull(1, 30).difference(hull(.84, 25)), 4, .5).at(0, 17, 0))
    wall = cut(crect(19, 21, 1), [crect(14, 16)]); posts = unary_union([rect(sx * 9.5, sz * 10.5, sx * 5.5, sz * 6) for sx in (-1, 1) for sz in (-1, 1)])
    put(col, *[q.at(0, 17, -5) for q in (plan(wall, 7), plan(posts, 17), plan(wall, 3).at(0, 14, 0), plan(crect(24, 26, 1.5), 3, .8).at(0, 17, 0), ring(2.6, 4.6, 10, 16, .5).at(0, 19, -4))])


def pliers(P):
    """Side cutters with orange grips, lying to the right of the enclosed printer."""
    M = lambda m: m.ry(40).at(580, T, 276)
    for s in (-1, 1):
        g = lambda m: M(m.scale(s, 1, 1)); P(SATIN, '#dd7414', g(tube([(7, 10, -12), (15, 11, 10), (25, 11, 44), (27, 11, 84), (18, 11, 118)], 7, 12, 8, up=(0, 1, 0), ry=8)), g(ball(9, 7, 12).at(12, 11, -10)))
    P(METAL, '#6f7176', M(cyl(11, 13, 24, 1.5).at(0, 4, -28)), M(plan(Polygon([(-9, -30), (9, -30), (11, -46), (4, -66), (0, -70), (-4, -66), (-11, -46)]), 10, 1.5).at(0, 6, 0)), M(cyl(4, 1, 16, .3).at(0, 17, -28)))


def keepsakes(P):
    """Things at the far left end, kept generic: a sand picture, soft toys, a pocket synth, a pouch."""
    c = (-628, T + 118, 1205); R = lambda m: m.rz(-90).ry(8).at(*c)
    P(SATIN, '#17181a', R(ring(100, 112, 17, 48, 3).at(0, -8, 0)), block(-662, T, 1120, -590, T + 22, 1290, 5))
    P(SATIN, '#dfe3e2', R(cyl(100.5, 6, 48).at(0, -3, 0)))
    half = lambda f: Polygon([(x, f(x)) for x in np.linspace(-98, 98, 30)] + [(100 * math.cos(a), 100 * math.sin(a)) for a in np.linspace(0, math.pi, 24)]).buffer(0).intersection(disc(100, seg=48))
    A = lambda poly, d: flat(poly).ry(90).ry(8).at(c[0], c[1], c[2]).at(3.4 + d, 0, 0)
    P(SATIN, '#2d6fb0', A(half(lambda x: 28 + 12 * math.sin(x / 26)), .2)); P(SATIN, '#174a86', A(half(lambda x: 52 + 10 * math.sin(x / 19 + 1)), .5)); P(SATIN, '#6fa6d3', A(half(lambda x: 28 + 12 * math.sin(x / 26)).difference(half(lambda x: 34 + 13 * math.sin(x / 26 + .3))), .4))
    t = lambda x, y, z: (lambda m: m.at(x, T + y, z))
    d = t(-590, 0, 1352); RD = '#b3151c'          # red plush dragon
    P(MATTE, RD, d(ball(28, 38, 26).at(0, 40, 0)), d(ball(22, 18, 20).at(6, 88, 0)), d(ball(20, 11, 14).at(28, 84, 0)), d(ball(24, 13, 13).at(24, 13, 22)), d(ball(24, 13, 13).at(24, 13, -22)), d(ball(9, 20, 9).rx(35).at(10, 52, 26)), d(ball(9, 20, 9).rx(-35).at(10, 52, -26)), d(tube([(-20, 16, 0), (-44, 10, 14), (-50, 10, 44), (-36, 14, 66)], 8, 10, 7)), *[d(lathe([(5, 0), (0, 16)], 8).at(-2, 100, z)) for z in (-10, 10)])
    P(MATTE, '#e8a79a', d(ball(18, 28, 19).at(13, 38, 0))); P(MATTE, '#eceae4', *[d(lathe([(0, -5), (2, 0)], 6).at(40, 78, z)) for z in (-7, -2, 3, 8)], d(ball(10, 12, 2).at(-10, 72, 27)), d(ball(10, 12, 2).at(-10, 72, -27))); P(SATIN, '#e6b81e', *[d(ball(4.5, seg=10, rows=6).at(16, 100, z)) for z in (-9, 9)]); P(SATIN, INK, *[d(ball(1.8, seg=8, rows=4).at(20, 100.6, z)) for z in (-9, 9)])
    k = t(-466, 0, 1364); P(MATTE, '#c76f7c', k(ball(33, 31, 33, 24, 14).at(0, 31, 0)), *[k(ball(8, 6, 8, 12, 6).at(24, 5, z)) for z in (-14, 14)], k(ball(7, 10, 5, 12, 6).at(0, 61, 0))); P(MATTE, '#efe3d2', *[k(ball(3, 7, 7, 12, 6).at(30, 38, z)) for z in (-11, 11)]); P(SATIN, INK, *[k(ball(1.4, 2, 2, 8, 4).at(33.4, 38, z)) for z in (-10, 10)])
    w_ = t(-535, 0, 1534); w = lambda m: w_(m.scale(1, 1, -1)); P(MATTE, '#e4e2dc', w(ball(30, 25, 46, 24, 14).at(0, 24, 0)), w(ball(21, 20, 20).at(8, 32, -42)), w(ball(16, 5, 11).at(26, 6, -10)), w(ball(12, 5, 18).at(0, 8, 48))); P(SATIN, INK, *[w(ball(2.4, seg=8, rows=5).at(24, 38, z)) for z in (-50, -34)], w(ball(3, seg=8, rows=5).at(29, 31, -42)))
    g = t(-600, 0, 1470)       # small figure in black with a cap and long pale hair, a plain stand-in
    P(MATTE, '#141416', g(cyl(34, 6, 24, 1.5)), g(lathe([(0, 6), (30, 6), (24, 30), (10, 74), (0, 74)], 20, 60)), g(lathe([(0, 74), (9, 74), (13, 92), (11, 104), (4, 108), (0, 108)], 16, 60)), g(lathe([(0, 128), (12, 128), (15, 135), (17, 141), (0, 144)], 18, 50)), g(plan(disc(15, 5, 0, 18), 1.6, .4).at(0, 127, 0)))
    P(SATIN, '#a9a9c6', g(ball(11.5, 12.5, 12).at(-3, 120, 0)), *[g(tube([(-8, 124, s_ * 7), (-17, 100, s_ * 12), (-22, 66, s_ * 17), (-20, 36, s_ * 24)], 5, 8, 6)) for s_ in (-1, 0, 1)]); P(MATTE, '#dfc0a8', g(ball(8.6, 10, 8.6).at(2.5, 117, 0))); P(METAL, '#c9a24c', g(ring(14.6, 15.4, 1.6, 20).at(0, 129, 0)))
    s = lambda m: m.ry(45).at(-412, T, 1497)      # pocket synth
    P(SATIN, '#1a1b1d', s(rbox(66, 22, 160, 2).at(0, 12, 0))); P(METAL, '#b8babd', s(rbox(30, 1.5, 154, .4).at(-16, 23.4, 0))); P(MATTE, '#3c3d40', *[s(rbox(27, .8, 1.6, .2).at(-16, 24.3, -72 + 6 * q)) for q in range(25)])
    P(SATIN, '#c9b88c', s(rbox(28, 1.2, 154, .4).at(16, 23.2, 0))); P(SATIN, INK, *[s(rbox(12, 1.4, 5.6, .3).at(20, 23.9, -44 + 7.4 * q)) for q in range(15)])
    b = lambda m: m.ry(50).at(-322, T, 1428)     # cloth pouch with a green cube
    P(MATTE, '#4a4c52', b(ball(48, 7, 34, 18, 8).at(0, 6, 0)), b(ball(14, 5, 22, 12, 6).at(44, 5, 0))); P(SATIN, '#7ea36b', b(rbox(17, 17, 17, 1.5).ry(20).at(0, 21, 0)))
