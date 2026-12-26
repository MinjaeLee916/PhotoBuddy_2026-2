"""PhotoBuddy R22 camera lift module — parametric parts (unchanged from R21.4 except the UM13 hole fix).

Module frame: rods at (x=+-45, y=0), z=0 = base-block bottom, y+ = rear.
Moving parts are modelled in CARRIAGE frame: same x,y, z=0 at lift-servo shaft.
Carriage height z_s(q) = ZS0 + q, q = 0..200 mm.
Lift: MG996R on the carriage turns a sector gear (m2, pitch r=80 -> 80 mm/rad)
on a FIXED rack (same kinematics as firmware: 143.24 deg = 200 mm).
"""
import numpy as np
from sdf import *

U = dict(
    rod_d=10.0, rod_pitch=90.0, rod_len=500.0, rod_bore=10.30, rod_clamp=10.15,
    bush_od=16.0, bush_len=16.0,
    m=2.0, z_full=80, pa=20.0, backlash=0.18, gear_w=10.0,
    gear_x0=8.0,                                  # gear plane x 8..18
    yg=55.0,                                      # lift servo shaft / gear centre y
    ZS0=125.0, stroke=200.0,
    m3=3.4, m4=4.4, m5=5.5, m3_nut=6.4, m4_nut=7.9,
    # MG996R (MEASURE with QC-U2)
    sv_L=40.7, sv_W=19.7, sv_H=36.9, sv_shaft_x=10.2, sv_tab_z=(26.5, 29.0), sv_tab_L=55.1,
    sv_tab_holes=(-14.6, 34.9), sv_tab_hole_y=5.0, sv_horn_top=43.9, sv_horn_d=21.0,
    adapter_t=6.0, adapter_d=34.0, adapter_pcd=26.0,
    # backbone / counterweight
    bb_x=(-52.0, 22.0), bb_front=145.0, bb_wall=4.0, bb_depth=76.0, front_x=(-72.0, 34.0),
    lock_x=-62.0, lock_pitch=25.0,
    cord_x=-15.0, cord_y_front=125.0, cw_od=62.0, cw_h=110.0,
    base_t=30.0, top_t=30.0,
)
U['ZS1'] = U['ZS0'] + U['stroke']
U['r_pitch'] = U['m'] * U['z_full'] / 2           # 80
U['rack_pitch_y'] = U['yg'] + U['r_pitch']        # 135
U['top_z0'] = U['ZS1'] + 82 + 13                  # 420
U['cw_y'] = U['bb_front'] + 6 + (U['bb_depth'] - 6 - 4) / 2   # canister centre y
U['pulley_pd'] = U['cw_y'] - U['cord_y_front']
GX0, GX1 = U['gear_x0'], U['gear_x0'] + U['gear_w']


def zs(q):
    return U['ZS0'] + q


# ------------------------------------------------------------ gear & rack 2D
def involute_tooth_flank(rb, rf, ra, psi_p, n=14):
    def inv(a):
        return np.tan(a) - a
    a20 = np.radians(U['pa'])
    r = np.linspace(max(rb, rf), ra, n)
    ar = np.arccos(np.clip(rb / r, -1, 1))
    psi = psi_p + inv(a20) - inv(ar)
    return r, psi


def sector_gear_polygon(span_deg=80.0, r_in=70.0):
    m, z = U['m'], U['z_full']
    r = m * z / 2
    rb = r * np.cos(np.radians(U['pa']))
    ra, rf = r + m, r - 1.25 * m
    s = np.pi * m / 2 - U['backlash'] / 2
    psi_p = s / (2 * r)
    rr, psi = involute_tooth_flank(rb, rf, ra, psi_p)
    dphi = 2 * np.pi / z
    ks = [k for k in range(-z, z) if abs(np.degrees(k * dphi)) <= span_deg]
    pts = []
    a_start = ks[0] * dphi - dphi / 2
    pts.append((r_in * np.cos(a_start), r_in * np.sin(a_start)))
    for k in ks:
        c = k * dphi
        # root arc from previous gap centre to flank start
        for a in np.linspace(c - dphi / 2, c - psi[0], 4):
            pts.append((rf * np.cos(a), rf * np.sin(a)))
        for ri, pi in zip(rr, psi):        # leading flank (angle c - psi)
            pts.append((ri * np.cos(c - pi), ri * np.sin(c - pi)))
        for a in np.linspace(c - psi[-1], c + psi[-1], 4)[1:-1]:
            pts.append((ra * np.cos(a), ra * np.sin(a)))
        for ri, pi in zip(rr[::-1], psi[::-1]):
            pts.append((ri * np.cos(c + pi), ri * np.sin(c + pi)))
        for a in np.linspace(c + psi[0], c + dphi / 2, 4):
            pts.append((rf * np.cos(a), rf * np.sin(a)))
    a_end = ks[-1] * dphi + dphi / 2
    for a in np.linspace(a_end, a_start, 120):
        pts.append((r_in * np.cos(a), r_in * np.sin(a)))
    return np.array(pts)


def rack_polygon(z0, z1, y_pitch, y_back):
    """Rack in (z, y) plane; teeth point toward -y. Gap centred at z = ZS0+100 (mesh phase)."""
    m = U['m']
    p = np.pi * m
    s = p / 2 - U['backlash'] / 2
    ha, hf = m, 1.25 * m
    t = np.tan(np.radians(U['pa']))
    ztip = y_pitch - ha
    zroot = y_pitch + hf
    centre0 = zs(100) + p / 2
    k0 = int(np.floor((z0 - centre0) / p)) - 1
    k1 = int(np.ceil((z1 - centre0) / p)) + 1
    pts = [(z0, y_back)]
    pts.append((z0, zroot))
    for k in range(k0, k1 + 1):
        c = centre0 + k * p
        hw_p = s / 2
        hw_tip = hw_p - ha * t
        hw_root = hw_p + hf * t
        for zz, yy in ((c - hw_root, zroot), (c - hw_tip, ztip), (c + hw_tip, ztip), (c + hw_root, zroot)):
            if z0 < zz < z1:
                pts.append((zz, yy))
    pts.append((z1, zroot))
    pts.append((z1, y_back))
    return np.array(pts)


