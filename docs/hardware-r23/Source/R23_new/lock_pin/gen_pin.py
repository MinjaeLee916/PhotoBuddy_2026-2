"""Printed stand-in for the R22 lock pin (steel/M6 Ø6 x 32). Same fit points as the steel pin:
UM11 carrier socket Ø5.9 x 10.8 deep (press), carriage guide bore Ø6.4, backbone holes Ø6.6 (8 mm engagement).
Printed LYING DOWN (layers run along the pin) because the carriage load shears ACROSS the pin.
A 0.4 mm flat on the underside keeps it on the bed. 0.6 mm chamfer on both ends.
"""
import sys, os, numpy as np, trimesh
from manifold3d import Manifold, CrossSection
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
L = 32.0
for d in (5.8, 5.9, 6.0):
    r = d / 2
    body = Manifold.cylinder(L - 1.2, r, r, 96).translate([0, 0, 0.6])
    body = body + Manifold.cylinder(0.6, r - 0.6, r, 96) + Manifold.cylinder(0.6, r, r - 0.6, 96).translate([0, 0, L - 0.6])
    body = body - Manifold.cube([20, 20, L + 2]).translate([-10, -20 - (r - 0.4), -1])   # flat (y = -(r-0.4))
    body = body.rotate([0, 90, 0])                                                        # axis along x
    tm = trimesh.Trimesh(np.array(body.to_mesh().vert_properties)[:, :3], np.array(body.to_mesh().tri_verts), process=True)
    # put the flat on the bed: flat normal is -y -> rotate so -y becomes -z
    tm.apply_transform(trimesh.transformations.rotation_matrix(np.radians(-90), [1, 0, 0]))
    b = tm.bounds; tm.apply_translation([-(b[0][0] + b[1][0]) / 2, -(b[0][1] + b[1][1]) / 2, -b[0][2]])
    assert tm.is_watertight and tm.volume > 0
    name = f'UM22_Lock_Pin_Printed_D{d:.1f}.stl'
    tm.export(os.path.join(OUT, name)); print(name, tm.extents.round(2), 'flat on bed:', abs(tm.bounds[0][2]) < 1e-6)
