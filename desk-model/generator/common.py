"""Materials, procedural textures and parts used by several models."""
from geo import *
from glb import Material, Node, Frame, lin
from PIL import Image

_rng = np.random.default_rng(7)


def _noise(n, beta, lo=1):
    """Tileable noise with a 1/f^beta spectrum, in -1..1."""
    f = np.hypot(np.fft.fftfreq(n)[:, None] * n, np.fft.fftfreq(n)[None] * n); f[0, 0] = 1
    a = np.fft.ifft2(np.fft.fft2(_rng.standard_normal((n, n))) / f ** beta * (f >= lo)).real
    return a / np.abs(a).max()


def _img(a): return Image.fromarray(np.clip(a, 0, 255).astype('u1'))


def _wood():  # varnished hardboard: orange-brown, mottled, with fine grain
    n = 512; m = _noise(n, .9, 9)[..., None]; g = _noise(n, .35, 30)[..., None]
    return _img(np.array([149, 92, 20.]) + m * [13, 10, 6] + g * [11, 8, 4])


def _speck(n=256):  # textured sheet: near black with scattered bright grains
    g = _noise(n, .15, 20)
    a = 34 + g * 26
    p = _rng.random((n, n)); a = np.where(p > .93, 48 + 85 * _rng.random((n, n)) ** 2, a)
    return _img(np.stack([a, a, a * 1.03], -1))


def _braid(n=128):
    y, x = np.mgrid[:n, :n] / n * 2 * np.pi
    a = 30 + 26 * np.maximum(np.sin(7 * (x + y)), 0) ** 2 + 26 * np.maximum(np.sin(7 * (x - y)), 0) ** 2
    return _img(np.stack([a, a, a], -1))


MATTE = Material('matte plastic', .78)
SATIN = Material('satin plastic', .42)
METAL = Material('metal', .34, .85)
DARKM = Material('coated metal', .5, .35)
WOOD = Material('varnished board', .8, 0, (_wood(), 'JPEG'), uv=420)
SPECK = Material('textured sheet', .8, 0, (_speck(), 'PNG'), uv=90)
BRAID = Material('braided sleeve', .6, .1, (_braid(), 'PNG'), uv=16)
GLASS = Material('tinted glass', .06, 0, alpha=.7)
FROST = Material('clear plastic', .15, 0, alpha=.35)
BLADE = Material('fan blade', .35, 0)

BLACK, INK, CHAR, KRAFT, STEEL, WHITE = '#1b1b1d', '#0c0c0e', '#2b2b2e', '#a3835c', '#c9cbd0', '#e9e9e6'


def bolt_hex(d=9, h=4.5):  # head facing +Z
    return cyl(d / 2 * 1.15, h, 6, .7).rx(90)


def bolt_pan(d=9, h=3.4, slot_=True):
    return lathe([(d / 2, 0), (d / 2, h * .35), (d / 2 * .8, h * .8), (d / 4, h), (0, h)], 14, 60).rx(90)


def screw(d=5, h=1.4): return cyl(d / 2, h, 12, .4).rx(90)


def spool(F, node, M, filament, width=66, r=100, fill=80, core=28, flange=KRAFT, label=None, ribs=None, seg=48, mat=SATIN, slots=(20, 140, 260)):
    """Cardboard spool about the Y axis, from y=0 to y=width. M places a mesh in the frame."""
    t = 3
    holes = [disc(3, 88 * math.cos(a), 88 * math.sin(a), 8) for a in np.arange(6) * math.pi / 3 + .3]
    slots = [affinity.rotate(slot(0, 58, 30, 7), a, origin=(0, 0)) for a in slots]
    f = prism(cut(disc(r, seg=seg), [disc(core, seg=28), *holes, *slots]), t, .5).rx(-90)
    F.put(node, MATTE, flange, M(f), M(f.at(0, width - t, 0)))
    ribs = ribs or int(width / 4.2); w = (width - 2 * t) / ribs; prof = []
    for i in range(ribs):
        y = t + i * w; prof += [(fill - .9, y), (fill + .5, y + w * .3), (fill + .5, y + w * .7)]
    F.put(node, mat, filament, M(lathe(prof + [(fill - .9, width - t)], seg - 8, 75)))
    F.put(node, MATTE, '#86694a', M(lathe([(core, width), (core, 0)], 28)))
    if label: label(M)


def plug_cube(F, node, x, y, z):
    """White smart plug standing on a strip, with a black plug in it."""
    F.put(node, SATIN, '#e6e6e4', rbox(52, 62, 52, 6).at(x, y + 31, z))
    F.put(node, SATIN, BLACK, cyl(19, 16, 24, 3).at(x, y + 61, z), rbox(22, 20, 30, 5).at(x + 6, y + 80, z))
    F.put(node, SATIN, '#5fd07a', cyl(1.6, .5, 8).at(x + 20, y + 62, z + 20))
