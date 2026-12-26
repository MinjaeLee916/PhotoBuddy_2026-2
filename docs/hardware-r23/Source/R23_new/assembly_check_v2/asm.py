"""PhotoBuddy R22 + 12/12 additions: assembly in robot coordinates, interference + bolt checks."""
import numpy as np, trimesh, json, sys, pickle, os
from pathlib import Path
from geom import *
from parts_new import *

# ---------------------------------------------------------------- R22 deck holes (copied from parts_lower.py)
def deck_holes():
    H = []
    for s in (1, -1):
        for xc in (XI, XO):
            for yy in (-24, 24): H.append((M4, s * xc, yy, 'LD06 block'))
        for xx in (64.0, 78.0):
            for yy in (-27, 27): H.append((M4, s * xx, yy, 'LD05 motor mount'))
        for yy in (52.0, 98.0): H.append((M4, s * 88.0, yy, 'LD15 battery tray'))
        for dx in (-20, 20): H.append((M4, s * (118.0 + dx), 205.0, 'BTS plate'))
    for dx in (-21, 21):
        for dy in (-21, 21): H.append((M4, dx, 215 + dy, 'rear caster'))
    H.append((24.0, 0.0, 215, 'rear caster pivot'))
    for xx in (-50, 50):
        for yy in (145.0, 170.0, 195.0): H.append((5.5, xx, yy, 'column if M5'))
    for xx in (-30, 30): H.append((20.0, xx, 145.0, 'cable'))
    for yy in (-28.0, 22.0, 75.0, 150.0, 175.0): H.append((M4, 0.0, yy, 'deck lap'))
    for xx in (-140.0, -100.0, -40.0, 40.0, 100.0, 140.0): H.append((M4, xx, 119.0, 'deck lap'))
    H.append((M4, 0.0, 119.0, 'deck lap'))
    return H

def deck():
    m = box(-156, -45, ZD0, 156, 255, ZD1)
    for d, x, y, _ in deck_holes(): m = m - zcyl(d / 2, x, y, 0, 100, 24)
    return m

def ld05(side=1):
    x0, x1 = 82.0, 88.0; zc = ZA - 7.0
    m = box(x0, -34, zc - 21, x1, 34, ZD0)
    for s in (1, -1):
        ylo, yhi = (20.5, 34) if s > 0 else (-34, -20.5)
        m = m + box(58, ylo, ZD0 - 6, x1, yhi, ZD0)
        for gx0, gx1 in ((68.8, 73.2), (82.8, x1)):
            m = m + box(gx0, ylo if s > 0 else yhi - 5, zc - 10, gx1, (ylo + 5) if s > 0 else yhi, ZD0)
    m = m - xcyl(6.3, x0 - 1, x1 + 1)
    for xx in (64.0, 78.0):
        for yy in (-27, 27): m = m - zcyl(2.2, xx, yy, 0, 100, 24)
    return m if side > 0 else mirror_x(m)

def ld06_in():
    b0, b1 = BLOCK_IN
    m = box(b0, -16, ZA, b1, 16, ZD0) + xcyl(16, b0, b1) + box(b0, -31, ZD0 - 6, b1, 31, ZD0) + box(b0 + 3, -19, ZD0 - 16, b1 - 3, 19, ZD0)
    m = m - xcyl(18.15 / 2, b0 - 1, b1 + 1) - xcyl(12.2, b0 - 1, 118.6)
    for yy in (-24, 24): m = m - zcyl(2.2, XI, yy, 0, 100, 24)
    return m ^ box(b0, -40, 0, b1, 40, ZD0)
def ld09_in():
    m = xcyl(12.0, 117.1, 118.6) + xcyl(9.0, 118.59, BLOCK_IN[1])
    return m - xcyl(6.2, 100, 140)
def outer(m):      # R22: outer block/sleeve = same part turned 180 deg about z
    return m.rotate([0, 0, 180]).translate([XI + XO, 0, 0])
def sided(m, side): return m if side > 0 else mirror_x(m)

def load_stl(path):
    t = trimesh.load(path)
    return Manifold(mesh=__import__('manifold3d').Mesh(vert_properties=np.array(t.vertices, np.float32), tri_verts=np.array(t.faces, np.uint32)))
R23_ROOT = Path(__file__).resolve().parents[3]
HUB = Path(os.environ.get('PB_R23_HUB_DIR', str(R23_ROOT / 'Lower_Drive' / 'STL_New')))
EXT = Path(os.environ.get('PB_R23_EXT_DIR', str(R23_ROOT / 'Source' / 'out' / 'front_ext')))
OUT = Path(os.environ.get('PB_R23_CHECK_OUT', str(R23_ROOT / 'Source' / 'out' / 'check')))
def ld20(name, x0, side):
    m = load_stl(str(HUB / name)).rotate([0, 90, 0]).translate([x0, 0, ZA])   # STL z = robot x - x0
    return sided(m, side)
