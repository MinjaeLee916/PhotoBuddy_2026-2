"""PhotoBuddy R22 - missing mount CAD (2026-12-12).
Makes STL (print orientation) + PNG previews for:
 PB17-M1 monitor shoe, PB17-P2 printer shelf, PB17-P3 printer niche bezel,
 PB16-A Pi4+ESP32 plate, PB16-B power plate, PB18-SW switch plate,
 PB18-G1/G2 cable grommet, PB18-W washer strip, PB18-L L-bracket, PB18-S M5 sleeve.
Units mm. Requires manifold3d, trimesh, numpy, matplotlib.
"""
import sys, os, json, numpy as np, trimesh
from manifold3d import Manifold, CrossSection

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
M4 = 4.5          # M4 clearance
M5 = 5.5
SEG = 48

def box(x0, y0, z0, x1, y1, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

def cylz(r, z0, z1, x=0, y=0, seg=SEG):
    return Manifold.cylinder(z1 - z0, r, r, seg).translate([x, y, z0])

def cyly(r, y0, y1, x=0, z=0):  # axis along +y
    return Manifold.cylinder(y1 - y0, r, r, SEG).rotate([-90, 0, 0]).translate([x, y0, z])

def prism_yz(pts, x0, x1):
    """extrude a polygon given in (y,z) along x from x0 to x1 (polygon forced CCW)"""
    p = np.array(pts, float)
    if 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]) < 0:
        p = p[::-1]
    return _map_yz(Manifold.extrude(CrossSection([p]), x1 - x0), x0)

def _map_yz(m, x0):
    mesh = m.to_mesh()
    v = np.array(mesh.vert_properties)[:, :3]
    v2 = np.stack([v[:, 2] + x0, v[:, 0], v[:, 1]], 1)
    tri = np.array(mesh.tri_verts)
    # the map (x,y,z)->(z,x,y) is a rotation (even permutation) so winding stays valid
    return Manifold(trimesh_to_mesh(v2, tri))

def trimesh_to_mesh(v, f):
    from manifold3d import Mesh
    return Mesh(vert_properties=np.asarray(v, dtype=np.float32), tri_verts=np.asarray(f, dtype=np.uint32))

def to_tm(m):
    mesh = m.to_mesh()
    tm = trimesh.Trimesh(np.array(mesh.vert_properties)[:, :3], np.array(mesh.tri_verts), process=True)
    return tm

def on_bed(tm):
    tm = tm.copy()
    b = tm.bounds
    tm.apply_translation([-(b[0][0] + b[1][0]) / 2, -(b[0][1] + b[1][1]) / 2, -b[0][2]])
    return tm

def rot(tm, axis, deg):
    tm = tm.copy()
    tm.apply_transform(trimesh.transformations.rotation_matrix(np.radians(deg), axis))
    return tm

parts = {}   # name -> dict(tm=print-oriented trimesh, asm=assembly-oriented trimesh or None, qty, note)

# ---------------------------------------------------------------- PB17-M1 monitor shoe
# Assembly frame: wall outer face is z=0 plane... we model in a local frame:
#  x = along wall (horizontal), y = up the wall, z = out of the wall (toward the user).
#  Monitor (10 thick) sits in the 12 mm gap z 4..16 on the ledge top y=4.
GAP = 12.0
def monitor_shoe():
    m = box(-35, -30, 0, 35, 16, 4)                          # flange behind (on the wall) + back tab
    m = m + box(-35, 0, 0, 35, 4, 4 + GAP + 3)               # ledge
    m = m + box(-35, 4, 4 + GAP, 35, 10, 4 + GAP + 3)        # front lip (6 mm over the bezel)
    for sx in (-22, 22):                                      # vertical slots (9.5 mm travel)
        m = m - (box(sx - M4 / 2, -23.25, -1, sx + M4 / 2, -12.75, 5)
                 + cylz(M4 / 2, -1, 5, sx, -23.25) + cylz(M4 / 2, -1, 5, sx, -12.75))
    # chamfer outer corners of the lip a little (looks/feel)
    return m
m = monitor_shoe()
asm = to_tm(m)
pr = on_bed(rot(asm, [0, 1, 0], 90))      # lay on its side: L-profile on the bed, no overhangs
parts['PB17-M1_Monitor_Shoe'] = dict(tm=pr, asm=asm, qty=4,
    note='모니터 받침 발. 아래 2개 고정, 위 2개는 긴 구멍으로 내려 눌러 고정. 옆으로 눕혀 출력(서포트 없음)')