# --------------------------------------------------------------- MG996R proxy
def servo_prims(R, t, clear=0.0, horn=True):
    """MG996R envelope in servo-local frame (shaft = +z axis through origin,
    body bottom z=0, body long axis = local +x, shaft near local x=0)."""
    u = U
    c = clear
    L0, L1 = -u['sv_shaft_x'], u['sv_L'] - u['sv_shaft_x']
    pr = [Box((L0 - c, -u['sv_W'] / 2 - c, -c), (L1 + c, u['sv_W'] / 2 + c, u['sv_H'] + c), R=R, t=t),
          Box((L0 + (L1 - L0) / 2 - u['sv_tab_L'] / 2 - c, -u['sv_W'] / 2 - c, u['sv_tab_z'][0] - c),
              (L0 + (L1 - L0) / 2 + u['sv_tab_L'] / 2 + c, u['sv_W'] / 2 + c, u['sv_tab_z'][1] + c), R=R, t=t),
          Cyl(6.5 + c, u['sv_H'] - 0.01, u['sv_H'] + 3.0 + c, R=R, t=t),
          Cyl(3.0 + c, u['sv_H'], 42.9, R=R, t=t)]
    if horn:
        pr.append(Cyl(u['sv_horn_d'] / 2 + c, 40.4, u['sv_horn_top'], R=R, t=t))
    return pr


def tab_holes(R, t, d, length=30.0):
    """Through-holes for the 4 tab screws, along local z."""
    out = []
    for hx in U['sv_tab_holes']:
        for hy in (-U['sv_tab_hole_y'], U['sv_tab_hole_y']):
            out.append(Cyl(d / 2, U['sv_tab_z'][0] - length, U['sv_tab_z'][1] + length, R=R, t=R @ np.array([hx, hy, 0]) + t))
    return out


def body_cut(R, t, clear=0.4):
    L0, L1 = -U['sv_shaft_x'], U['sv_L'] - U['sv_shaft_x']
    return Box((L0 - clear, -U['sv_W'] / 2 - clear, -60), (L1 + clear, U['sv_W'] / 2 + clear, U['sv_tab_z'][0] - 0.01), R=R, t=t)


# servo placements (carriage frame) -----------------------------------------
# lift: shaft along -x (horn toward gear), long axis toward -y
R_LIFT = np.array([[0, 0, -1], [-1, 0, 0], [0, 1, 0]]).T @ np.eye(3)
R_LIFT = np.column_stack([[0, -1, 0], [0, 0, 1], [-1, 0, 0]])     # local x->-y, y->+z, z->-x
T_LIFT = np.array([GX1 + U['adapter_t'] + U['sv_horn_top'], U['yg'], 0.0])
# lock: vertical, long axis +x
R_LOCK = np.eye(3)
LOCK_SHAFT = np.array([U['lock_x'], 112.0])
T_LOCK = np.array([LOCK_SHAFT[0], LOCK_SHAFT[1], 12.0 - U['sv_horn_top']])
# head (carriage frame): pan vertical at (0,-80), horn top z=70; tilt shaft -x at (y -80, z 110)
PAN_XY = np.array([0.0, -80.0])
R_PAN = np.eye(3)
T_PAN = np.array([PAN_XY[0], PAN_XY[1], 70.0 - U['sv_horn_top']])
TILT_Z = 110.0
R_TILT = np.column_stack([[0, 0, 1], [0, 1, 0], [-1, 0, 0]])     # local x->+z, y->+y, z->-x
T_TILT = np.array([18.0 + U['sv_horn_top'], PAN_XY[1], TILT_Z])


def adapter_disc(name, center, axis_R, finger=False, h=0.12):
    """Horn adapter: horn-side recess (MEASURE horn), 4x M3 cbore on PCD26, centre access hole."""
    u = U
    t = u['adapter_t']
    lo = center - 20
    part = Part(name, lo, center + 20, h)
    part.add(Cyl(u['adapter_d'] / 2, 0, t, R=axis_R, t=center))
    part.sub(Cyl(u['sv_horn_d'] / 2 + 0.3, -1, 2.2, R=axis_R, t=center))
    part.sub(Cyl(3.6, -1, t + 1, R=axis_R, t=center))
    for k in range(4):
        a = np.radians(45 + 90 * k)
        off = axis_R @ np.array([u['adapter_pcd'] / 2 * np.cos(a), u['adapter_pcd'] / 2 * np.sin(a), 0])
        part.sub(Cyl(u['m3'] / 2, -1, t + 1, R=axis_R, t=center + off))
        part.sub(Cyl(3.1, -1, 3.2, R=axis_R, t=center + off))          # head counterbore on horn side
    if finger:
        off = axis_R @ np.array([5.5, 0, 0])
        part.add(Cyl(2.5, t - 0.01, t + 8.0, R=axis_R, t=center + off))
    return part


# ================================================================ FIXED PARTS
def rod_clamp_cuts(x, y, z0, z1, slot_dir):
    """Split-clamp: slit toward slot_dir (+-1 in x) and an M3 cross bolt."""
    out = [cyl(U['rod_clamp'] / 2, (x, y, z0 - 1), (x, y, z1 + 1)),
           Box((min(x, x + slot_dir * 20), y - 0.75, z0 - 1), (max(x, x + slot_dir * 20), y + 0.75, z1 + 1))]
    zc = (z0 + z1) / 2
    xb = x + slot_dir * 9.5
    out.append(cyl(U['m3'] / 2, (xb, y - 20, zc), (xb, y + 20, zc)))
    out.append(Hex(U['m3_nut'], 0, 30, R=AXIS_R['y'], t=(xb, y + 6.0, zc)))
    out.append(cyl(3.2, (xb, y - 30, zc), (xb, y - 6.0, zc)))
    return out