def wheel(side):
    return sided(xcyl(42.5, 171, 209), side)
def motor(side):
    return sided(xcyl(18.5, 25, 82, z=ZA - 7.0), side)

def tray():
    y0, y1 = 75 - 32.5 - 0.8, 75 + 32.5 + 0.8
    m = box(-80.3, y0 - 4, ZD1, 80.3, y1 + 4, ZD1 + 30) - box(-76.3, y0, ZD1 + 3, 76.3, y1, ZD1 + 40)
    for s in (1, -1):
        m = m + box(min(s * 78, s * 95), 44, ZD1, max(s * 78, s * 95), 106, ZD1 + 6)
        for yy in (52.0, 98.0): m = m - zcyl(2.2, s * 88, yy, 0, 100, 24)
    return m
def battery():
    return box(-75.5, 75 - 32.5, ZD1 + 3, 75.5, 75 + 32.5, ZD1 + 3 + 94)

def caster(cy, top=ZD0):
    """R22 bushing caster, simplified (base, fork crown+arms, wheel). top = base top face."""
    dz = top - ZD0
    base = box(-28, cy - 28, ZD0 - 5, 28, cy + 28, ZD0) + zcyl(17, 0, cy, ZD0 - 11, ZD0)
    base = base - zcyl(6.2, 0, cy, 0, 100)
    for dx in (-21, 21):
        for dy in (-21, 21): base = base - zcyl(2.2, dx, cy + dy, 0, 100, 24)
    zw = 16.0; gap = 9.5; zc0 = zw + 18; zboss = ZD0 - 11.2; tr = 18
    fork = box(-gap - 5, cy - 14, zc0, gap + 5, cy + tr + 10, zboss)
    for s in (1, -1):
        x0, x1 = (gap, gap + 5) if s > 0 else (-gap - 5, -gap)
        fork = fork + box(x0, cy + tr - 10, zw, x1, cy + tr + 10, zc0 + 0.5) + Manifold.cylinder(5, 10, 10, 32).rotate([0, 90, 0]).translate([x0, cy + tr, zw])
    wh = Manifold.cylinder(2 * (gap - 0.2), 16, 16, 40).rotate([0, 90, 0]).translate([-(gap - 0.2), cy + tr, zw])
    return [m.translate([0, 0, dz]) for m in (base, fork, wh)]

# ---------------------------------------------------------------- body (단프라, purchased) - for clash only
def body():
    out = {}
    for s in (1, -1):
        out[f'side wall {"R" if s > 0 else "L"}'] = sided(box(157, -225, 30, 160, 255, 700), s)
        out[f'1F front column {"R" if s > 0 else "L"}'] = sided(box(117, -222, ZP1, 157, -182, 330), s)
        out[f'1F rear column {"R" if s > 0 else "L"}'] = sided(box(117, 212, ZD1, 157, 252, 330), s)
    out['front wall (lower)'] = box(-160, -225, 30, 160, -222, 450)
    Mp = frame(np.array([0.0, -225.0, 450.0]), np.array([1.0, 0, 0]), N_BACK, V_UP)
    out['front wall (slanted)'] = tf(box(-160, 0, 0, 160, 3, 480 / np.cos(ANG)), Mp) - box(-154, -260, 598, -65, -150, 653)   # printer opening
    out['back wall'] = box(-160, 252, 30, 160, 255, 700)
    fl = box(-157, -222, 330, 157, 252, 334)
    for s in (1, -1):
        yr = B[1] + (332 - B[2]) / U[2] * U[1]
        fl = fl - box(s * ROD_X - 6, yr - 20, 320, s * ROD_X + 6, yr + 20, 340)
    out['2F floor'] = fl
    return out

def stand_plate():
    Mp = plate_frame()
    m = box(-155, 0, 0, 155, PLATE_T, 245)
    m = m - box(-153, -1, 10.0, -66, PLATE_T + 1, 70)           # printer opening (left, low)
    for dx in (-37.5, 37.5):
        for ds in (-37.5, 37.5):
            m = m - Manifold.cylinder(20, 2.25, 2.25, 24).rotate([-90, 0, 0]).translate([43.5 + dx, -5, 147 + ds])
    for s in (1, -1):
        for x in SADDLE_BOLTS_X:
            m = m - Manifold.cylinder(20, 2.25, 2.25, 24).rotate([-90, 0, 0]).translate([s * x, -5, SADDLE_BOLT_S])
    return tf(m, Mp)
def monitor():
    s0 = (605 - PLATE_Z0) / np.cos(ANG)
    return tf(box(-61.5, -10, s0, 148.5, 0, s0 + 311), plate_frame())
def printer():
    return box(-151.5, -195, 606, -68.5, -112, 650)
def old_printer_shelf():
    return box(-152, -197, 600.5, -67, -110, 605.5)