# ---------------------------------------------------------------- PB17-P2 printer shelf
# Assembly frame: x across body, y inward from the INNER face of the front wall (y=0), z up, shelf top z=0.
def printer_shelf():
    m = box(-60, 0, -74, 60, 4, 0)                              # wall plate (bolts stay below the bezel)
    m = m + box(-52, 0, -5, 52, 98, 0)                          # shelf
    for s in (-1, 1):
        m = m + box(s * 45.75 if s > 0 else -49.75, 0, 0, 49.75 if s > 0 else -45.75, 98, 6)   # side rails (cradle 90.5 wide)
        m = m + prism_yz([(4, -5), (78, -5), (4, -60)], s * 25 - 2.5, s * 25 + 2.5)  # gussets
    m = m + prism_yz([(91.5, 0), (98, 0), (98, 6.5)], -45.75, 45.75)        # back stop (45 deg, prints without support)
    m = m - box(-18, 25, -6, 18, 70, 1)                           # cable window under the cradle floor window
    for x in (-48, 48):
        for z in (-22, -66):
            m = m - cyly(M4 / 2, -1, 5, x, z)
    return m
asm = to_tm(printer_shelf())
pr = on_bed(rot(asm, [1, 0, 0], 90))        # wall plate on the bed
parts['PB17-P2_Printer_Shelf'] = dict(tm=pr, asm=asm, qty=1,
    note='인화기 선반. 앞벽 안쪽에 M4 4개. 기존 받침(PB17_S1_Printer_Cradle)을 레일 사이에 얹음. 벽 붙는 판을 바닥에 두고 출력')

# ---------------------------------------------------------------- PB17-P3 printer niche bezel
# Same frame as the shelf. Front wall: y -3..0 (3 mm 단프라). Window (clear) x ±50, z 4..96.
def niche_bezel():
    m = box(-68, -6.5, -14, 68, -3, 114)                         # front frame 136 x 128 x 3.5
    m = m + box(-52, -3, 2, 52, 0, 98)                            # tongue lining the cut edge
    m = m - box(-50, -8, 4, 50, 1, 96)                            # window
    for x in (-59, 59):
        for z in (28, 72):
            m = m - cyly(M4 / 2, -8, 1, x, z)
            cone = Manifold.cylinder(2.1, 4.1, M4 / 2, SEG).rotate([-90, 0, 0]).translate([x, -6.5, z])
            m = m - cone                                          # countersink for M4 flat head
    return m
asm = to_tm(niche_bezel())
pr = on_bed(rot(asm, [1, 0, 0], 90))        # front face on the bed
parts['PB17-P3_Printer_Niche_Bezel'] = dict(tm=pr, asm=asm, qty=1,
    note='인화기 창 테두리. 앞벽 104x96 구멍에 끼우고 M4 접시머리 4개. 앞면을 바닥에 두고 출력')

# ---------------------------------------------------------------- PB16-A Pi 4 + ESP32 plate
# Local frame: x along the wall (horizontal), y up, z inward (away from the wall). Plate z 0..4.
def pi_plate():
    m = box(-50, 0, 0, 50, 172, 4)
    # Pi 4: board 85 (along y, USB end down at y=70) x 56; holes 58 x 49
    for x in (-24.5, 24.5):
        for y in (93.5, 151.5):
            m = m + cylz(3.3, 0, 10, x, y)
            m = m - cylz(1.1, 1.5, 11, x, y)                      # M2.5 tap (or M2 tapping screw)
    # ESP32 DevKitC (54.4 x 27.9): two end posts, board top face ~ z 30.6
    for s in (-1, 1):
        x0, x1 = (24.6, 31.0) if s > 0 else (-31.0, -24.6)
        m = m + box(x0, 21, 0, x1, 49, 29)
    # tie arch across the WROOM module (antenna end = +x)
    m = m + box(11, 13, 0, 17, 17, 9) + box(11, 53, 0, 17, 57, 9) + box(11, 13, 6, 17, 57, 9)
    m = m - box(11.5, 17, -1, 16.5, 53, 6)                        # tie passes under the arch
    # mounting holes (washer-strip spacing 44)
    for x in (-22, 22):
        for y in (7, 165):
            m = m - cylz(M4 / 2, -1, 5, x, y)
    # wire tie slots on the sides
    for y in (40, 110, 140):
        for x in (-45, 45):
            m = m - box(x - 1.2, y - 2.25, -1, x + 1.2, y + 2.25, 5)
    return m
asm = to_tm(pi_plate())
parts['PB16-A_Pi4_ESP32_Plate'] = dict(tm=on_bed(asm), asm=asm, qty=1,
    note='Pi 4 + ESP32 판. 오른쪽 옆문 안쪽 벽에 세로로 M4 4개. Pi는 M2.5x8 4개, ESP32는 양끝 받침에 얹고 케이블타이 1개')

# ---------------------------------------------------------------- PB16-B power plate (converters)
def power_plate():
    m = box(-80, 0, 3, 80, 130, 6)                                # top skin
    m = m + (box(-80, 0, 0, 80, 130, 3) - box(-75, 5, -1, 75, 125, 4))   # perimeter rib = tie channel behind
    for x in (-22, 22):
        for y in (7, 123):
            m = m + box(x - 6, y - 6, 0, x + 6, y + 6, 3)
            m = m - cylz(M4 / 2, -1, 7, x, y)
    for x in (-55, 0, 55):
        for y in (35, 95):
            m = m + box(x - 3, y - 3, 0, x + 3, y + 3, 3)        # pillars
    for x in np.arange(-70, 71, 20):
        for y in np.arange(15, 116, 20):
            m = m - box(x - 1.3, y - 2.4, -1, x + 1.3, y + 2.4, 7)
    return m