def backbone_outline():
    x0, x1 = U['bb_x']
    f0 = U['bb_front']
    return x0, x1, f0, f0 + U['bb_depth']


def block(name, z0, z1, top):
    """Base (top=False) or top block (top=True)."""
    u = U
    bx0, bx1, by0, by1 = backbone_outline()
    X0, X1 = u['front_x'][0] - 2, 62.0
    Y0, Y1 = -16.0, by1 + 2
    part = Part(name, (X0, Y0, z0), (X1, Y1, z1), 0.4)
    part.add(RBox2((X0, Y0, z0), (X1, Y1, z1), r=6))
    # lightening windows between rods and backbone
    part.sub(RBox2((-30, 18, z0 - 1), (40, 128, z1 + 1), r=8))
    # 2026-12-08 fix: the x- rod clamp's M3 nut pocket (x -39.2..-31.8, y 6..36) did not reach the
    # window (x >= -30), so its nut could not be inserted. Open a notch so it drops in from the
    # window like the x+ side.
    part.sub(Box((-40.0, 18.0, z0 - 1), (-29.0, 44.0, z1 + 1)))
    # rods
    for s in (1, -1):
        if top:
            part.sub(*rod_clamp_cuts(s * 45, 0, z0, z1, -s))
        else:
            part.sub(*rod_clamp_cuts(s * 45, 0, z0 + 5, z1, -s))
    # backbone socket 8 deep (+0.3)
    fx0, fx1 = u['front_x']
    zs0, zs1 = (z0 - 1, z0 + 8) if top else (z1 - 8, z1 + 1)
    part.sub(Box((bx0 - 0.3, by0 - 0.3, zs0), (bx1 + 0.3, by1 + 0.3, zs1)))
    part.sub(Box((fx0 - 0.3, by0 - 0.3, zs0), (fx1 + 0.3, by0 + 10.3, zs1)))
    # cross screws into the backbone (M4 tapping) at socket mid-depth.
    # R22 fix: the holes now open to the block's outer faces; head counterbore leaves 6 mm of block.
    zc = z0 + 4 if top else z1 - 4
    for yy in (by0 + 30, by1 - 12):
        part.sub(cyl(u['m4'] / 2, (X0 - 1, yy, zc), (bx0 + 1, yy, zc)))
        part.sub(cyl(4.25, (X0 - 1, yy, zc), (bx0 - 0.3 - 6.0, yy, zc)))
        part.sub(cyl(u['m4'] / 2, (bx1 - 1, yy, zc), (X1 + 1, yy, zc)))
        part.sub(cyl(4.25, (bx1 + 0.3 + 6.0, yy, zc), (X1 + 1, yy, zc)))
    if top:
        # cord holes
        part.sub(Cyl(3.0, z0 - 1, z1 + 1, t=(u['cord_x'], u['cord_y_front'], 0)))
        part.sub(Cyl(3.0, z0 - 1, z1 + 1, t=(u['cord_x'], u['cw_y'], 0)))
        # pulley bracket: 4x blind pilot holes for M4 self-tapping screws (16 deep, never reach the channel)
        for yy in (PB_Y0 + 8, PB_Y1 - 8):
            for dx in (-22, 22):
                part.sub(Cyl(1.7, z1 - 16, z1 + 1, t=(u['cord_x'] + dx, yy, 0)))
    else:
        # column interface: 4x M5 + nut pockets from top
        for xx in (-64.0, 54.0):
            for yy in (60.0, 120.0):
                part.sub(Cyl(u['m5'] / 2, z0 - 1, z1 + 1, t=(xx, yy, 0)))
                part.sub(Hex(8.2, z1 - 5, z1 + 1, t=(xx, yy, 0)))
    return part


PB_Y0, PB_Y1 = 132.0, 177.0          # pulley bracket footprint (y)
PULLEY_C = np.array([U['cord_x'], (U['cord_y_front'] + U['cw_y']) / 2, U['top_z0'] + U['top_t'] + 37.0])


def pulley_bracket():
    u = U
    z1 = u['top_z0'] + u['top_t']
    pc = PULLEY_C
    part = Part('UM16_Pulley_Bracket', (pc[0] - 30, PB_Y0, z1), (pc[0] + 30, PB_Y1, pc[2] + 16), 0.2)
    part.add(RBox2((pc[0] - 30, PB_Y0, z1), (pc[0] + 30, PB_Y1, z1 + 6), r=4))
    part.sub(Box((pc[0] - 6.5, PB_Y0 + 6, z1 - 1), (pc[0] + 6.5, PB_Y1 - 6, z1 + 7)))   # cord passes
    for s in (1, -1):
        x0c, x1c = pc[0] + s * 6.5, pc[0] + s * 12.5
        part.add(Box((min(x0c, x1c), pc[1] - 16, z1), (max(x0c, x1c), pc[1] + 16, pc[2])))
        part.add(cyl(16, (min(x0c, x1c), pc[1], pc[2]), (max(x0c, x1c), pc[1], pc[2])))
    part.sub(cyl(u['m5'] / 2, (pc[0] - 20, pc[1], pc[2]), (pc[0] + 20, pc[1], pc[2])))
    for yy in (PB_Y0 + 8, PB_Y1 - 8):
        for dx in (-22, 22):
            part.sub(Cyl(u['m4'] / 2, z1 - 1, z1 + 8, t=(pc[0] + dx, yy, 0)))
    return part


