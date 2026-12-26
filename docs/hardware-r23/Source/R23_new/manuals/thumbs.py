import sys, os, glob, numpy as np, trimesh
sys.path.insert(0, '/tmp/r23/work')
from zr2 import render
from PIL import Image
OUT = '/tmp/r23/data/thumbs'; os.makedirs(OUT, exist_ok=True)
H = '/mnt/project-files/hw_r22/'
src = {}
for f in glob.glob(H + 'lower_ref_2026-12-12/STL/*.stl'): src[os.path.basename(f)[:-4]] = (f, 'old')
for f in glob.glob(H + 'wheel_hub_2026-12-12/*.stl') + glob.glob(H + 'front_ext_2026-12-12/*.stl') + glob.glob(H + 'assembly_check_2026-12-12/STL_Print/*.stl') + glob.glob(H + 'lock_pin_2026-12-12/*.stl') + glob.glob(H + 'missing_cad_2026-12-12/*.stl'):
    src[os.path.basename(f)[:-4]] = (f, 'new')
src['PB17_S1_Printer_Cradle'] = (H + 'S1_patch_2026-12-08/PhotoBuddy_HW_R22/PB17/PB17_S1_Printer_Cradle.stl', 'old')
COL = {'old': (0.45, 0.62, 0.85), 'new': (0.96, 0.56, 0.16)}
for n, (f, k) in sorted(src.items()):
    t = trimesh.load(f)
    if len(t.faces) > 40000: t = t.simplify_quadric_decimation(face_count=40000)
    V = t.vertices - t.bounds.mean(0)
    img = render([dict(V=V, F=t.faces, col=COL[k], oid=1)], 28, -58, 300, 300, pad=0.08)
    Image.fromarray((img * 255).astype('uint8')).save(f'{OUT}/{n}.png')
    print(n, k, len(t.faces))
