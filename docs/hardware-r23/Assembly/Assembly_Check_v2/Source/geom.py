"""Shared geometry for the 2026-12-12 assembly check (robot frame).
Robot frame (same as R22 parts_lower.py): x right +, y rearward +, z up, ground z=0,
wheel axle y=0 z=42.5.  Box (단프라 body) coords: box_y = y + 125, box_z = z - 30."""
import numpy as np
from manifold3d import Manifold, CrossSection

SEG = 40
def box(x0, y0, z0, x1, y1, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])
def zcyl(r, x, y, z0, z1, n=SEG):
    return Manifold.cylinder(z1 - z0, r, r, n).translate([x, y, z0])
def xcyl(r, x0, x1, y=0.0, z=42.5, n=SEG):
    return Manifold.cylinder(x1 - x0, r, r, n).rotate([0, 90, 0]).translate([x0, y, z])
def hexz(af, x, y, z0, z1, rot=0.0):
    R = af / np.sqrt(3)
    pts = [(R * np.cos(np.radians(rot + 60 * k)), R * np.sin(np.radians(rot + 60 * k))) for k in range(6)]
    return Manifold.extrude(CrossSection([pts]), z1 - z0).translate([x, y, z0])
def frame(origin, e1, e2, e3):
    """3x4 matrix mapping local (x,y,z) -> origin + x e1 + y e2 + z e3"""
    M = np.zeros((3, 4)); M[:, 0], M[:, 1], M[:, 2], M[:, 3] = e1, e2, e3, origin
    return M
def tf(m, M):
    return m.transform(M.tolist() if hasattr(M, 'tolist') else M)
def mirror_x(m):
    return m.mirror([1, 0, 0])

# ---------------------------------------------------------------- R22 numbers
ZA = 42.5; ZD0, ZD1 = 56.0, 66.0
M4 = 4.4
BLOCK_IN = (115.7, 127.7); BLOCK_OUT = (141.2, 153.2)
XI, XO = 121.7, 147.2
# body / stand (from the 12/12 spec page, box coords converted)
PLY_T = 10.0; PLY_Y0, PLY_Y1 = -222.0, -10.0; PLY_X = 157.0   # LD21 printed front extension (12/12)
ZP1 = ZD1 + PLY_T                      # plywood top 78
ROD_X = 134.0
B = np.array([ROD_X, -24.0, 98.0])     # rod bottom end (socket floor of the foot)
U = np.array([0.0, -146.0, 480.0]); U /= np.linalg.norm(U)
ROD_L = 500.0
T = B + ROD_L * U                      # rod top end (socket floor of the saddle)
# stand plate: front skin of the box between box z 420..900 leans back 100 mm
SLOPE = 100.0 / 480.0
ANG = np.arctan(SLOPE)
def skin_y(z):                         # front skin inner face y at ground height z (slanted part)
    return -225.0 + (z - 450.0) * SLOPE
PLATE_Z0 = 590.0                       # stand plate bottom edge (box 560)
PLATE_OFF = 14.0                       # plate front face = skin + 14 (monitor 10 thick sits in front)
PLATE_T = 6.0                          # 2 layers of 3 mm 단프라 (MEASURE)
# plate frame: x, t (normal, rearward, 0 = plate front face), s (up along the plate from bottom edge)
V_UP = np.array([0.0, np.sin(ANG), np.cos(ANG)])
N_BACK = np.array([0.0, np.cos(ANG), -np.sin(ANG)])
P0 = np.array([0.0, skin_y(PLATE_Z0) + PLATE_OFF, PLATE_Z0])
def plate_frame():
    return frame(P0, np.array([1.0, 0, 0]), N_BACK, V_UP)
def rod_frame(origin):
    e3 = U; e1 = np.array([1.0, 0, 0]); e2 = np.cross(e3, e1)
    return frame(origin, e1, e2, e3)

def to_trimesh(m):
    import trimesh
    mm = m.to_mesh()
    return trimesh.Trimesh(np.array(mm.vert_properties)[:, :3], np.array(mm.tri_verts), process=True)
