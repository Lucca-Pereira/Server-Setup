"""Creality Ender-3 V3 SE. Local frame: x right, z towards its front, origin under the middle of the base."""
from common import *

O = (-.314, .722, .912)
F = Frame(O, 88.7)                # the printer faces +X in the room
E = dict(machine='ender')
BED_Y, NOZ = 94, (-109, 104, -8)       # bed surface height; nozzle at rest (left end of the bed, 10 mm up)
BED_Z = 96                           # bed centre at rest: pushed forward, as in the photos
COL_Z, GY, DK = -74, 173, 49                  # uprights; centre height of the X beam at rest
BK = '#19191b'


def part(name, p, origin, **k): return Node(name, {**E, 'part': p, **k}, F.p(*origin))


def build():
    n = Node('ender', E); P = lambda mat, col, *m: F.put(n, mat, col, *m)
    # ---- base ----
    base = unary_union([rect(-167, -202, 167, 150, 30, 6), Polygon([(x, 172 - 14 * (x / 150) ** 2) for x in np.linspace(-150, 150, 25)] + [(140, 60), (-140, 60)])]).buffer(-14).buffer(14, quad_segs=5)
    P(MATTE, BK, plan(base, DK - 4, 3.5).at(0, 4, 0))
    P(MATTE, INK, *[cyl(11, 5, 16).at(x, 0, z) for x in (-140, 140) for z in (-175, 130)])
    P(MATTE, '#141416', plan(rect(-80, -196, 80, 138, 3), 1).at(0, DK - .6, 0))
    P(MATTE, BK, *[plan(rect(s * 90, -190, s * 85, 138, 1), 4, .8).at(0, DK - 1, 0) for s in (-1, 1)])
    P(METAL, '#d4d6da', *[between((x, 65, -190), (x, 65, 136), 4, 14) for x in (-50, 50)])
    P(MATTE, '#121214', *[block(x - 9, DK, z - 6, x + 9, 74, z + 6, 1.5) for x in (-50, 50) for z in (-192, 138)])
    P(DARKM, '#1f1f22', block(-11, DK, -186, 11, 61, 138, 1)); P(MATTE, INK, block(-4, 60, -186, 4, 63, 136, .3))
    P(MATTE, BK, block(-60, DK, -198, 60, 76, -191, 2), block(-14, DK, -191, 14, 80, -163, 2)); P(METAL, '#a6a8ad', cyl(7, 10, 16, 1).at(0, 72, -176))
    P(METAL, '#8f9196', *[screw(5).rx(-90).at(x, DK, z) for x, z in ((-108, -150), (108, -150), (108, -110), (-108, -110), (115, -30), (-70, -180), (70, -180))])
    P(SATIN, '#d5d6d8', text('CREALITY', 11, 'DejaVuSans-Bold', stretch=1.25).at(0, 28, 172.3))
    # memory card mark on top, left; a blank sticker, power inlet and switch on the left side
    card = Polygon([(-15, -13), (15, -13), (15, 13), (-9, 13), (-15, 7)])
    P(SATIN, '#3f4247', flat(card.difference(card.buffer(-.9)).union(rect(-9, 5, 11, 10))).rx(-90).at(-146, DK + .4, 52))
    left = lambda poly, y, z, d=0: flat(poly).ry(-90).at(-167.3 - d, y, z)
    P(SATIN, '#dcdcda', left(rect(-28, -13, 28, 13), 27, 40))
    P(SATIN, INK, block(-168.5, 8, -150, -165, 42, -88, 1.5), block(-168, 24, 74, -166, 28, 88, .4), block(-168, 22, 84, -166, 30, 94, .4))
    P(SATIN, '#b53420', block(-171, 17, -106, -167, 33, -94, 1.5))
    P(SATIN, BLACK, block(-196, 13, -144, -167, 35, -118, 4)); P(SATIN, WHITE, block(-193, 23, 85, -167, 29, 93, 2))
    P(SATIN, WHITE, tube([(-189, 26, 89), (-209, 24, 92), (-219, 10, 80), (-209, 3, 58), (-187, 2.5, 40), (-157, 2.5, 32)], 2, 8))

    # ---- uprights, top bar, lead screws, Z motors ----
    for s in (-1, 1):
        prof = cut(rect(-19.3, -11, 19.3, 11, 1.5), [rect(-22, -3, -16.5, 3), rect(16.5, -3, 22, 3), rect(-15, 9.8, -13.8, 12), rect(13.8, 9.8, 15, 12), rect(-17, 9.8, -16.2, 12), rect(16.2, 9.8, 17, 12)])
        P(DARKM, '#1a1a1c', plan(prof, 422, 0).at(s * 146.5, DK, COL_Z))
        P(METAL, '#9a9ca1', *[cyl(2.8, .8, 12).rx(90).at(s * 146.5 + q, DK + 9, COL_Z + 11) for q in (-12, 12)])
        P(MATTE, BK, block(s * 121, DK - 1, COL_Z - 14, s * 166, DK + 3, COL_Z + 16, 1.5))
        ps, a = (s * 145, COL_Z - 33), 0
        th = []; pitch = 3.2
        for i in range(int((468 - 106) / pitch)): y = 106 + i * pitch; th += [(3.1, y), (4, y + 1), (4, y + 1.9), (3.1, y + 2.9)]
        P(METAL, '#b9bbc0', lathe(th, 10, 20).at(ps[0], 0, ps[1]))
        P(METAL, '#c4c6ca', cyl(9.5, 25, 20, 1).at(ps[0], 90, ps[1])); P(METAL, '#6d6f74', cyl(9.7, 1.2, 20).at(ps[0], 102, ps[1]))
        P(METAL, '#b4b6bb', rbox(42, 8, 42, 3).at(ps[0], 53, ps[1]), rbox(42, 8, 42, 3).at(ps[0], 83, ps[1]))
        P(MATTE, INK, rbox(41.5, 23, 41.5, 3).at(ps[0], 68, ps[1]))
        P(MATTE, BK, rbox(46, 5, 44, 1).at(ps[0], 88.5, ps[1]))
        P(MATTE, BK, cyl(12, 14, 20, 2).at(ps[0], 460, ps[1]))
    top = unary_union([rect(-168, COL_Z - 14, 168, COL_Z + 25, 6), disc(17, -145, COL_Z - 28), disc(17, 145, COL_Z - 28), rect(-165, COL_Z - 28, -128, COL_Z), rect(128, COL_Z - 28, 165, COL_Z)]).buffer(-3).buffer(3, quad_segs=4)
    P(MATTE, BK, plan(top, 20, 3).at(0, 470, 0))
    P(METAL, '#7f8186', *[cyl(5, 1.2, 14).at(s * 145, 489.6, COL_Z - 26) for s in (-1, 1)])
    P(MATTE, INK, *[cyl(2.6, .5, 10).at(s * x, 489.8, z) for s in (-1, 1) for x, z in ((156, -62), (138, -62), (154, -84))])
    P(MATTE, INK, block(-128, 476, COL_Z - 22, 128, 483, COL_Z - 19, .4))

    # ---- spool holder on the top bar ----
    P(SATIN, '#4a5666', block(-20, 481, COL_Z - 17, 22, 502, COL_Z + 28, 2.5)); P(MATTE, INK, block(-3, 501, COL_Z - 14, 17, 503, COL_Z + 14, .5))
    arm = cut(rect(-20, 500, 20, 656, 2), [slot(z, 562, 7, 96) for z in (-11, 0, 11)] + [disc(9, 0, 634)])
    P(MATTE, BK, side(arm, 6, 1).at(1, 0, COL_Z)); P(MATTE, BK, *[block(-1, 500, COL_Z + z - 2, 10, 656, COL_Z + z + 2, .8) for z in (-20, 20)])
    P(METAL, STEEL, *[bolt_pan(8).rx(-90).at(14, 502.6, COL_Z + z) for z in (-7, 7)])
    sy = 634
    X = lambda m: m.rz(-90).at(7, sy, COL_Z)           # +Y of a lathe becomes +X
    P(MATTE, BK, X(ring(9, 17, 106, 24, 1)), X(ring(15, 21, 6, 24, 1)), X(ring(12, 21, 5, 24, 1).at(0, 102, 0)), X(ring(9, 16, 5, 6, .8).at(0, -10, 0)))
    def esun(M):
        for y, flip in ((-.15, 1), (62.15, 0)):
            for m in (text('eSUN', 17, 'LiberationSans-BoldItalic').at(0, 57, 0), text('3D PRINTER FILAMENT', 4.4, 'LiberationSans-Regular', track=.4).at(0, 45, 0)):
                m = (m.ry(180) if flip else m).rx(-90).at(0, y, 0); P(SATIN, '#3b2c1d', M(m))
            m = flat(rect(-84, -13, -60, 13)); P(SATIN, '#d9d8d2', M((m.ry(180) if flip else m).rx(-90).at(0, y, 0)))
    SX = 18                                             # left flange of the spool
    spool(F, n, lambda m: m.ry(188).rz(-90).at(SX, sy - 13, COL_Z), '#0a2427', 62, 100, 78, 28, label=esun, slots=())

    # ---- control screen on its own foot, right of the base ----
    T = lambda m: m.rx(-65).at(205, 42, 74)               # lies back towards the reader
    P(MATTE, '#2c2d30', T(prism(crect(69, 122, 5, seg=4), 15, 2.5).at(0, 0, -8)))
    P(MATTE, '#141416', side(Polygon([(24, 0), (118, 0), (128, 10), (22, 56), (18, 50)]), 60, 2).at(175, 0, 0), block(160, 8, 34, 180, 20, 62, 2))
    P(MATTE, '#0a0b0d', T(prism(rect(-26, -16, 26, 53, 1), .7, .3).at(0, 0, 7))); P(MATTE, '#17191b', T(flat(rect(-24, -14, 24, 51), 7.8)))
    P(MATTE, INK, T(cyl(15, 2, 28, .5).rx(90).at(0, -39, 6.4))); P(SATIN, '#242427', T(cyl(12, 15, 32, 1.5).rx(90).at(0, -39, 7)))
    P(METAL, '#6e7075', T(ring(10, 12.1, 1, 32, .3).rx(90).at(0, -39, 21.4)))

    # ---- bed: moves front to back ----
    bed = part('ender_bed', 'bed', (0, BED_Y, BED_Z), travel=dict(axis=F.d(0, 0, 1), min=-.214, max=.006))
    B = lambda mat, col, *m: F.put(bed, mat, col, *[q.at(0, BED_Y, BED_Z) for q in m if q is not None])
    tabs = [Polygon([(s * 117, 100), (s * 117, 124), (s * 112, 131), (s * 90, 131), (s * 84, 117), (s * 84, 100)]) for s in (-1, 1)]
    notch = [disc(3.2, x, -117.5, 10) for x in (-60, 60)]
    sheet = unary_union([crect(235, 235, 4), *tabs]).difference(unary_union(notch))
    B(SPECK, '#ffffff', plan(sheet, 1.6, .4).at(0, -1.6, 0))
    B(METAL, '#b9bbbf', plan(crect(233, 233, 4), 3.6, .5).at(0, -5.3, 0)); B(MATTE, '#3d3f43', plan(crect(230, 230, 4), 5).at(0, -10.4, 0))
    B(DARKM, '#28282b', plan(unary_union([rect(-60, -80, 60, 80, 4), *[line([(-60 * s, -80 * t), (-95 * s, -95 * t)], 20, 'round') for s in (-1, 1) for t in (-1, 1)]]), 4, .6).at(0, -20, 0))
    B(MATTE, INK, *[cyl(6, 8, 14).at(x, -18, z) for x in (-95, 95) for z in (-95, 95)], *[block(x - 9, -31, z - 14, x + 9, -16, z + 14, 2) for x in (-36, 36) for z in (-45, 45)])
    ink = lambda poly, x=0, z=0: flat(poly, .15).rx(-90).at(x, 0, z)
    for s in (-1, 1):
        tri = Polygon([(-10, -8), (10, -8), (0, 9)]).buffer(1.2, quad_segs=2)
        B(SATIN, '#c9cbcc', ink(tri.difference(tri.buffer(-1.3)).union(unary_union([rect(-6 + k, -5 + 3.6 * k, 6 - k, -3.6 + 3.6 * k) for k in range(3)])), s * 103, 103))
        tb = Polygon([(-12, -5.5), (12, -5.5), (12, 1), (8, 5.5), (-12, 5.5)] if s < 0 else [(12, -5.5), (-12, -5.5), (-12, 1), (-8, 5.5), (12, 5.5)])
        rs = [disc(r, 0, -.5, 16).difference(disc(r - .7, 0, -.5, 16)) for r in (1.6, 3, 4.4)]
        B(SATIN, '#c9cbcc', ink(tb.difference(tb.buffer(-.8)).union(unary_union(rs)), s * 101, 123.5))
        B(SATIN, '#c9cbcc', ink(rect(-9, -.8, 9, .8), s * 74, 114.5))
    B(SATIN, '#c9cbcc', ink(line([(-85, 0), (86, 0)], .7), 0, 116.4), ink(text2d('220 x 220 mm', 4, 'LiberationSans-Regular', track=.5), -42, 114.6))
    pill = crect(38, 8, 3.9); B(SATIN, '#c9cbcc', ink(pill.difference(affinity.translate(text2d('UniTak3D', 4.2), 0, -2)), 8, 111.5))
    B(SATIN, '#c9cbcc', ink(line([(-113, -86), (-113, -34), (-108, -30)], .8), 0, 0), ink(line([(-115, -94), (-109, -88)], 1.2)), ink(Polygon([(-3, 4), (3, 4), (3, 0), (6, 0), (0, -6), (-6, 0), (-3, 0)]).buffer(.1).difference(Polygon([(-2, 3), (2, 3), (2, -1), (3.4, -1), (0, -4.4), (-3.4, -1), (-2, -1)])), -109, 26))

    # ---- X gantry: moves up and down ----
    gan = part('ender_x_gantry', 'x_gantry', (0, GY, COL_Z + 27), travel=dict(axis=[0., 1., 0.], min=-.01, max=.24))
    G = lambda mat, col, *m: F.put(gan, mat, col, *m)
    bz = COL_Z + 27
    ext = cut(rect(-11, -15, 11, 15, 1), [rect(8, -8, 12, -3), rect(8, 3, 12, 8), rect(-12, -3, -8, 3), rect(-7, 13.4, -5.6, 16), rect(5.6, 13.4, 7, 16), rect(-3, 12, 3, 16), rect(9.8, -.6, 12, .6), rect(9.8, 11, 12, 12)])
    G(DARKM, '#1c1c1f', side(ext, 322).at(-158, GY, bz)); G(MATTE, INK, block(-150, GY + 3.5, bz + 8.4, 150, GY + 7.5, bz + 10, .3))
    G(MATTE, BK, block(128, GY - 20, bz - 13, 171, GY + 20, bz + 17, 2.5), block(122, GY - 26, COL_Z - 48, 172, GY + 22, COL_Z - 13, 4), block(166.5, GY - 26, COL_Z - 40, 172, GY + 16, bz + 8, 2))
    G(MATTE, BK, block(-172, GY - 26, COL_Z - 48, -122, GY + 24, COL_Z - 13, 4), block(-172, GY - 20, COL_Z - 30, -166.5, GY + 16, bz + 10, 2), block(-170, GY - 18, bz - 12, -146, GY + 16, bz + 13, 3))
    for x in (-123, 123): G(MATTE, INK, cyl(11, 9, 20, 2).rx(90).at(x, GY + 34, COL_Z - 18), cyl(11, 9, 20, 2).rx(90).at(x, GY - 34, COL_Z - 18)); G(METAL, '#a9abb0', cyl(3, 1.5, 6).rx(90).at(x, GY + 34, COL_Z - 9), cyl(3, 1.5, 6).rx(90).at(x, GY - 34, COL_Z - 9))
    G(METAL, '#c9a24c', *[cyl(8, 12, 16, 1).at(x, GY + 20, COL_Z - 34) for x in (-145, 145)])
    mx, mz = -84, bz - 40                                  # X motor, standing on a plate behind the beam
    G(MATTE, BK, block(-130, GY + 15, mz - 24, -60, GY + 20, bz + 6, 1.5)); G(METAL, '#b9bbc0', rbox(42, 9, 42, 3).at(mx, GY + 24.6, mz), rbox(42, 10, 42, 3).at(mx, GY + 55, mz))
    G(MATTE, INK, rbox(41.4, 24, 41.4, 3).at(mx, GY + 40, mz), cyl(4, .6, 16).at(mx, GY + 59.8, mz)); G(METAL, '#5f6166', *[cyl(1.8, .5, 8).at(mx + a * 15.5, GY + 59.8, mz + b * 15.5) for a in (-1, 1) for b in (-1, 1)])
    warn = Polygon([(-6, -5), (6, -5), (0, 6)]).buffer(.8, quad_segs=2)
    G(SATIN, '#e3c21d', flat(warn).at(mx - 2, GY + 42, mz + 21)); G(SATIN, INK, flat(line([(0, -3), (0, 2)], 1.3)).at(mx - 2, GY + 42, mz + 21.15))

    # ---- print head: rides on the gantry, moves left and right ----
    nx, ny, nz = NOZ
    head = part('ender_print_head', 'print_head', NOZ, follows='ender_x_gantry', travel=dict(axis=F.d(1, 0, 0), min=0., max=.22))
    HH = lambda mat, col, *m: F.put(head, mat, col, *[q.at(nx, ny, nz) for q in m if q is not None])
    prof = [(-20, 18), (-12, 10), (28, 8), (40, 24), (40, 84), (33, 100), (-20, 100)]
    HH(SATIN, '#1b1b1d', side(Polygon(prof).buffer(-3).buffer(3, quad_segs=3), 62, 5).at(-31, 0, 0))
    HH(MATTE, INK, *[rbox(3, 2, 34, .4).at(-24 + k * 5.4, 99.4, 10) for k in range(10)], *[rbox(3, 5, 2, .4).at(-24 + k * 5.4, 96, 34).rx(0) for k in range(10)])
    HH(SATIN, '#d5d6d8', text('CREALITY', 4.6, 'DejaVuSans-Bold', stretch=1.2).at(-3, 66, 40.25))
    for s in (-1, 1):
        hexa = Polygon([(-12, 24), (18, 22), (30, 38), (30, 70), (16, 84), (-12, 84)]); S = lambda p, d, t: side(p, t, .5).at(s * 31 + (0 if s > 0 else -t), 0, 0)
        HH(MATTE, INK, S(hexa, 0, .7)); HH(SATIN, '#1f1f22', *[S(line([(-12, y), (4, y + 7), (30, y - 3)], 3).intersection(hexa), 0, 2.2) for y in (34, 48, 62, 76)], S(line([(6, 22), (6, 84)], 3), 0, 2.2))
        HH(METAL, '#a98a5a', screw(5).ry(s * 90).at(s * 31.6, 26, -6))
    HH(SATIN, '#e3c21d', flat(warn.buffer(-.5)).ry(90).at(33.4, 74, 24))
    HH(MATTE, BK, block(-30, 24, -26, 30, 98, -18, 2), block(-20, 98, -22, 20, 112, 2, 3), block(-26, 104, -20, -10, 118, -6, 3)); HH(METAL, '#b4b6bb', cyl(4, 10, 14, .8).at(4, 108, -4), between((-16, 116, -10), (16, 116, -10), 2.4, 10))
    HH(MATTE, BK, *[cyl(10, 8, 20, 2).rx(90).at(x, y, -28) for x in (-18, 18) for y in (46, 84)])
    HH(METAL, '#8f9196', rbox(20, 9, 16, 1.5).at(0, 9, 0)); HH(METAL, '#c9a24c', lathe([(0, 0), (1, 0), (4, 4.5), (4, 6), (0, 6)], 16))
    HH(MATTE, INK, block(18, 2, -14, 28, 20, -4, 2)); HH(SATIN, WHITE, cyl(1.5, 5, 10).at(23, -1.2 + 3, -9))
    # flat braided loom: loops up over the beam and tucks in behind it, so it can travel with the head
    HH(BRAID, '#ffffff', tube([(-8, 108, -14), (-4, 134, -26), (18, 164, -48), (56, 176, -66), (96, 162, -78), (110, 132, -86), (92, 108, -90), (62, 100, -92), (40, 98, -94)], 2.2, 10, 9, up=(0, .3, 1), ry=13))

    # ---- filament from the spool to the head: a part of its own, since it has to follow the head ----
    a, b = (SX + 26, sy - 60, COL_Z + 73), (nx + 4, ny + 118, nz - 4)
    fil = part('ender_filament', 'filament', b, follows='ender_print_head', to=[round(float(q), 5) for q in F.p(*a)])
    F.put(fil, SATIN, '#0a2427', tube([a, (SX - 2, 480, COL_Z + 72), (-44, 350, -4), (-86, 270, -10), b], .9, 6, 10))
    org = Node('ender_print_origin', {**E, 'part': 'print_origin', 'follows': 'ender_bed', 'buildVolume': [.22, .25, .22], 'buildVolumeAxes': 'along printerAxes x, z (up), y',
                                      'printerAxes': dict(x=F.d(1, 0, 0), y=F.d(0, 0, -1), z=[0., 1., 0.])}, F.p(0, BED_Y, BED_Z))
    return [n, bed, gan, head, fil, org]
