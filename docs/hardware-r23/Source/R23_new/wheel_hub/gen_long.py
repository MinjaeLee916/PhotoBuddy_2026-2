"""PhotoBuddy R22 — long drive shaft + hex hub so the 12mm-hex wheel stays at x = ±190
with the existing LD05 motor mount, LD06 bushing blocks and LD09 sleeves.
Robot x (right side): plate 82..88 | LD20A 88.8..164 (D6 socket, collar, journal, hex key)
| LD20B 152..(wheel hex) . Built along z = robot x; STLs are re-based to z=0 for printing.
"""
import sys, os, json, numpy as np
from manifold3d import Manifold, CrossSection
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_hub import cyl, hexprism, box, SEG

P = dict(
    # fixed by R22 parts (parts_lower.chain)
    x_start=88.8,            # 0.8 after LD05 plate face (88)
    x_collar=(114.4, 116.9), # thrust collar Ø16 against inner sleeve flange (117.1)
    x_nose=152.0,            # hub nose against outer sleeve flange (151.8)
    sock_d=22.0,             # same OD as old coupler LD07
    collar_d=16.0, journal_d=12.0,   # journal turns in LD09 bore 12.4
    # motor shaft (JGB37, 6mm D) — MEASURE how far it sticks out past LD05 face
    shaft_d=6.0, shaft_flat=2.5, bore_clear=0.15, bore_depth=14.0, set_z=3.5,
    # key between the two parts
    key_af=9.0, key_len=12.0, key_clear=0.25, pin_x=158.0,
    # wheel
    wheel_inner=171.0,       # wheel inner face (wheel 38 wide, centre 190)
    hex_open_from_inner=16.0,  # MEASURE: wheel inner face -> hex socket opening (shoulder)
    # wheel end copies EL-TH6 (brass 12mm hex coupler, L18: round Ø12 x 12 + hex 12 x 6, M4 wheel screw)
    hex_af=11.9, hex_len=6.0, neck_d=12.0, neck_len=12.0, body_d=18.0, nose_d=16.0,
    m3_hole=3.3, m3_nut_af=5.8, m3_nut_t=2.7,
    m4_hole=4.4, m4_nut_af=7.3, m4_nut_t=3.5,
)

def zc(r, z0, z1, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, r, seg).translate([0, 0, z0])

def m3_cross(z, nut_side=+1, reach=12):
    """M3 bolt hole across the axis (along y) at height z, nut pocket on +y open to +x."""
    h = Manifold.cylinder(2 * reach, P['m3_hole'] / 2, P['m3_hole'] / 2, 32).rotate([90, 0, 0]).translate([0, reach, z])
    return h

def part_a(p=P):
    x0 = p['x_start']; c0, c1 = p['x_collar']; xn = p['x_nose']; xk = xn + p['key_len']
    m = zc(p['sock_d'] / 2, x0, c0) + zc(p['collar_d'] / 2, c0 - 0.01, c1) + zc(p['journal_d'] / 2, c1 - 0.01, xn)
    # hex key with 0.6 lead chamfer
    key = hexprism(p['key_af'], xk - xn + 0.01, xn - 0.01)
    rc = p['key_af'] / np.sqrt(3)
    key = key ^ (zc(rc + 1, xn - 1, xk - 0.6) + Manifold.cylinder(0.6, rc + 0.1, rc - 0.6, SEG).translate([0, 0, xk - 0.6]))
    m = m + key
    # chamfers: socket outer edge (bed side), journal shoulder fillet-ish cone
    m = m - (zc(p['sock_d'] / 2 + 2, x0 - 1, x0 + 0.6) - Manifold.cylinder(0.6, p['sock_d'] / 2 - 0.6, p['sock_d'] / 2, SEG).translate([0, 0, x0]))
    # D socket (flat toward +y)
    rb = p['shaft_d'] / 2 + p['bore_clear']
    d = zc(rb, x0 - 1, x0 + p['bore_depth']) ^ box(-10, -10, x0 - 2, 10, p['shaft_flat'] + p['bore_clear'], x0 + p['bore_depth'])
    m = m - d - Manifold.cylinder(0.8, rb + 0.6, rb, SEG).translate([0, 0, x0 - 0.01])
    # two M3 set screws: on the flat (+y) and at 90 deg (+x), nut slots open to the bed face
    zs = x0 + p['set_z']; yf = p['shaft_flat'] + p['bore_clear']
    m = m - Manifold.cylinder(14, p['m3_hole'] / 2, p['m3_hole'] / 2, 32).rotate([-90, 0, 0]).translate([0, 0.5, zs])
    m = m - box(-p['m3_nut_af'] / 2, yf + 2.5, x0 - 1, p['m3_nut_af'] / 2, yf + 2.5 + p['m3_nut_t'], zs + p['m3_nut_af'] * 0.58)
    m = m - Manifold.cylinder(14, p['m3_hole'] / 2, p['m3_hole'] / 2, 32).rotate([0, 90, 0]).translate([0.5, 0, zs])
    m = m - box(rb + 2.5, -p['m3_nut_af'] / 2, x0 - 1, rb + 2.5 + p['m3_nut_t'], p['m3_nut_af'] / 2, zs + p['m3_nut_af'] * 0.58)
    # cross pin hole through the key (axial lock to LD20B)
    m = m - m3_cross(p['pin_x'])
    return m

