"""PB17 printer cradle for THOUSTA S1 (83x83x44). Open top (lid + paper exit), side windows for ports/buttons."""
import sys, numpy as np, trimesh
from manifold3d import Manifold
out = sys.argv[1]
P = 83.0; C = 0.75; T = 3.0; FLOOR = 3.0; H = 22.0          # printer, clearance/side, wall, floor, wall height
IN = P + 2 * C; OUT = IN + 2 * T
def box(x0, y0, z0, x1, y1, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])
def cyl(r, z0, z1, x, y):
    return Manifold.cylinder(z1 - z0, r, r, 64).translate([x, y, z0])
o = OUT / 2; i = IN / 2
body = box(-o, -o, 0, o, o, FLOOR + H) - box(-i, -i, FLOOR, i, i, FLOOR + H + 1)
# rounded-ish outer corners: chamfer 3 mm
for sx in (1, -1):
    for sy in (1, -1):
        cut = Manifold.cube([6, 6, FLOOR + H + 2]).translate([-3, -3, -1]).rotate([0, 0, 45]).translate([sx * o, sy * o, 0])
        body = body - cut
W = 50.0; ZW = FLOOR + 6.0                                   # side windows: 50 wide, from 6 mm above floor
body = body - box(-W / 2, -o - 1, ZW, W / 2, -i + 0.01, FLOOR + H + 1)   # front
body = body - box(-W / 2, i - 0.01, ZW, W / 2, o + 1, FLOOR + H + 1)     # back
body = body - box(-o - 1, -W / 2, ZW, -i + 0.01, W / 2, FLOOR + H + 1)   # left
body = body - box(i - 0.01, -W / 2, ZW, o + 1, W / 2, FLOOR + H + 1)     # right
body = body - box(-20, -20, -1, 20, 20, FLOOR + 1)                       # floor window (cable / weight)
for sx in (1, -1):
    for sy in (1, -1):
        body = body - cyl(2.25, -1, FLOOR + 1, sx * 32, sy * 32)          # 4x M4 mounting holes
        body = body - cyl(4.2, FLOOR - 1.5, FLOOR + 1, sx * 32, sy * 32)  # head recess (1.5 deep)
m = body.to_mesh()
tm = trimesh.Trimesh(np.array(m.vert_properties)[:, :3], np.array(m.tri_verts), process=True)
assert tm.is_watertight and tm.is_winding_consistent and tm.volume > 0
tm.export(out)
print('size', tm.extents.round(2), 'volume_cm3', round(tm.volume / 1000, 2), 'tris', len(tm.faces), 'watertight', tm.is_watertight)
