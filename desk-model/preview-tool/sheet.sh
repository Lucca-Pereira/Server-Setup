#!/bin/bash
# sheet.sh out.png  shots...   -> renders the shots and puts them on one contact sheet
cd "$(dirname "$0")/.."; O=$1; S=$2
nice taskset -c 0-3 .venv/bin/python preview-tool/shoot.py "glb=${GLB:-desk.glb}&pre=_t_&pose=${POSE:-}&s=$S" || exit 1
.venv/bin/python - "$O" "$S" <<'P'
import sys, os
from PIL import Image
n = [s.split(':')[0] for s in sys.argv[2].split(';')]; k = 2 if len(n) > 1 else 1
im = Image.new('RGB', (1000 * k, 800 * ((len(n) + k - 1) // k)))
for i, a in enumerate(n): p = f'previews/_t_{a}.png'; im.paste(Image.open(p).convert('RGB'), (i % k * 1000, i // k * 800)); os.remove(p)
im.save(sys.argv[1])
P