asm = to_tm(power_plate())
parts['PB16-B_Power_Plate'] = dict(tm=on_bed(asm), asm=asm, qty=1,
    note='전원판. 강압 모듈 3개(D1·D2 EK366, D4 XL4015)·단자대·퓨즈홀더를 케이블타이로 묶음. 뒷문 옆 벽에 M4 4개')

# ---------------------------------------------------------------- PB18-SW switch plate
def switch_plate():
    m = box(-30, -20, 0, 30, 20, 4)
    m = m - cylz(6.2, -1, 5, 0, 0, 64)
    for x in (-22, 22):
        m = m - cylz(M4 / 2, -1, 5, x, 0)
    return m
asm = to_tm(switch_plate())
parts['PB18-SW_Switch_Plate'] = dict(tm=on_bed(asm), asm=asm, qty=1,
    note='토글 스위치 판(구멍 Ø12.4). 뒷벽 안쪽에 대고 스위치 너트로 같이 조임 + M4 2개. 스위치 목 굵기 실측')

# ---------------------------------------------------------------- PB18-G grommet (2 pcs)
def grommet_front():
    m = cylz(21, 0, 2, seg=96) + cylz(15.0, 0, 7, seg=96)
    return m - cylz(12, -1, 8, seg=96)
def grommet_back():
    return cylz(21, 0, 2, seg=96) - cylz(15.15, -1, 3, seg=96)
asm = to_tm(grommet_front())
parts['PB18-G1_Grommet_Front'] = dict(tm=on_bed(asm), asm=asm, qty=2,
    note='전선 구멍 링(앞). 단프라에 Ø31 구멍 → 앞에서 끼움')
asm = to_tm(grommet_back())
parts['PB18-G2_Grommet_Back'] = dict(tm=on_bed(asm), asm=asm, qty=2,
    note='전선 구멍 링(뒤). 안쪽에서 G1 관에 눌러 끼움(헐거우면 테이프 한 바퀴)')

# ---------------------------------------------------------------- PB18-W washer strip
def washer_strip():
    m = box(-30, -7.5, 0, 30, 7.5, 2.4)
    for x in (-22, 22):
        m = m - cylz(M4 / 2, -1, 3, x, 0)
    return m
asm = to_tm(washer_strip())
parts['PB18-W_Washer_Strip'] = dict(tm=on_bed(asm), asm=asm, qty=40,
    note='와셔띠 60x15x2.4, 구멍 간격 44. 단프라 반대쪽 면에 대서 볼트가 판을 찢지 않게')

# ---------------------------------------------------------------- PB18-L L-bracket
def l_bracket():
    m = box(-30, 0, 0, 30, 30, 4) + box(-30, 0, 0, 30, 4, 30)
    m = m + prism_yz([(4, 4), (24, 4), (4, 24)], -2.0, 2.0)
    for x in (-22, 22):
        m = m - cylz(M4 / 2, -1, 5, x, 18.5)
        m = m - cyly(M4 / 2, -1, 5, x, 18.5)
    return m
asm = to_tm(l_bracket())
parts['PB18-L_L_Bracket'] = dict(tm=on_bed(asm), asm=asm, qty=22,
    note='L브래킷 60x30x30, 구멍 간격 44(와셔띠와 같음). 벽↔데크 8, 선반 박스 8, 윗판 4, 여유 2')

# ---------------------------------------------------------------- PB18-S M5 sleeve
asm = to_tm(cylz(5, 0, 24, seg=64) - cylz(M5 / 2, -1, 25, seg=48))
parts['PB18-S_M5_Sleeve_D10x24'] = dict(tm=on_bed(asm), asm=asm, qty=8,
    note='M5 슬리브 Ø10x24. 선반 박스(30mm 샌드위치) 볼트 자리에 넣어 눌림 방지. 채움 100%')

# ---------------------------------------------------------------- export
info = {}
for name, p in parts.items():
    tm = p['tm']
    assert tm.is_watertight and tm.is_winding_consistent and tm.volume > 0, name
    tm.export(os.path.join(OUT, name + '.stl'))
    info[name] = dict(qty=p['qty'], size_mm=[round(float(v), 1) for v in tm.extents],
                      volume_cm3=round(tm.volume / 1000, 2), note=p['note'])
    print(name, info[name]['size_mm'], info[name]['volume_cm3'], 'cm3 x', p['qty'])
json.dump(info, open(os.path.join(OUT, 'manifest_missing_cad.json'), 'w'), ensure_ascii=False, indent=1)
import pickle
pickle.dump({k: (v['asm'].vertices, v['asm'].faces) for k, v in parts.items()}, open('/home/user/work/asm.pkl', 'wb'))