def base_block():
    return block('UM01_Lift_Base_Block', 0.0, U['base_t'], top=False)


def top_block():
    z0 = U['top_z0']
    return block('UM02_Lift_Top_Block', z0, z0 + U['top_t'], top=True)


def backbone_segment(lower=True):
    u = U
    bx0, bx1, by0, by1 = backbone_outline()
    fx0, fx1 = u['front_x']
    zA, zB = u['base_t'] - 8, u['top_z0'] + 8
    zm = BB_SPLIT_Z
    z0, z1 = (zA, zm) if lower else (zm, zB)
    name = 'UM03_Backbone_Lower' if lower else 'UM04_Backbone_Upper'
    part = Part(name, (fx0 - 10, by0, z0), (fx1, by1 + 10, z1), 0.35)
    w = u['bb_wall']
    part.add(Box((bx0, by0, z0), (bx1, by1, z1)))
    part.add(Box((fx0, by0, z0), (fx1, by0 + 10, z1)))                 # front plate + lock flange
    part.sub(Box((bx0 + w, by0 + 6, z0 - 1), (bx1 - w, by1 - w, z1 + 1)))   # channel
    part.sub(Box((-30, by1 - w - 1, z0 + 25), (0, by1 + 1, z1 - 25)))      # rear window
    # joint flanges (external, sides + back) at the split
    zj = zm
    fl0, fl1 = (zj - 14, zj) if lower else (zj, zj + 14)
    part.add(Box((bx0 - 9, by0 + 14, fl0), (bx0, by1 - 4, fl1)))
    part.add(Box((bx1, by0 + 14, fl0), (bx1 + 9, by1 - 4, fl1)))
    part.add(Box((bx0 + 6, by1, fl0), (bx1 - 6, by1 + 9, fl1)))
    for yy in (by0 + 26, by1 - 14):
        part.sub(cyl(u['m4'] / 2, (bx0 - 5, yy, zj - 20), (bx0 - 5, yy, zj + 20)))
        part.sub(cyl(u['m4'] / 2, (bx1 + 5, yy, zj - 20), (bx1 + 5, yy, zj + 20)))
    for xx in (bx0 + 16, bx1 - 16):
        part.sub(cyl(u['m4'] / 2, (xx, by1 + 4.5, zj - 20), (xx, by1 + 4.5, zj + 20)))
    # socket cross screws (R22): M4 tapping through the wall into a 10 mm boss inside the channel.
    # Bosses sit in the socket zone only (z 22..30 / 420..428); the canister travels z 86..396.
    if lower:
        zc = zA + 4
    else:
        zc = zB - 4
    for yy in (by0 + 30, by1 - 12):
        part.add(Box((bx0 + w - 0.01, yy - 5, zc - 4), (bx0 + w + 10, yy + 5, zc + 4)))
        part.add(Box((bx1 - w - 10, yy - 5, zc - 4), (bx1 - w + 0.01, yy + 5, zc + 4)))
        part.sub(cyl(1.7, (bx0 - 1, yy, zc), (bx0 + w + 10 - 1.5, yy, zc)))
        part.sub(cyl(1.7, (bx1 - w - 10 + 1.5, yy, zc), (bx1 + 1, yy, zc)))
    # lock holes through the flange (x = lock_x), z = pin height at q = 0,25,..,200
    for k in range(9):
        zz = zs(25 * k) + LOCK_PIN_Z
        if z0 + 6 < zz < z1 - 6:
            part.sub(cyl(3.3, (u['lock_x'], by0 - 1, zz), (u['lock_x'], by0 + 11, zz)))
            part.sub(cyl(4.0, (u['lock_x'], by0 - 0.01, zz), (u['lock_x'], by0 + 0.8, zz), r1=3.3))
    # rack screw pilots (blind 6 deep) at x=-2 and 28
    for xx, zlist in ((28.0, RACK_SCREW_Z), (-2.0, RACK_SCREW_L)):
        for zz in zlist:
            if z0 + 4 < zz < z1 - 4:
                part.sub(cyl(1.25, (xx, by0 - 1, zz), (xx, by0 + 5.5, zz)))
    part.inter(Box((fx0 - 10, by0, z0), (fx1, by1 + 10, z1)))
    return part


LOCK_PIN_Z = 25.0              # pin height in carriage frame
BB_SPLIT_Z = 237.5             # backbone split (between lock holes)
RACK_Z = (U['ZS0'] - 22.0, U['ZS1'] + 22.0)     # rack length 244 (103..347)
# End stops (replace limit switches): lugs on the rack ends, hit by a tab on the carriage.
STOP_Q = (-3.0, 203.0)                          # carriage stops 3 mm beyond the 0..200 travel
TAB_Z = (-9.0, 9.0)                             # stop tab height in carriage frame
TAB_X = (-6.5, 1.0)
LUG_X = (-6.0, 2.0)
LUG_Y = (127.0, U['rack_pitch_y'] + 1.25 * U['m'] + 0.1)
LUG_BOT = (RACK_Z[0], zs(STOP_Q[0]) + TAB_Z[0])  # 103..113
LUG_TOP = (zs(STOP_Q[1]) + TAB_Z[1], RACK_Z[1])  # 337..347
RACK_SCREW_Z = [117.0 + k * (333.0 - 117.0) / 5 for k in range(6)]     # right row (x=28)
RACK_SCREW_L = [(LUG_BOT[0] + LUG_BOT[1]) / 2, (LUG_TOP[0] + LUG_TOP[1]) / 2]  # left screws through the lugs (x=-2)