def part_b(p=P):
    xn = p['x_nose']; xh = p['wheel_inner'] + p['hex_open_from_inner']; xt = xh + p['hex_len']
    xb = xh - p['neck_len']
    m = zc(p['nose_d'] / 2, xn, xn + 2.0) + zc(p['body_d'] / 2, xn + 1.99, xb) + zc(p['neck_d'] / 2, xb - 0.01, xh)
    m = m - (zc(p['body_d'] / 2 + 1, xb - 0.8, xb + 0.01) - Manifold.cylinder(0.8, p['body_d'] / 2, p['body_d'] / 2 - 0.8, SEG).translate([0, 0, xb - 0.8]))
    hx = hexprism(p['hex_af'], p['hex_len'], xh)
    rc = p['hex_af'] / np.sqrt(3)
    m = m + (hx ^ (zc(rc + 1, xh - 1, xt - 0.8) + Manifold.cylinder(0.8, rc + 0.2, rc - 0.7, SEG).translate([0, 0, xt - 0.8])))
    # key socket
    ka = p['key_af'] + p['key_clear']
    m = m - hexprism(ka, p['key_len'] + 0.5, xn - 0.01) - Manifold.cylinder(0.6, ka / np.sqrt(3) + 0.6, ka / np.sqrt(3), SEG).translate([0, 0, xn - 0.01])
    # cross pin: M3 through, nut pocket on -y side, head side counterbore on +y
    m = m - m3_cross(p['pin_x'])
    yb = p['body_d'] / 2
    m = m - hexprism(p['m3_nut_af'], 4, 0, rot=0).rotate([90, 0, 0]).translate([0, -yb + 2.2, p['pin_x']])
    m = m - Manifold.cylinder(4, 3.2, 3.2, 32).rotate([-90, 0, 0]).translate([0, yb - 2.0, p['pin_x']])
    # M4 nut (side slot, +x) just below the hex + axial M4 hole to the tip
    zn = xb - 5.0
    m = m - (hexprism(p['m4_nut_af'], p['m4_nut_t'], zn, rot=30) + box(0, -p['m4_nut_af'] / 2, zn, 12, p['m4_nut_af'] / 2, zn + p['m4_nut_t']))
    m = m - zc(p['m4_hole'] / 2, zn - 0.01, xt + 1, 32)
    return m

def mesh(m, z0):
    t = m.translate([0, 0, -z0]).to_mesh()
    import trimesh
    return trimesh.Trimesh(np.array(t.vert_properties)[:, :3], np.array(t.tri_verts))

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    A, B = part_a(), part_b()
    assert (A ^ B).volume() < 1e-6, 'A/B overlap'
    info = {}
    for name, m, z0, n, note in [('LD20A_Drive_Shaft_D6', A, P['x_start'], 2, 'PETG 0.16mm, 벽 5, 채움 100%(축 부분), 넓은 쪽(모터 구멍) 바닥, 브림 5mm, 서포트 없음'),
                                 ('LD20B_Wheel_Hub_Hex12', B, P['x_nose'], 2, 'PETG 0.16mm, 벽 4, 채움 60%, 코(Ø16) 쪽 바닥, 서포트 없음')]:
        t = mesh(m, z0); t.export(os.path.join(out, name + '.stl'))
        b = t.bounds; info[name] = dict(qty=n, size_mm=[round(float(v), 1) for v in b[1] - b[0]], watertight=bool(t.is_watertight),
                                         volume_cm3=round(t.volume / 1000, 2), robot_x=[round(z0, 1), round(z0 + float(b[1][2]), 1)], print=note)
        print(name, info[name])
    info['_params'] = P
    json.dump(info, open(os.path.join(out, 'manifest_long_hub.json'), 'w'), ensure_ascii=False, indent=1)
