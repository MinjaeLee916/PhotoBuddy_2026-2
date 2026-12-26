"""PhotoBuddy R22 — 12mm hex wheel hub for 6mm D motor shaft (direct drive), + fit gauge.
Print orientation: axis = +z, motor side on the bed. Units mm.
"""
import sys, os, json, numpy as np
from manifold3d import Manifold, CrossSection

P = dict(
    hex_af=11.9,        # printed male hex across flats (wheel socket = 12.0)
    hex_len=6.0,        # how far the hex goes into the wheel (MEASURE wheel hex depth; keep <= depth)
    body_d=18.0, body_len=15.0,
    shaft_d=6.0, shaft_flat=2.5, bore_clear=0.15, bore_depth=12.0,   # ED37 6mm D shaft (flat 2.5 from centre)
    set_z=5.0,          # M3 set screw height (needs >= ~7mm of shaft inside the hub)
    m3_nut_af=5.8, m3_nut_t=2.7, m3_hole=3.3,
    m4_nut_af=7.3, m4_nut_t=3.5, m4_hole=4.4, m4_nut_z=12.8,
)
SEG = 96

def cyl(r, h, z0=0, seg=SEG):
    return Manifold.cylinder(h, r, r, seg).translate([0, 0, z0])

def hexprism(af, h, z0=0, rot=0):
    r = af / np.sqrt(3)              # circumradius
    pts = [(r * np.cos(np.radians(rot + 60 * i)), r * np.sin(np.radians(rot + 60 * i))) for i in range(6)]
    return Manifold.extrude(CrossSection([pts]), h).translate([0, 0, z0])

def box(x0, y0, z0, x1, y1, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

def hub(p=P):
    L1 = p['body_len']; top = L1 + p['hex_len']
    m = cyl(p['body_d'] / 2, L1)
    # hex with 0.6 chamfer at the tip (cone intersect)
    hx = hexprism(p['hex_af'], p['hex_len'], L1)
    r_c = p['hex_af'] / np.sqrt(3)
    cone = Manifold.cylinder(p['hex_len'] + 0.01, r_c + 3.0, r_c - 0.6 - 0.2, SEG).translate([0, 0, L1])
    cone = Manifold.cylinder(p['hex_len'] - 0.8, r_c + 1, r_c + 1, SEG).translate([0, 0, L1]) + \
           Manifold.cylinder(0.8, r_c + 0.2, r_c - 0.7, SEG).translate([0, 0, top - 0.8])
    m = m + (hx ^ cone)
    # 1mm edge chamfer on bed side (elephant foot) — small cone ring
    m = m - (cyl(p['body_d'] / 2 + 2, 0.6) - Manifold.cylinder(0.6, p['body_d'] / 2 - 0.6, p['body_d'] / 2, SEG))
    # D bore (flat toward +y)
    rb = p['shaft_d'] / 2 + p['bore_clear']
    dbore = cyl(rb, p['bore_depth'] + 0.01, -0.01) ^ box(-10, -10, -1, 10, p['shaft_flat'] + p['bore_clear'], p['bore_depth'] + 1)
    m = m - dbore
    m = m - Manifold.cylinder(0.8, rb + 0.6, rb, SEG).translate([0, 0, -0.01])     # lead-in chamfer
    # M3 set screw on the flat side (+y): radial hole + nut slot open to the bed face
    yz = p['shaft_flat'] + p['bore_clear']
    m = m - Manifold.cylinder(12, p['m3_hole'] / 2, p['m3_hole'] / 2, 32).rotate([-90, 0, 0]).translate([0, 0.5, p['set_z']])
    ny0 = yz + 1.2
    m = m - box(-p['m3_nut_af'] / 2, ny0, -1, p['m3_nut_af'] / 2, ny0 + p['m3_nut_t'], p['set_z'] + p['m3_nut_af'] * 0.58)
    # M4 nut slot (enters from +x side) + axial M4 clearance to the hex tip
    z0 = p['m4_nut_z']
    m = m - (hexprism(p['m4_nut_af'], p['m4_nut_t'], z0, rot=30) + box(0, -p['m4_nut_af'] / 2, z0, 12, p['m4_nut_af'] / 2, z0 + p['m4_nut_t']))
    m = m - cyl(p['m4_hole'] / 2, top - z0 + 1, z0 - 0.01, 32)
    return m

def gauge(p=P):
    """Hex fit gauge: 4 plugs AF 11.7/11.8/11.9/12.0 (1..4 dots), and 3 D-bore holes 6.1/6.2/6.3 in the bar."""
    afs = [11.7, 11.8, 11.9, 12.0]
    bar = box(-4, -11, 0, 4 + 3 * 17 + 8, 11, 3.0)
    m = bar
    for i, af in enumerate(afs):
        x = 4 + i * 17
        m = m + hexprism(af, 7, 3.0).translate([x, 0, 0])
        for k in range(i + 1):        # dots = size index
            m = m + cyl(0.7, 0.6, 3.0, 16).translate([x - 6 + k * 3.0 - (i * 1.5) + 4.5, -9.3, 0])
    return m

def gauge_d(p=P):
    """D-shaft fit ring: 3 D-holes (dia 6.1/6.2/6.3, flat 2.5+clr) — 1..3 notches."""
    m = box(0, 0, 0, 54, 16, 5)
    for i, c in enumerate([0.05, 0.10, 0.15]):
        x = 9 + i * 18; rb = 3 + c
        d = cyl(rb, 7, -1) ^ box(-10, -10, -2, 10, p['shaft_flat'] + c, 8)
        m = m - d.translate([x, 8, 0])
        for k in range(i + 1):
            m = m - box(x - 3 + k * 2.2, 14.6, 3.8, x - 2 + k * 2.2, 17, 6)
    return m

def to_stl(m, path):
    import trimesh
    mesh = m.to_mesh(); v = np.array(mesh.vert_properties)[:, :3]; f = np.array(mesh.tri_verts)
    t = trimesh.Trimesh(v, f); t.export(path)
    return t

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    info = {}
    parts = {'LD10H_Hex12_Hub_D6': (hub(), 2, 'PETG, 0.16mm, 벽 4, 채움 60%, 서포트 없음 (넓은 면이 바닥)'),
             'QC-H1_Hex12_Fit_Gauge': (gauge(), 1, 'PLA/PETG 0.16mm, 서포트 없음'),
             'QC-H2_D6_Bore_Gauge': (gauge_d(), 1, 'PLA/PETG 0.16mm, 서포트 없음')}
    for k, (m, n, note) in parts.items():
        t = to_stl(m, os.path.join(out, k + '.stl'))
        b = t.bounds; sz = [round(float(x), 1) for x in b[1] - b[0]]
        info[k] = dict(qty=n, size_mm=sz, watertight=bool(t.is_watertight), volume_cm3=round(t.volume / 1000, 2), print=note)
        print(k, sz, t.is_watertight, m.genus())
    info['_params'] = P
    json.dump(info, open(os.path.join(out, 'manifest_hub.json'), 'w'), ensure_ascii=False, indent=1)