def rack():
    u = U
    y_back = u['bb_front']
    z0, z1 = RACK_Z
    poly = rack_polygon(z0, z1, u['rack_pitch_y'], y_back)
    F = Field2D(poly, res=0.03)
    part = Part('UM05_Rack_m2_244_EndStops', (-6, LUG_Y[0], z0), (32, y_back, z1), 0.15)
    Rr = np.column_stack([[0, 0, 1], [0, 1, 0], [-1, 0, 0]])   # local x->z, y->y, z->-x
    part.add(Extrude(F, -22.0, -4.0, R=Rr, t=(0, 0, 0)))       # teeth x 4..22
    yr = u['rack_pitch_y'] + 1.25 * u['m']
    part.add(Box((-6, yr - 0.01, z0), (32, y_back, z1)))
    for lz in (LUG_BOT, LUG_TOP):                                  # end-stop lugs
        part.add(Box((LUG_X[0], LUG_Y[0], lz[0]), (LUG_X[1], LUG_Y[1], lz[1])))
    for zz in RACK_SCREW_Z:
        part.sub(cyl(u['m3'] / 2, (28.0, yr - 5, zz), (28.0, y_back + 1, zz)))
        part.sub(cyl(3.0, (28.0, yr - 5, zz), (28.0, yr + 2.5, zz)))
    for zz in RACK_SCREW_L:
        part.sub(cyl(u['m3'] / 2, (-2.0, LUG_Y[0] - 1, zz), (-2.0, y_back + 1, zz)))
        part.sub(cyl(3.0, (-2.0, LUG_Y[0] - 1, zz), (-2.0, LUG_Y[0] + 3.0, zz)))
    return part


def rod_collar():
    part = Part('UM19_Rod_Stop_Collar', (-13, -13, 0), (13, 21, 14), 0.15)
    part.add(Cyl(13, 0, 14))
    part.add(Box((-6, 0, 0), (6, 21, 14)))
    part.sub(Cyl(U['rod_clamp'] / 2, -1, 15))
    part.sub(Box((-0.75, 0, -1), (0.75, 22, 15)))
    part.sub(cyl(U['m3'] / 2, (-10, 15, 7), (10, 15, 7)))
    part.sub(Hex(U['m3_nut'], 0, 10, R=AXIS_R['x'], t=(3.0, 15, 7)))
    part.sub(cyl(3.2, (-12, 15, 7), (-3.0, 15, 7)))
    return part


FFC_W, FFC_GAP = 17.6, 2.2      # Cam3 15-pin FFC (16 mm) channel width / height


def _ffc_bridges(part, xc, y_list, z0):
    """Two bridges over a 17.6 x 2.2 channel running along y (bridging span 17.6, no support)."""
    a, b = xc - FFC_W / 2, xc + FFC_W / 2
    for y0, y1 in y_list:
        part.add(Box((a - 3.0, y0, z0), (a, y1, z0 + FFC_GAP + 2.0)))
        part.add(Box((b, y0, z0), (b + 3.0, y1, z0 + FFC_GAP + 2.0)))
        part.add(Box((a - 3.0, y0, z0 + FFC_GAP), (b + 3.0, y1, z0 + FFC_GAP + 2.0)))


def ffc_clip_fixed():
    """R22 restore of R21 PB16 fixed clip. Fixed end of the moving harness at the top block:
    cable-tied to a guide-rod stub above the top block (rods stand 55 mm proud). Rod channel and
    FFC bridges are both on the top face -> prints flat without support."""
    part = Part('UM20_FFC_Clip_Fixed', (-25, -11, 0), (24, 11, 8), 0.15)
    part.add(Box((-24, -10, 0), (23, 10, 3)))
    for x0 in (-19.2, -6.8):                                   # rails either side of the Ø10 rod (x = -12)
        part.add(Box((x0, -10, 3), (x0 + 2.0, 10, 6)))
    _ffc_bridges(part, 10.5, [(-10, -4), (4, 10)], 3.0)
    for xc in (-21.4, -3.4):                                   # cable-tie slots beside the rails
        part.sub(Box((xc - 1.0, -2.7, -1), (xc + 1.0, 2.7, 4)))
    return part


def ffc_clip_moving():
    """R22 restore of R21 PB16 moving clip: two cable-tie slots (ties up to 4.8 wide) to strap it to
    the carriage side link; the FFC passes under two bridges (strain relief for the moving end)."""
    part = Part('UM21_FFC_Clip_Moving', (-25, -11, 0), (25, 11, 8), 0.15)
    part.add(Box((-24, -10, 0), (24, 10, 3)))
    _ffc_bridges(part, 0.0, [(-10, -4), (4, 10)], 3.0)
    for s in (1, -1):
        part.sub(Box((s * 19.5 - 1.0, -2.7, -1), (s * 19.5 + 1.0, 2.7, 4)))
    return part


def pulley():
    u = U
    r = u['pulley_pd'] / 2
    part = Part('UM15_Pulley', (-6, -r - 6, -r - 6), (6, r + 6, r + 6), 0.15)
    part.add(cyl(r + 4.5, (-5.5, 0, 0), (5.5, 0, 0)))
    # V groove for 2-3 mm cord
    prof = np.array([[r - 1.5, -1.6], [r + 4.6, -4.0], [r + 4.6, 4.0], [r - 1.5, 1.6]])
    G = Field2D(prof, res=0.03)
    part.sub(Revolve(G, R=AXIS_R['x'], t=(0, 0, 0)))
    part.sub(cyl(u['m5'] / 2 + 0.1, (-7, 0, 0), (7, 0, 0)))
    for k in range(5):
        a = 2 * np.pi * k / 5
        rr = r * 0.55
        part.sub(cyl(r * 0.22, (-7, rr * np.cos(a), rr * np.sin(a)), (7, rr * np.cos(a), rr * np.sin(a))))
    return part