# ---------------------------------------------------------------- assemble
def build():
    P = {}  # name -> (manifold, colour, group)
    C_old = (0.62, 0.66, 0.72); C_new = (0.95, 0.55, 0.15); C_buy = (0.25, 0.25, 0.28); C_body = (0.55, 0.72, 0.95)
    P['LD01-04 deck'] = (deck(), C_old, 'R22 printed')
    for s, n in ((1, 'R'), (-1, 'L')):
        P[f'LD05 motor mount {n}'] = (ld05(s), C_old, 'R22 printed')
        P[f'LD06 block inner {n}'] = (sided(ld06_in(), s), C_old, 'R22 printed')
        P[f'LD06 block outer {n}'] = (sided(outer(ld06_in()), s), C_old, 'R22 printed')
        P[f'LD09 sleeve inner {n}'] = (sided(ld09_in(), s), C_old, 'R22 printed')
        P[f'LD09 sleeve outer {n}'] = (sided(outer(ld09_in()), s), C_old, 'R22 printed')
        P[f'LD20A shaft {n}'] = (ld20('LD20A_Drive_Shaft_D6.stl', 88.8, s), C_new, 'new 12/12')
        P[f'LD20B hub {n}'] = (ld20('LD20B_Wheel_Hub_Hex12.stl', 152.0, s), C_new, 'new 12/12')
        P[f'wheel {n}'] = (wheel(s), C_buy, 'bought')
        P[f'motor {n}'] = (motor(s), C_buy, 'bought')
        P[f'LD17b BTS stand {n}'] = (ld17b_robot(s), C_new, 'new 12/12')
        P[f'BTS7960 board {n}'] = (bts_board_robot(s), (0.2, 0.45, 0.3), 'bought')
        P[f'PB19-F rod foot {n}'] = (rod_foot(s), C_new, 'new 12/12')
        P[f'PB19-T rod saddle {n}'] = (rod_saddle(s), C_new, 'new 12/12')
        P[f'steel rod {n}'] = (rod(s), (0.45, 0.45, 0.5), 'bought')
    P['LD15 battery tray'] = (tray(), C_old, 'R22 printed')
    P['battery ES7-12'] = (battery(), C_buy, 'bought')
    for nm, cy in (('rear', 215.0), ('front', -180.0)):
        b, f, w = caster(cy)
        P[f'LD11 caster base {nm}'] = (b, C_old if nm == 'rear' else C_new, 'R22 printed' if nm == 'rear' else 'reprint R22 file')
        P[f'LD12 caster fork {nm}'] = (f, C_old if nm == 'rear' else C_new, 'R22 printed' if nm == 'rear' else 'reprint R22 file')
        P[f'LD13 caster wheel {nm}'] = (w, C_old if nm == 'rear' else C_new, 'R22 printed' if nm == 'rear' else 'reprint R22 file')
    P['LD21R front ext'] = (load_stl(str(EXT / 'LD21R_Front_Extension_R_robot_coords.stl')), (0.98, 0.75, 0.35), 'new 12/12')
    P['LD21L front ext'] = (load_stl(str(EXT / 'LD21L_Front_Extension_L_robot_coords.stl')), (0.98, 0.75, 0.35), 'new 12/12')
    P['PB20-M monitor cradle'] = (monitor_cradle(), C_new, 'new 12/12')
    P['PB18-W washer strip (joint)'] = (washer_strip(), C_new, 'new 12/12')
    P['monitor'] = (monitor(), (0.1, 0.1, 0.12), 'bought')
    P['printer S1'] = (printer(), (0.9, 0.9, 0.88), 'bought')
    P['PB20-P printer shelf'] = (printer_shelf(), C_new, 'new 12/12')
    for k, m in body().items(): P[k] = (m, C_body, 'danpla')
    return P

if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    P = build()
    names = list(P)
    bb = {n: P[n][0].bounding_box() for n in names}
    def ov(a, b):
        A, Bb = bb[a], bb[b]
        return all(A[i] < Bb[i + 3] and Bb[i] < A[i + 3] for i in range(3))
    clashes = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if not ov(a, b): continue
            v = (P[a][0] ^ P[b][0]).volume()
            if v > 0.5 and not ('wall' in a and 'wall' in b) and not (a.startswith('LD20B') and b.startswith('wheel')) and not (a.startswith('LD21') and b.startswith('LD21')):
                ib = (P[a][0] ^ P[b][0]).bounding_box()
                clashes.append((a, b, round(v, 1), [round(x, 1) for x in ib]))
    for c in clashes: print('CLASH', c)
    pickle.dump({n: (to_trimesh(P[n][0]), P[n][1], P[n][2]) for n in names}, open(OUT / 'asm_meshes.pkl', 'wb'))
    json.dump(clashes, open(OUT / 'clashes.json', 'w'), indent=1)
