import sys, os, json, numpy as np, trimesh
from geom import *
import parts_new as pn, asm
OUT = sys.argv[1]; os.makedirs(OUT + '/STL_Print', exist_ok=True)
items = [('LD17b_rev2_BTS7960_Stand_x2', pn.ld17b_local()),
         ('PB19-F_Rod_Foot_R', pn.rod_foot_print(1)), ('PB19-F_Rod_Foot_L', pn.rod_foot_print(-1)),
         ('PB19-T_Rod_Saddle_R', pn.rod_saddle_print(1)), ('PB19-T_Rod_Saddle_L', pn.rod_saddle_print(-1)),
         ('PB20-M_Monitor_Cradle_Portrait', pn.monitor_cradle_print()), ('PB20-P_Printer_Shelf', pn.printer_shelf_print())]
man = {}
for n, m in items:
    t = to_trimesh(m)
    t.apply_translation([-(t.bounds[0][0] + t.bounds[1][0]) / 2, -(t.bounds[0][1] + t.bounds[1][1]) / 2, -t.bounds[0][2]])
    assert t.is_watertight and t.volume > 0, n
    t.export(f'{OUT}/STL_Print/{n}.stl')
    man[n] = dict(size_mm=[round(float(v), 1) for v in t.extents], volume_cm3=round(float(t.volume) / 1000, 1), watertight=bool(t.is_watertight))
    print(n, man[n])
# assembly in robot coordinates (one coloured 3MF + per-group STLs)
P = asm.build()
sc = trimesh.Scene()
for n, (m, c, g) in P.items():
    t = to_trimesh(m); t.visual.face_colors = (np.array(list(c) + [1.0]) * 255).astype(np.uint8)
    sc.add_geometry(t, node_name=n.replace(' ', '_'), geom_name=n.replace(' ', '_'))
open(f'{OUT}/Assembly_robot_coords.3mf', 'wb').write(trimesh.exchange.threemf.export_3MF(sc))
json.dump(man, open(f'{OUT}/manifest_new_parts.json', 'w'), indent=1)