def canister():
    u = U
    R = u['cw_od'] / 2
    H = u['cw_h']
    body = Part('UM17_CW_Canister_Body', (-R, -R, 0), (R, R, H), 0.25)
    body.add(Cyl(R, 0, H))
    body.sub(Cyl(R - 3, 3, H + 1))
    body.sub(cyl(1.7, (-R - 1, 0, H - 6), (R + 1, 0, H - 6)))
    lid = Part('UM18_CW_Canister_Lid', (-R, -R, -10), (R, R, 22), 0.2)
    lid.add(Cyl(R, 0, 3))
    lid.add(Cyl(R - 3.25, -9, 0.01))
    lid.add(Box((-4, -9, 3), (4, 9, 18)))
    lid.sub(cyl(2.0, (-5, 0, 12), (5, 0, 12)))
    lid.sub(cyl(1.7, (-R - 1, 0, -6), (R + 1, 0, -6)))      # lid sits at z=H -> pin at H-6, same as body (R22 review P0-03)
    return [body, lid]


# ============================================================== MOVING PARTS
def bushing():
    u = U
    part = Part('UM07_Rod_Bushing', (-8, -8, 0), (8, 8, u['bush_len']), 0.1)
    part.add(Cyl(u['bush_od'] / 2, 0, u['bush_len']))
    part.sub(Cyl(u['rod_bore'] / 2, -1, u['bush_len'] + 1))
    part.sub(Cyl(u['rod_bore'] / 2 + 0.5, -0.01, 0.6, r1=u['rod_bore'] / 2))
    part.sub(Cyl(u['rod_bore'] / 2, u['bush_len'] - 0.6, u['bush_len'] + 0.01, r1=u['rod_bore'] / 2 + 0.5))
    part.sub(Box((-0.6, 0, -1), (0.6, 9, u['bush_len'] + 1)))          # relief slit
    return part


def carriage():
    u = U
    part = Part('UM06_Carriage', (-84, -46, -33), (66, 143, 36), 0.25)
    H = 32.0
    # rod housings
    for s in (1, -1):
        part.add(Cyl(13, -H, H, t=(s * 45, 0, 0)))
    # front beam + side links
    part.add(Box((-52, -44, -H), (52, -30, H)))
    for s in (1, -1):
        part.add(Box((min(s * 58, s * 32), -34, -H), (max(s * 58, s * 32), -6, H)))
    # right: lift servo plate (x 39..45 on the body-bottom side of tabs)
    tab_side = GX1 + U['adapter_t'] + U['sv_horn_top'] - U['sv_tab_z'][0]   # x of tab underside
    part.add(Box((tab_side, 9, -18), (tab_side + 6, 77, 18)))
    part.add(Box((tab_side, 5, -18), (58, 15.5, 18)))                 # tie into housing (R22: y<=15.5, nut room for the ear screws at y 20.1)
    # left: lock servo plate (horizontal under tabs) + arm to housing
    zt = T_LOCK[2] + U['sv_tab_z'][0]
    part.add(Box((-84, 92, zt - 6), (-22, 132, zt)))
    part.add(Box((-58, 0, zt - 6), (-32, 100, zt)))
    part.add(Box((-58, 10, zt - 6), (-52, 96, 12)))                    # vertical rib
    # pin guide block + posts
    gy0, gy1 = 133.0, 142.0
    part.add(Box((-70, gy0, 14), (-54, gy1, 30)))
    part.add(Box((-70, 130.5, zt - 6), (-66, 142, 14.5)))
    part.add(Box((-58, 130.5, zt - 6), (-54, 142, 14.5)))
    # rear bar to cord anchor + limit flag
    part.add(Box((-70, 133, 14), (-8, 142, 24)))                      # rear bar (clear of rack x>=-6)
    part.add(Box((-20, 120, 14), (-10, 134, 34)))                     # cord anchor post
    # end-stop tab: rides beside the rack teeth (x<4) and hits the rack-end lugs at q=-3 / 203
    part.add(Box((-9.0, 129.0, TAB_Z[0]), (TAB_X[0], 136.0, 24.0)))       # riser from the rear bar (outside lug x)
    part.add(Box((TAB_X[0] - 0.01, 129.0, TAB_Z[0]), (TAB_X[1], 136.0, TAB_Z[1])))
    # ---- cuts
    for s in (1, -1):
        part.sub(Cyl(u['bush_od'] / 2 + 0.1, -H - 1, -H + u['bush_len'], t=(s * 45, 0, 0)))
        part.sub(Cyl(u['bush_od'] / 2 + 0.1, H - u['bush_len'], H + 1, t=(s * 45, 0, 0)))
        part.sub(Cyl(6.0, -H, H, t=(s * 45, 0, 0)))
    # lift servo body + tab screws
    part.sub(body_cut(R_LIFT, T_LIFT))
    part.sub(*tab_holes(R_LIFT, T_LIFT, u['m4']))
    # lock servo body + tab screws
    part.sub(body_cut(R_LOCK, T_LOCK))
    part.sub(*tab_holes(R_LOCK, T_LOCK, u['m4']))
    # pin bore + spring counterbore
    part.sub(cyl(3.2, (u['lock_x'], gy0 - 1, LOCK_PIN_Z), (u['lock_x'], gy1 + 1, LOCK_PIN_Z)))
    # anchor hole for cord
    part.sub(cyl(1.6, (-21, 125, 30), (-9, 125, 30)))
    # head bolts on front beam (4x M3 through y, nut pockets behind)
    for xx in (-15, 15):
        for zz in (-20, 20):
            part.sub(cyl(u['m3'] / 2, (xx, -45, zz), (xx, -29, zz)))
            part.sub(Hex(u['m3_nut'], 0, 4, R=AXIS_R['y'], t=(xx, -34, zz)))
    # gear plane keep-out (sweep): nothing of the carriage may enter |x-13|<6.5 inside r<85
    return part


