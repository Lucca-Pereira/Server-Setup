#!/usr/bin/env python3
"""Builds ../desk.glb.  Usage: .venv/bin/python generator/build.py [output.glb]"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glb, desk, server, ender, centauri

t = time.time()
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'desk.glb')
nodes = [n for m in (desk, server, ender, centauri) for n in m.build()]
stats = glb.write(out, nodes, 'Procedural model; contains no photographs')
for k, v in stats.items(): print(f'{k:24}{v:8}')
print(f'{sum(stats.values())} triangles, {os.path.getsize(out) / 1e6:.2f} MB, {time.time() - t:.1f} s')
