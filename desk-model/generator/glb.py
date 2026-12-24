"""Collects meshes per node and material, welds them and writes a plain GLB (no compression extensions)."""
import io, json, struct
import numpy as np
from PIL import Image


def lin(c):
    """'#rrggbb' to linear floats."""
    v = np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)


class Material:
    def __init__(s, name, rough, metal=0, tex=None, alpha=None, uv=None, double=False):
        s.name, s.rough, s.metal, s.tex, s.alpha, s.uv, s.double = name, rough, metal, tex, alpha, uv, double


class Node:
    def __init__(s, name, extras, origin=(0, 0, 0)):  # origin in world metres
        s.name, s.extras, s.origin, s.parts = name, extras, np.array(origin, float), {}


class Frame:
    """Local millimetre frame -> world metres: turn about Y, then move."""
    def __init__(s, origin, deg=0):
        c, k = np.cos(np.radians(deg)), np.sin(np.radians(deg))
        s.R, s.o = np.array([[c, 0, k], [0, 1, 0], [-k, 0, c]]), np.array(origin, float)
    def p(s, x, y, z): return s.R @ np.array([x, y, z], float) / 1000 + s.o
    def d(s, x, y, z): return [round(float(q), 6) + 0. for q in s.R @ np.array([x, y, z], float)]
    def put(s, node, mat, color, mesh, *more):
        for m in (mesh, *more):
            if m is None: continue
            v = m.v @ s.R.T / 1000 + s.o - node.origin
            uv = m.uv
            if mat.uv and uv is None:
                a = np.abs(m.n.reshape(-1, 3, 3).mean(1)).argmax(1).repeat(3)   # planar, by main direction
                uv = np.where((a == 0)[:, None], m.v[:, [2, 1]], np.where((a == 1)[:, None], m.v[:, [0, 2]], m.v[:, [0, 1]])) / mat.uv
            c = np.tile(lin(color), (len(v), 1)) if isinstance(color, str) else color
            node.parts.setdefault(mat, []).append((v, m.n @ s.R.T, c, uv))


def write(path, nodes, copyright_):
    J = dict(asset=dict(version='2.0', generator='desk-model/generator/build.py', copyright=copyright_), scene=0,
             scenes=[dict(nodes=list(range(len(nodes))))], nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[],
             textures=[], images=[], samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)])
    B, mats, stats = bytearray(), {}, {}
    def view(b, target=None, stride=None):
        while len(B) % 4: B.append(0)
        v = dict(buffer=0, byteOffset=len(B), byteLength=len(b))
        if target: v['target'] = target
        if stride: v['byteStride'] = stride
        B.extend(b); J['bufferViews'].append(v); return len(J['bufferViews']) - 1
    def acc(**k): J['accessors'].append(k); return len(J['accessors']) - 1
    def matid(m):
        if m in mats: return mats[m]
        d = dict(name=m.name, pbrMetallicRoughness=dict(metallicFactor=m.metal, roughnessFactor=m.rough))
        if m.tex:
            f = io.BytesIO(); im, fmt = m.tex
            im.save(f, fmt, **(dict(quality=88) if fmt == 'JPEG' else dict(optimize=True)))
            J['images'].append(dict(name=m.name, mimeType='image/' + fmt.lower(), bufferView=view(f.getvalue())))
            J['textures'].append(dict(sampler=0, source=len(J['images']) - 1))
            d['pbrMetallicRoughness']['baseColorTexture'] = dict(index=len(J['textures']) - 1)
        if m.alpha is not None:
            d['alphaMode'] = 'BLEND'; d['pbrMetallicRoughness']['baseColorFactor'] = [1, 1, 1, m.alpha]
        if m.double: d['doubleSided'] = True
        J['materials'].append(d); mats[m] = len(J['materials']) - 1; return mats[m]
    for nd in nodes:
        N = dict(name=nd.name, extras=nd.extras)
        if nd.origin.any(): N['translation'] = [round(float(q), 7) for q in nd.origin]
        prims, tris = [], 0
        for mat, L in nd.parts.items():
            v = np.vstack([q[0] for q in L]).astype('f4'); n = np.vstack([q[1] for q in L]); c = np.vstack([q[2] for q in L])
            n = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
            t = v.reshape(-1, 3, 3); keep = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-12
            keep = keep.repeat(3)
            cols = [('p', '<f4', 3), ('n', 'i1', 4), ('c', '<u2', 4)] + ([('t', '<f4', 2)] if mat.uv else [])
            r = np.zeros(len(v), dtype=[(a, b, (k,)) for a, b, k in cols])
            r['p'] = np.round(v, 6); r['n'][:, :3] = np.round(n * 127); r['c'][:, :3] = np.round(c * 65535); r['c'][:, 3] = 65535
            if mat.uv: r['t'] = np.round(np.vstack([q[3] for q in L]), 4)
            r = r[keep]
            u, ix = np.unique(r.view([('b', 'V%d' % r.dtype.itemsize)]).ravel(), return_inverse=True)
            u = u.view(r.dtype).ravel()
            order = np.full(len(u), -1); first = np.zeros(len(u), int)  # keep neighbours close for the vertex cache
            uq, fi = np.unique(ix, return_index=True); rank = np.argsort(np.argsort(fi)); u = u[np.argsort(fi)]; ix = rank[ix]
            st = r.dtype.itemsize; vb = view(u.tobytes(), 34962, st); off = 0; at = {}
            for a, b, k in cols:
                nm, ct, ty, nz = dict(p=('POSITION', 5126, 'VEC3', 0), n=('NORMAL', 5120, 'VEC3', 1), c=('COLOR_0', 5123, 'VEC4', 1), t=('TEXCOORD_0', 5126, 'VEC2', 0))[a]
                e = dict(bufferView=vb, byteOffset=off, componentType=ct, count=len(u), type=ty)
                if nz: e['normalized'] = True
                if a == 'p': e['min'], e['max'] = u['p'].min(0).tolist(), u['p'].max(0).tolist()
                at[nm] = acc(**e); off += np.dtype(b).itemsize * k
            big = len(u) > 65535
            iv = view(ix.astype('<u4' if big else '<u2').tobytes(), 34963)
            prims.append(dict(attributes=at, indices=acc(bufferView=iv, componentType=5125 if big else 5123, count=len(ix), type='SCALAR'), material=matid(mat)))
            tris += len(ix) // 3
        if prims: J['meshes'].append(dict(name=nd.name, primitives=prims)); N['mesh'] = len(J['meshes']) - 1
        J['nodes'].append(N); stats[nd.name] = tris
    # Bytes normals are allowed by KHR_mesh_quantization, which three's GLTFLoader handles natively
    J['extensionsUsed'] = J['extensionsRequired'] = ['KHR_mesh_quantization']
    while len(B) % 4: B.append(0)
    J['buffers'] = [dict(byteLength=len(B))]
    j = json.dumps(J, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(j) + 8 + len(B)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(B), b'BIN\0') + B)
    return stats