def sector_gear():
    u = U
    poly = sector_gear_polygon(80.0, 68.0)
    F = Field2D(poly, res=0.03)
    # gear plane: local (u,v) = (y - yg, z), extrude along x from GX0 to GX1
    Rg = np.column_stack([[0, 1, 0], [0, 0, 1], [1, 0, 0]])   # local x->y, y->z, z->x
    part = Part('UM08_Lift_Sector_Gear_m2_r80', (GX0, u['yg'] - 30, -84), (GX1, u['yg'] + 84, 84), 0.12)
    part.add(Extrude(F, GX0, GX1, R=Rg, t=(0, u['yg'], 0)))
    hub_r = 21.0
    part.add(cyl(hub_r, (GX0, u['yg'], 0), (GX1, u['yg'], 0)))
    for a in (-60.0, 0.0, 60.0):
        Rs = Rx(a)
        part.add(Box((GX0, 0, -4.5), (GX1, 70.5, 4.5), R=Rs, t=(0, u['yg'], 0)))
    part.sub(cyl(3.6, (GX0 - 1, u['yg'], 0), (GX1 + 1, u['yg'], 0)))
    for k in range(4):
        a = np.radians(45 + 90 * k)
        yy, zz = u['yg'] + u['adapter_pcd'] / 2 * np.cos(a), u['adapter_pcd'] / 2 * np.sin(a)
        part.sub(cyl(u['m3'] / 2, (GX0 - 1, yy, zz), (GX1 + 1, yy, zz)))
        part.sub(Hex(u['m3_nut'], 0, 3.0, R=AXIS_R['x'], t=(GX0 - 0.01, yy, zz)))
    return part


def lock_carrier():
    """Pin carrier (scotch yoke). Modelled at the ENGAGED position (finger at +y)."""
    u = U
    yf = LOCK_SHAFT[1] + 5.5
    part = Part('UM11_Lock_Pin_Carrier', (u['lock_x'] - 10, yf - 7, 18), (u['lock_x'] + 10, yf + 15, 31), 0.12)
    part.add(Box((u['lock_x'] - 9, yf - 6, 18.6), (u['lock_x'] + 9, yf + 14, 30.0)))
    part.sub(Box((u['lock_x'] - 10, yf - 2.65, 17), (u['lock_x'] + 10, yf + 2.65, 26.6)))   # finger slot (open below)
    part.sub(cyl(2.95, (u['lock_x'], yf + 3.2, LOCK_PIN_Z), (u['lock_x'], yf + 15, LOCK_PIN_Z)))  # 6 mm pin, press
    return part


def pan_bracket():
    u = U
    zt = T_PAN[2] + u['sv_tab_z'][0]
    part = Part('UM12_Pan_Servo_Bracket', (-22, -96, -32), (43, -44, zt), 0.2)
    part.add(Box((-22, -50, -32), (22, -44, zt)))                      # back plate on beam
    part.add(Box((-22, -96, zt - 6), (43, -44, zt)))                   # tab plate
    part.add(Box((-22, -96, zt - 30), (-18, -50, zt)))                   # gussets
    part.add(Box((39, -96, zt - 30), (43, -50, zt)))
    part.add(Box((22, -50, zt - 30), (43, -46, zt)))
    part.sub(body_cut(R_PAN, T_PAN))
    part.sub(*tab_holes(R_PAN, T_PAN, u['m4']))
    for xx in (-15, 15):
        for zz in (-20, 20):
            part.sub(cyl(u['m3'] / 2, (xx, -51, zz), (xx, -43, zz)))
            part.sub(cyl(3.1, (xx, -51, zz), (xx, -48, zz)))
    return part


def pan_yoke():
    u = U
    z0 = 70.0 + u['adapter_t']
    xt = T_TILT[0] - u['sv_tab_z'][0]          # tab underside x (body-bottom side of tabs)
    part = Part('UM13_Pan_Yoke_Tilt_Mount', (-22, -98, z0), (xt + 6, -62, TILT_Z + 42), 0.2)
    part.add(RBox2((-22, -98, z0), (xt + 6, -62, z0 + 6), r=4))
    part.add(Box((xt, -98, z0), (xt + 6, -62, TILT_Z + 42)))
    part.add(Box((xt - 14, -98, z0), (xt, -94, z0 + 30)))
    part.add(Box((xt - 14, -66, z0), (xt, -62, z0 + 30)))
    part.sub(body_cut(R_TILT, T_TILT))
    part.sub(*tab_holes(R_TILT, T_TILT, u['m4']))
    c = np.array([PAN_XY[0], PAN_XY[1], 0.0])    # R22 fix: z comes from the Cyl limits only (was added twice)
    part.sub(Cyl(3.6, z0 - 1, z0 + 7, t=c))
    for k in range(4):
        a = np.radians(45 + 90 * k)
        off = np.array([u['adapter_pcd'] / 2 * np.cos(a), u['adapter_pcd'] / 2 * np.sin(a), 0])
        part.sub(Cyl(u['m3'] / 2, z0 - 1, z0 + 7, t=c + off))
        part.sub(Hex(u['m3_nut'], z0 + 3.5, z0 + 7, t=c + off))
    return part


CAM = dict(w=25.0, h=24.0, hole_dx=21.0, hole_dy=12.5, hole_top=2.0, t=1.0, lens_from_top=9.5)


