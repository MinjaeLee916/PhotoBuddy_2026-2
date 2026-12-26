"""R23 full-robot scene in robot coords (x right, y rearward, z up from ground). box_y = y+125, box_z = z-30."""
import numpy as np, pickle, trimesh, sys
sys.path.insert(0, '/tmp/r23/work')
from geom import box, zcyl, xcyl, frame, tf, Manifold, CrossSection, ANG, skin_y
M = pickle.load(open('/tmp/r23/data/meshes.pkl', 'rb'))

def vf(m):
    mm = m.to_mesh(); return (np.asarray(mm.vert_properties)[:, :3].astype(float), np.asarray(mm.tri_verts).astype(np.int64))
def man(V, F):
    import manifold3d
    return Manifold(mesh=manifold3d.Mesh(vert_properties=np.asarray(V, np.float32), tri_verts=np.asarray(F, np.uint32)))

P = {}   # name -> (V, F)
def add(name, V, F=None):
    if F is None: V, F = vf(V)
    P[name] = (V, F)

# ---- lower drive + stand from the 12/12 assembly check model
for k, (V, F) in M.items():
    if not k.startswith('asm:'): continue
    n = k[4:]
    if any(w in n for w in ('wall', 'column', '2F_floor')): continue
    if n == 'LD01-04_deck':
        d = man(V, F)
        for nm, b in (('LD01', box(-200, -100, 0, 0, 117, 100)), ('LD02', box(0, -100, 0, 200, 117, 100)),
                      ('LD03', box(-200, 117, 0, 0, 300, 100)), ('LD04', box(0, 117, 0, 200, 300, 100))):
            add(nm + '_deck', d ^ b)
        continue
    add(n, V, F)

# ---- camera lift on the 3F floor (lift frame -> robot: y+14, z+765)
LIFT = np.array([0.0, 14.0, 765.0])
for k, (V, F) in M.items():
    if k.startswith('lift:'): add('lift_' + k[5:], V + LIFT, F)

# ---- 단프라 body (R23: U-notch, flat rear 1F columns, back wall outside deck)
T3 = 3.0
def side_wall(s):
    prof = [(-225, 30), (258, 30), (258, 1310), (-125, 1310), (-125, 930), (-225, 450)]
    cs = CrossSection([[(y, z) for y, z in prof]])
    m = Manifold.extrude(cs, T3)                      # in local (y, z, x)
    m = m.transform([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]])    # local (y,z,x) -> robot (x,y,z)
    m = m.translate([157, 0, 0])
    m = m - box(150, -12, 0, 170, 12, 56)            # U-notch 24 x 26 for the hub
    if s < 0: m = m.mirror([1, 0, 0])
    return m
add('side_wall_R', side_wall(1)); add('side_wall_L', side_wall(-1))
add('front_wall_lower', box(-160, -225, 30, 160, -222, 450))
Mp = frame(np.array([0, -225.0, 450.0]), np.array([1.0, 0, 0]), np.array([0, np.cos(ANG), -np.sin(ANG)]), np.array([0, np.sin(ANG), np.cos(ANG)]))
Ls = 480 / np.cos(ANG)
slant = box(-160, 0, 0, 160, 3, Ls)
slant = slant - box(43 - 107, -5, 140, 43 + 107, 10, 140 + 315)     # monitor face 214 x 315
add('front_wall_slant', tf(slant, Mp) - box(-156, -260, 598, -64, -100, 655))   # printer opening x -156..-64, box z 568..625
add('front_wall_upper', box(-160, -125, 930, 160, -122, 1310) - box(-10 - 110, -130, 930, -10 + 110, -110, 1255))  # camera window 220 x 325
add('back_wall', box(-160, 255, 30, 160, 258, 1310) - box(-110, 250, 80, 110, 262, 290))   # rear door 220 x 210
for s, sn in ((1, 'R'), (-1, 'L')):
    def sb(x0, y0, z0, x1, y1, z1):
        b = box(x0, y0, z0, x1, y1, z1); return b if s > 0 else b.mirror([1, 0, 0])
    add('col1F_front_' + sn, sb(117, -222, 76, 157, -182, 330))
    add('col1F_rear_' + sn, sb(117, 243, 66, 157, 255, 330))          # flat 40 x 12
    add('col2F_rear_' + sn, sb(117, 215, 334, 157, 255, 735))
    add('col3F_front_' + sn, sb(117, -110, 765, 157, -70, 1310))
    add('col3F_rear_' + sn, sb(117, 215, 765, 157, 255, 1310))
fl2 = box(-157, -222, 330, 157, 252, 334)
for s in (1, -1): fl2 = fl2 - box(s * 134 - 6, -115, 300, s * 134 + 6, -75, 340)   # rod slots 12 x 40
fl2 = fl2 - zcyl(15, 100, 175, 300, 340)                                         # H1
add('floor_2F', fl2)
fl3 = box(-157, -112, 735, 157, 255, 765) - box(-150, -105, 738, 150, 248, 762)  # shelf box (hollow)
fl3 = fl3 - zcyl(20, 112, 35, 700, 800)                                          # H2
add('floor_3F', fl3)
add('lid', box(-160, -125, 1310, 160, 258, 1313))

# ---- electronics / small parts (boxes)
def eb(name, x0, y0, z0, x1, y1, z1): add(name, box(x0, y0, z0, x1, y1, z1))
eb('PB16B_power_plate', -80, 95, 334, 80, 225, 340)
eb('T_bus', -70, 200, 340, 10, 215, 352)
eb('D1_EK366', -75, 110, 340, -25, 135, 358)
eb('D2_EK366', -15, 110, 340, 35, 135, 358)
eb('D4A_XL4015', -75, 150, 340, -21, 176, 354)
eb('D4B_XL4015', -15, 150, 340, 39, 176, 354)
eb('F0_fuse', 30, 120, 66, 60, 140, 82)
eb('S0_switch', -12, 247, 302, 12, 255, 318)
eb('PB18SW_switch_plate', -30, 251, 290, 30, 255, 328)
eb('PB16A_pi_plate', 151, -40, 1098, 157, 132, 1270)
eb('Pi4', 128, -30, 1110, 151, 55, 1166)
eb('ESP32', 128, 70, 1180, 151, 125, 1208)
eb('TS_A', 140, 60, 795, 151, 90, 825)
eb('TS_B', 140, 100, 795, 151, 130, 825)
eb('LAN_cable_dummy', 0, 0, 0, 0.01, 0.01, 0.01)
for i, (x, y) in enumerate([(-64, 74), (54, 74), (-64, 134), (54, 134)]):
    add(f'PB18S_sleeve_{i}', zcyl(5, x, y, 741, 765))
add('LD16_guard', box(-79, 39, 160, 79, 111, 192) - box(-75, 43, 150, 75, 107, 188))

def mesh(name):
    return P[name]
if __name__ == '__main__':
    for k, (V, F) in P.items(): print(k, len(F), V.min(0).round(0), V.max(0).round(0))
    pickle.dump(P, open('/tmp/r23/data/scene.pkl', 'wb'))