def camera_tray():
    """Flange on tilt horn adapter (x 8..12) -> arm -> vertical plate holding Cam3 facing -y."""
    u = U
    xa = 18.0 - u['adapter_t']             # adapter front face x = 12
    yc, zc = PAN_XY[1], TILT_Z
    part = Part('UM14_Camera_Tilt_Tray', (-26, yc - 20, zc - 20), (xa, yc + 18, zc + 20), 0.12)
    part.add(cyl(u['adapter_d'] / 2, (xa - 4, yc, zc), (xa, yc, zc)))
    # board plate (normal y) behind the board, x -22.5..2.5
    xb0, xb1 = -10 - CAM['w'] / 2 - 1.5, -10 + CAM['w'] / 2 + 1.5
    part.add(Box((xb0, yc - 3, zc - 15), (xa - 2, yc + 1, zc + 15)))
    # lens centre on the tilt axis: board top edge at zc + lens_from_top
    ztop = zc + CAM['lens_from_top']
    for hx in (-CAM['hole_dx'] / 2, CAM['hole_dx'] / 2):
        for hz in (ztop - CAM['hole_top'], ztop - CAM['hole_top'] - CAM['hole_dy']):
            part.add(cyl(2.4, (-10 + hx, yc - 6, hz), (-10 + hx, yc - 2.99, hz)))     # 3 mm standoff
            part.sub(cyl(1.0, (-10 + hx, yc - 7, hz), (-10 + hx, yc + 2, hz)))          # M2 self-tap pilot
    part.sub(Box((-19, yc - 4, zc - 16), (-1, yc + 2, ztop - CAM['h'] - 0.5)))          # FFC exit below board
    part.sub(cyl(3.6, (xa - 5, yc, zc), (xa + 1, yc, zc)))
    for k in range(4):
        a = np.radians(45 + 90 * k)
        yy, zz = yc + u['adapter_pcd'] / 2 * np.cos(a), zc + u['adapter_pcd'] / 2 * np.sin(a)
        part.sub(cyl(u['m3'] / 2, (xa - 5, yy, zz), (xa + 1, yy, zz)))
        part.sub(Hex(u['m3_nut'], 0, 3.0, R=AXIS_R['x'], t=(xa - 4.01, yy, zz)))
    return part


# ------------------------------------------------------------------ coupons
def qc_rod():
    part = Part('QC-U1_Rod_Bushing_Coupon', (0, 0, 0), (96, 26, 16), 0.1)
    part.add(RBox2((0, 0, 0), (96, 26, 16), r=3))
    for k, d in enumerate((10.15, 10.25, 10.35, 10.45)):
        part.sub(Cyl(d / 2, -1, 17, t=(12 + 24 * k, 13, 0)))
        for j in range(k + 1):
            part.sub(Box((4 + 24 * k + 3 * j, 0.6, 15.4), (5 + 24 * k + 3 * j, 3, 16.5)))
    return part


def qc_servo():
    """Servo body/tab fit + horn recess check (MG996R)."""
    u = U
    part = Part('QC-U2_MG996R_Fit_Coupon', (-26, -20, 0), (46, 20, 6), 0.15)
    part.add(RBox2((-26, -20, 0), (46, 20, 6), r=3))
    T = np.array([0, 0, -u['sv_tab_z'][0]])
    part.sub(Box((-u['sv_shaft_x'] - 0.4, -u['sv_W'] / 2 - 0.4, -1), (u['sv_L'] - u['sv_shaft_x'] + 0.4, u['sv_W'] / 2 + 0.4, 7)))
    for hx in u['sv_tab_holes']:
        for hy in (-u['sv_tab_hole_y'], u['sv_tab_hole_y']):
            part.sub(Cyl(u['m4'] / 2, -1, 7, t=(hx, hy, 0)))
    return part


def qc_horn():
    part = Part('QC-U3_Horn_Adapter_Coupon', (-18, -18, 0), (18, 18, 6), 0.1)
    p = adapter_disc('tmp', np.array([0.0, 0, 0]), np.eye(3))
    p.name = 'QC-U3_Horn_Adapter_Coupon'
    return p


def qc_cam():
    part = Part('QC-U4_Cam3_Hole_Coupon', (-17, -17, 0), (17, 17, 6), 0.1)
    part.add(RBox2((-17, -17, 0), (17, 17, 2.5), r=3))
    for hx in (-CAM['hole_dx'] / 2, CAM['hole_dx'] / 2):
        for hz in (6.25, -6.25):
            part.add(Cyl(2.4, 2.4, 5.5, t=(hx, hz, 0)))
            part.sub(Cyl(1.0, -1, 7, t=(hx, hz, 0)))
    return part


def factories():
    F = [('Base', lambda: [base_block()]), ('Top', lambda: [top_block()]),
         ('BackboneL', lambda: [backbone_segment(True)]), ('BackboneU', lambda: [backbone_segment(False)]),
         ('Rack', lambda: [rack()]), ('Carriage', lambda: [carriage()]), ('Bushing', lambda: [bushing()]),
         ('Gear', lambda: [sector_gear()]),
         ('AdapterLift', lambda: [adapter_disc('UM09_Horn_Adapter', np.array([0.0, 0, 0]), np.eye(3))]),
         ('AdapterLock', lambda: [adapter_disc('UM10_Horn_Adapter_Lock_Finger', np.array([0.0, 0, 0]), np.eye(3), finger=True)]),
         ('Carrier', lambda: [lock_carrier()]), ('PanBracket', lambda: [pan_bracket()]),
         ('PanYoke', lambda: [pan_yoke()]), ('Tray', lambda: [camera_tray()]),
         ('Pulley', lambda: [pulley()]), ('PulleyBracket', lambda: [pulley_bracket()]), ('Canister', canister), ('Collar', lambda: [rod_collar()]),
         ('FFCFixed', lambda: [ffc_clip_fixed()]), ('FFCMoving', lambda: [ffc_clip_moving()]),
         ('QC-U1', lambda: [qc_rod()]), ('QC-U2', lambda: [qc_servo()]), ('QC-U4', lambda: [qc_cam()])]
    return F
