"""PhotoBuddy R22 lower drive — parametric parts.

R22: axle / caster run on printed bushings by default (P['axle']='bushing').
P['axle']='bearing' rebuilds the R21.4 608ZZ version unchanged.

Robot frame: x lateral (right +), y rearward (+), z up, ground z=0,
wheel axle line y=0, z=42.5. All right-side parts; left side = mirror x.
"""
import numpy as np
from sdf import *

P = dict(
    # purchased / nominal (MEASURE items flagged in README)
    wheel_d=85.0, wheel_w=39.0, track_half=190.0, z_axle=42.5,
    motor_d=37.0, motor_ecc=7.0,            # JGB37/ED37 gearbox: shaft 7mm above gearbox centre (body down)
    motor_pcd=31.0, motor_screw=3.4, boss_d=12.6, boss_h=6.0,
    shaft_flat=2.5, shaft_d=6.0,
    bear_od=22.15, bear_w=7.0, bear_lip_id=16.0, race_od=11.5,   # 608ZZ (bearing variant)
    axle='bushing',                         # 'bushing' (R22 default) | 'bearing' (R21.4, 608ZZ)
    # R22 printed bushings (MEASURE with QC-L1)
    # Axle: a printed drive tube (LD19) on the bolt is clamped coupler-collar-tube-hub-nuts
    # exactly like the R21.4 race stack; the tube turns inside stationary flanged sleeves (LD09).
    sleeve_od=18.0, sleeve_bore=18.15,   # sleeve OD / its bore in the block (QC-L1 row A)
    flange_d=24.0, flange_t=1.5, flange_flat=10.5,  # anti-rotation flat at +z
    thrust_gap=0.2,        # designed axial gap at each flange face (no adjustment needed)
    pin_od=12.0, pin_run=12.4,   # printed tube OD / bore that turns on it   (QC-L1 row B)
    thrust_od=16.0,        # collar and hub nose OD in the bushing build (bear on the flanges)
    m8_clear=8.4, m8_head_af=13.25, m8_head_h=5.6, m8_nut_af=13.25, m8_nut_h=6.5,
    m4=4.4, m5=5.5, m3=3.4,
    # deck
    deck_x=156.0, deck_y0=-45.0, deck_y1=255.0, deck_z0=56.0, deck_t=10.0,
    seam_y=115.0, lap=10.0,
    # drive chain (x positions, right side)
    mface=82.0, plate_t=6.0,
    # wheel interface (MEASURE): spigot through wheel bore + flange screws
    wheel_bore=22.0, wheel_flange_d=46.0, wheel_pcd=30.0, wheel_screw=3.4,
    # caster
    caster_y=215.0, caster_trail=18.0, caster_wd=32.0, caster_ww=16.0,
    # battery ES7-12
    batt=(151.0, 65.0, 94.0), batt_y=75.0,
)


def chain(p=P):
    """Axial stack along +x for the right wheel (all derived)."""
    c = {}
    c['plate'] = (p['mface'], p['mface'] + p['plate_t'])
    c0 = c['plate'][1] + 0.8
    c['coupler'] = (c0, c0 + 16 + 2 + p['m8_head_h'] + 2.0)
    c['dbore'] = (c0, c0 + 16)
    c['head_pocket'] = (c0 + 18, c0 + 18 + p['m8_head_h'])
    c['head_under'] = c['head_pocket'][1]
    c['collar'] = (c['coupler'][1], c['coupler'][1] + 2.5)
    c['bear_in'] = (c['collar'][1], c['collar'][1] + p['bear_w'])
    c['block_in'] = (c['bear_in'][0] - 1.2, c['bear_in'][0] - 1.2 + 12.0)  # lip on motor side
    c['bear_out'] = (145.0, 152.0)
    c['block_out'] = (c['bear_out'][0] - 3.8, c['bear_out'][1] + 1.2)       # lip on wheel side
    c['spacer'] = (c['bear_in'][1], c['bear_out'][0])
    # R22 review P1-01: only the inner nut is captured (hex pocket one nut deep at the hub
    # end); the outer jam nut sits OUTSIDE the hub on the bolt end, turned with a 13 mm
    # wrench against the inner nut. That locks hub and bolt in both drive directions.
    # Bolt: M8x110 half thread (DIN 931, b = 22) instead of M8x100.
    c['hub_end'] = c['head_under'] + 100.0
    c['bolt_len'] = 110.0
    c['bolt_tip'] = c['head_under'] + c['bolt_len']
    c['thread'] = (c['bolt_tip'] - 22.0, c['bolt_tip'])
    c['hub'] = (c['bear_out'][1], c['hub_end'])
    c['nut_pocket'] = (c['hub_end'] - p['m8_nut_h'] - 0.4, c['hub_end'])
    c['jam_nut'] = (c['hub_end'], c['hub_end'] + p['m8_nut_h'])
    c['wheel'] = (p['track_half'] - p['wheel_w'] / 2, p['track_half'] + p['wheel_w'] / 2)
    # R22 bushing stack: flanged sleeves sit in the same blocks; the rotating stack
    # (coupler-collar ... hub) only touches the flange faces, never clamps them.
    g, ft = p['thrust_gap'], p['flange_t']
    c['flange_in'] = (c['collar'][1] + g, c['collar'][1] + g + ft)
    c['sleeve_in'] = (c['flange_in'][1], c['block_in'][1])
    c['flange_out'] = (c['hub'][0] - g - ft, c['hub'][0] - g)
    c['sleeve_out'] = (c['block_out'][0], c['flange_out'][0])
    return c


C = chain()
ZA = P['z_axle']
ZD0, ZD1 = P['deck_z0'], P['deck_z0'] + P['deck_t']


def xcyl(r, x0, x1, y=0.0, z=ZA):
    return cyl(r, (x0, y, z), (x1, y, z))


def zhole(d, x, y, z0=-50, z1=300):
    return cyl(d / 2, (x, y, z0), (x, y, z1))


# ------------------------------------------------------------------ hole maps
def deck_holes(p=P):
    """List of (diameter, x, y, tag) through-holes in the full deck."""
    H = []
    for s in (1, -1):
        bi, bo = C['block_in'], C['block_out']
        for xc in ((bi[0] + bi[1]) / 2, (bo[0] + bo[1]) / 2):
            for yy in (-24, 24):
                H.append((p['m4'], s * xc, yy, 'bearing_block'))
        for xx in (64.0, 78.0):
            for yy in (-27, 27):
                H.append((p['m4'], s * xx, yy, 'motor_mount'))
        # battery tray
        for yy in (52.0, 98.0):
            H.append((p['m4'], s * 88.0, yy, 'battery_tray'))
        # BTS7960 plates
        for dx in (-20, 20):
            H.append((p['m4'], s * (118.0 + dx), 205.0, 'bts_plate'))
    # caster base 4x M4 + pivot head clearance
    cy = p['caster_y']
    for dx in (-21, 21):
        for dy in (-21, 21):
            H.append((p['m4'], dx, cy + dy, 'caster'))
    H.append((24.0, 0.0, cy, 'caster_pivot'))
    # column interface (PB00 future): 6x M5
    for xx in (-50, 50):
        for yy in (145.0, 170.0, 195.0):
            H.append((p['m5'], xx, yy, 'column_if'))
    # cable pass-throughs
    for xx in (-30, 30):
        H.append((20.0, xx, 145.0, 'cable'))
    # lap-joint bolts
    # R22: the two rear lap bolts (y 200, 240) sat under the caster-base flange; the base
    # (4x M4 at x=+-21) now splices that part of the seam, one lap bolt moved to y 175.
    for yy in (-28.0, 22.0, 75.0, 150.0, 175.0):
        H.append((p['m4'], 0.0, yy, 'lap_x'))
    # R22: lap bolts at y 119 (still inside the 105..125 overlap) so heads clear the battery tray (y<=112.3)
    for xx in (-140.0, -100.0, -40.0, 40.0, 100.0, 140.0):
        H.append((p['m4'], xx, p['seam_y'] + 4.0, 'lap_y'))
    H.append((p['m4'], 0.0, p['seam_y'] + 4.0, 'lap_corner'))
    return H


# ---------------------------------------------------------------------- parts
def deck_quarter(q, h=0.3, p=P):
    """q in FL, FR, RL, RR. Two 5mm layers with shifted seams = half-lap joints."""
    X, Y0, Y1, sy, L = p['deck_x'], p['deck_y0'], p['deck_y1'], p['seam_y'], p['lap']
    zm = ZD0 + p['deck_t'] / 2
    left, front = q[1] == 'L', q[0] == 'F'

    def region(layer):
        sx = L if layer == 0 else -L       # bottom layer seams shifted +, top layer -
        syy = sy + (L if layer == 0 else -L)
        x0, x1 = (-X, sx) if left else (sx, X)
        y0, y1 = (Y0, syy) if front else (syy, Y1)
        return x0, x1, y0, y1

    g = 0.15   # assembly clearance at internal butt seams

    def trim(r):
        x0, x1, y0, y1 = r
        if x0 > -X: x0 += g
        if x1 < X: x1 -= g
        if y0 > Y0: y0 += g
        if y1 < Y1: y1 -= g
        return x0, x1, y0, y1

    r0, r1 = trim(region(0)), trim(region(1))
    lo = (min(r0[0], r1[0]), min(r0[2], r1[2]), ZD0)
    hi = (max(r0[1], r1[1]), max(r0[3], r1[3]), ZD1)
    part = Part(f'LD0{"FL FR RL RR".split().index(q) + 1}_Deck_{q}', lo, hi, h)
    cr = 6.0
    part.add(Box((r0[0], r0[2], ZD0), (r0[1], r0[3], zm)))
    part.add(Box((r1[0], r1[2], zm), (r1[1], r1[3], ZD1)))
    # round this quadrant's outer deck corner
    cx, cy = (-X if left else X), (Y0 if front else Y1)
    sxn, syn = -np.sign(cx), -np.sign(cy)
    part.sub(Box((min(cx, cx + sxn * cr), min(cy, cy + syn * cr), ZD0 - 1), (max(cx, cx + sxn * cr), max(cy, cy + syn * cr), ZD1 + 1)))
    part.add(Cyl(cr, ZD0, ZD1, t=(cx + sxn * cr, cy + syn * cr, 0)))
    part.inter(Box((-X, Y0, ZD0), (X, Y1, ZD1)))
    for d, x, y, tag in deck_holes(p):
        part.sub(zhole(d, x, y))
    # light-weighting windows away from fixings (front & rear centre)
    return part


def motor_mount(h=0.2, p=P):
    """Right motor mount: vertical face plate (x=mface..+6) + two side flanges under deck."""
    x0, x1 = C['plate']
    zc = ZA - p['motor_ecc']              # gearbox centre (body hangs down)
    part = Part('LD05_Motor_Mount_R', (56, -36, zc - 22), (x1, 36, ZD0), h)
    part.add(Box((x0, -34, zc - 21), (x1, 34, ZD0)))
    # side flanges (beside motor body |y|>=20)
    for s in (1, -1):
        ylo, yhi = (20.5, 34) if s > 0 else (-34, -20.5)
        part.add(Box((58, ylo, ZD0 - 6), (x1, yhi, ZD0)))
        # gusset webs from flange to plate, split to leave nut room under the flange holes (x 64, 78)
        for gx0, gx1 in ((68.8, 73.2), (82.8, x1)):
            part.add(Box((gx0, ylo if s > 0 else yhi - 5, zc - 10), (gx1, (ylo + 5) if s > 0 else yhi, ZD0)))
    # motor body clearance (cylinder of motor, from face inward)
    part.sub(xcyl(p['motor_d'] / 2 + 0.6, 0, x0, z=zc))
    # boss & screw holes (12 positions minus the one hitting the boss)
    part.sub(xcyl(p['boss_d'] / 2, x0 - 1, x1 + 1))
    for k in range(12):
        a = np.radians(90 + 30 * k)
        yy, zz = p['motor_pcd'] / 2 * np.cos(a), zc + p['motor_pcd'] / 2 * np.sin(a)
        if np.hypot(yy, zz - ZA) < p['boss_d'] / 2 + 2.0:
            continue
        part.sub(xcyl(p['motor_screw'] / 2, x0 - 1, x1 + 1, y=yy, z=zz))
    # coupler clearance in front of plate is free; deck bolt holes
    for d, x, y, tag in deck_holes(p):
        if tag == 'motor_mount' and x > 0:
            part.sub(zhole(d, x, y))
    part.inter(Box((50, -40, 0), (x1, 40, ZD0)))
    return part


def bushing_block(h=0.2, p=P):
    """R22: same envelope and deck holes as the 608 block, but a straight bore for a
    printed flanged sleeve (LD09). Counterbore with an anti-rotation flat at +z on the
    -x face (inner position). Outer position = same part turned 180 deg about z."""
    b0, b1 = C['block_in']
    xc = (b0 + b1) / 2
    zb = ZA - 16.0
    part = Part('LD06_Bushing_Block', (b0, -31, zb), (b1, 31, ZD0), h)
    part.add(Box((b0, -16, ZA), (b1, 16, ZD0)))
    part.add(xcyl(16, b0, b1))
    part.add(Box((b0, -31, ZD0 - 6), (b1, 31, ZD0)))          # top flange
    part.add(Box((b0 + 3, -19, ZD0 - 16), (b1 - 3, 19, ZD0)))  # flange gusset band (R22: +-19, nut room)
    part.sub(xcyl(p['sleeve_bore'] / 2, b0 - 1, b1 + 1))
    f1 = C['flange_in'][1]
    rc = p['flange_d'] / 2 + 0.2
    part.sub(Intersect2(xcyl(rc, b0 - 1, f1), Box((b0 - 2, -rc - 1, ZA - rc - 1), (f1, rc + 1, ZA + p['flange_flat'] + 0.2))))
    # entry chamfer on the +x face (that face is printed on the bed: elephant-foot relief)
    part.sub(cyl(p['sleeve_bore'] / 2 + 0.5, (b1 + 0.01, 0, ZA), (b1 - 0.5, 0, ZA), r1=p['sleeve_bore'] / 2))
    for yy in (-24, 24):
        part.sub(zhole(p['m4'], xc, yy))
    part.inter(Box((b0, -40, 0), (b1, 40, ZD0)))
    return part


def axle_sleeve(h=0.12, p=P):
    """R22: flanged PETG sleeve, stationary in LD06; the drive tube LD19 turns inside.
    Built at the inner position (flange on -x). Used 4x (outer = turned 180 deg about z)."""
    f0, f1 = C['flange_in']
    s1 = C['sleeve_in'][1]
    rf = p['flange_d'] / 2
    part = Part('LD09_Axle_Sleeve_OD18', (f0, -rf, ZA - rf), (s1, rf, ZA + rf), h)
    part.add(Intersect2(xcyl(rf, f0, f1), Box((f0 - 1, -rf - 1, ZA - rf - 1), (f1 + 1, rf + 1, ZA + p['flange_flat']))))
    part.add(xcyl(p['sleeve_od'] / 2, f1 - 0.01, s1))
    part.sub(xcyl(p['pin_run'] / 2, f0 - 1, s1 + 1))
    # grease groove along the top of the bore (load side is the bottom)
    part.sub(Box((f0 + 1.0, -0.6, ZA + p['pin_run'] / 2 - 0.3), (s1 + 1, 0.6, ZA + p['pin_run'] / 2 + 0.6)))
    # flange face is printed on the bed: chamfer the bore entry there
    part.sub(cyl(p['pin_run'] / 2 + 0.4, (f0 - 0.01, 0, ZA), (f0 + 0.4, 0, ZA), r1=p['pin_run'] / 2))
    return part


def axle_tube(h=0.1, p=P):
    """R22: printed drive tube on the M8 bolt from the collar to the hub nose. It is the
    clamped spacer of the rotating stack (like LD09 in R21.4) and the journal in both sleeves."""
    a, b = C['collar'][1], C['hub'][0]
    r = p['pin_od'] / 2
    part = Part(f'LD19_Axle_Tube_{b - a:.1f}', (a, -r, ZA - r), (b, r, ZA + r), h)
    part.add(xcyl(r, a, b))
    part.sub(xcyl(p['m8_clear'] / 2, a - 1, b + 1))
    return part


def bearing_block(h=0.2, p=P):
    """608ZZ pillow block (one part, used 4x). Built for the right inner position:
    lip on -x side. Outer position = same part rotated 180 deg about z."""
    b0, b1 = C['block_in']
    xc = (b0 + b1) / 2
    zb = ZA - 16.0
    part = Part('LD06_Bearing_Block_608', (b0, -31, zb), (b1, 31, ZD0), h)
    part.add(Box((b0, -16, ZA), (b1, 16, ZD0)))
    part.add(xcyl(16, b0, b1))
    part.add(Box((b0, -31, ZD0 - 6), (b1, 31, ZD0)))          # top flange
    part.add(Box((b0 + 3, -19, ZD0 - 16), (b1 - 3, 19, ZD0)))  # flange gusset band (R22: +-19, nut room)
    lip0 = C['bear_in'][0] - 1.2
    part.sub(xcyl(p['bear_od'] / 2, C['bear_in'][0], b1 + 1))  # pocket opens to +x
    part.sub(xcyl(p['bear_lip_id'] / 2, b0 - 1, b1 + 1))
    # pocket entry chamfer
    part.sub(cyl(p['bear_od'] / 2, (b1 - 0.6, 0, ZA), (b1 + 0.01, 0, ZA), r1=p['bear_od'] / 2 + 0.6))
    for yy in (-24, 24):
        part.sub(zhole(p['m4'], xc, yy))
    part.inter(Box((b0, -40, 0), (b1, 40, ZD0)))
    return part


def coupler(h=0.15, p=P):
    """D6 motor shaft -> M8 bolt head. Radial T-slot lets it slide onto the head."""
    c0, c1 = C['coupler']
    part = Part('LD07_Coupler_D6_M8Head', (c0, -11, ZA - 11), (c1, 11, ZA + 11), h)
    part.add(xcyl(11.0, c0, c1))
    # D bore
    d0, d1 = C['dbore']
    part.sub(Intersect2(xcyl(p['shaft_d'] / 2 + 0.08, d0 - 1, d1),
                        Box((d0 - 2, -20, ZA - 20), (d1, 20, ZA + p['shaft_flat'] + 0.08))))
    # head pocket (hex) + T-slot to +y side
    h0, h1 = C['head_pocket']
    part.sub(Hex(p['m8_head_af'], 0, h1 - h0, R=Ry(90), t=(h0, 0, ZA)))
    part.sub(Box((h0, 0, ZA - p['m8_head_af'] / 2), (h1, 20, ZA + p['m8_head_af'] / 2)))
    # shank slot through the end wall
    part.sub(Box((h1 - 0.01, 0, ZA - p['m8_clear'] / 2), (c1 + 1, 20, ZA + p['m8_clear'] / 2)))
    part.sub(xcyl(p['m8_clear'] / 2, h1 - 0.01, c1 + 1))
    # small chamfer on D-bore entry
    part.sub(cyl(p['shaft_d'] / 2 + 0.6, (c0 - 0.01, 0, ZA), (c0 + 0.6, 0, ZA), r1=p['shaft_d'] / 2 + 0.08))
    return part


class Intersect2(Prim):
    def __init__(self, a, b):
        super().__init__()
        self.a, self.b = a, b

    def bbox(self):
        la, ha = self.a.bbox(); lb, hb = self.b.bbox()
        return np.maximum(la, lb), np.minimum(ha, hb)

    def eval_world(self, X, Y, Z):
        return np.maximum(self.a.eval_world(X, Y, Z), self.b.eval_world(X, Y, Z))


def ring(name, x0, x1, ri, ro, h=0.15):
    part = Part(name, (x0, -ro, ZA - ro), (x1, ro, ZA + ro), h)
    part.add(xcyl(ro, x0, x1))
    part.sub(xcyl(ri, x0 - 1, x1 + 1))
    return part


def collar(p=P):
    if p['axle'] == 'bushing':
        return ring('LD08_Thrust_Collar_2p5', *C['collar'], p['m8_clear'] / 2, p['thrust_od'] / 2)
    return ring('LD08_Race_Collar_2p5', *C['collar'], p['m8_clear'] / 2, p['race_od'] / 2)


def spacer(p=P):
    a, b = C['spacer']
    return ring(f'LD09_608_Inner_Spacer_{b - a:.1f}', a, b, p['m8_clear'] / 2, p['race_od'] / 2)


def hub(h=0.2, p=P):
    """Wheel hub: nose on outer race... (inner race), jam-nut hex pocket at outer end.
    Wheel interface (spigot + flange screws) = MEASURE parameters."""
    x0, x1 = C['hub']
    w0, w1 = C['wheel']
    R = max(p['wheel_flange_d'], p['wheel_bore']) / 2
    part = Part('LD10_Wheel_Hub', (x0, -R, ZA - R), (x1, R, ZA + R), h)
    nose = p['thrust_od'] / 2 if p['axle'] == 'bushing' else p['race_od'] / 2
    part.add(xcyl(nose, x0, x0 + 2.6))                               # nose on inner race / drive tube end
    part.add(xcyl(11.0, x0 + 2.6, w0 - 5.0))                         # under-deck section (r<=11)
    part.add(xcyl(p['wheel_flange_d'] / 2, w0 - 5.0, w0))            # flange against wheel inner face
    part.add(xcyl(p['wheel_bore'] / 2 - 0.15, w0, x1))               # spigot through wheel bore
    part.sub(xcyl(p['m8_clear'] / 2, x0 - 1, x1 + 1))
    n0, n1 = C['nut_pocket']
    part.sub(Hex(p['m8_nut_af'], 0, n1 - n0 + 1, R=Ry(90), t=(n0, 0, ZA)))
    for k in range(4):
        a = np.radians(45 + 90 * k)
        part.sub(xcyl(p['wheel_screw'] / 2, w0 - 6, w0 + 1, y=p['wheel_pcd'] / 2 * np.cos(a), z=ZA + p['wheel_pcd'] / 2 * np.sin(a)))
    return part


def battery_tray(h=0.25, p=P):
    L, W, H = p['batt']
    y0 = p['batt_y'] - W / 2 - 0.8
    y1 = p['batt_y'] + W / 2 + 0.8
    part = Part('LD15_Battery_Tray_ES7-12', (-95, y0 - 4, ZD1), (95, y1 + 4, ZD1 + 32), h)
    part.add(RBox2((-L / 2 - 4.8, y0 - 4, ZD1), (L / 2 + 4.8, y1 + 4, ZD1 + 30), r=4))
    part.sub(Box((-L / 2 - 0.8, y0, ZD1 + 3), (L / 2 + 0.8, y1, ZD1 + 40)))
    for s in (1, -1):  # bolt ears
        part.add(RBox2((min(s * 78.0, s * 95), 44, ZD1), (max(s * 78.0, s * 95), 106, ZD1 + 6), r=3))
        for yy in (52.0, 98.0):
            part.sub(zhole(p['m4'], s * 88.0, yy))
        # strap slots (25 mm hook-and-loop strap)
        part.sub(Box((min(s * (L / 2 + 0.3), s * (L / 2 + 6)), p['batt_y'] - 13, ZD1 + 8), (max(s * (L / 2 + 0.3), s * (L / 2 + 6)), p['batt_y'] + 13, ZD1 + 12)))
    part.sub(Box((-50, p['batt_y'] - 20, ZD1 - 1), (50, p['batt_y'] + 20, ZD1 + 4)))   # floor window
    return part


def terminal_guard(h=0.25, p=P):
    L, W, H = p['batt']
    zt = ZD1 + 3 + H
    y0 = p['batt_y'] - W / 2 - 0.8
    y1 = p['batt_y'] + W / 2 + 0.8
    part = Part('LD16_Battery_Terminal_Guard', (-L / 2 - 4, y0 - 3, zt - 18), (L / 2 + 4, y1 + 3, zt + 14), h)
    part.add(RBox2((-L / 2 - 3.6, y0 - 3, zt - 18), (L / 2 + 3.6, y1 + 3, zt + 14), r=4))
    part.sub(Box((-L / 2 - 0.8, y0, zt - 30), (L / 2 + 0.8, y1, zt + 11)))
    for s in (1, -1):   # cable exits at both ends
        part.sub(Box((min(s * L / 2 - 2, s * L / 2 + 10), p['batt_y'] - 9, zt + 2), (max(s * L / 2 - 2, s * L / 2 + 10), p['batt_y'] + 9, zt + 20)))
    return part


def bts_plate(h=0.2, p=P):
    xc, yc = 118.0, 205.0
    part = Part('LD17_BTS7960_Plate', (xc - 34, yc - 34, ZD1), (xc + 34, yc + 34, ZD1 + 10), h)
    part.add(RBox2((xc - 34, yc - 34, ZD1), (xc + 34, yc + 34, ZD1 + 4), r=4))
    for dx in (-20, 20):
        part.sub(zhole(p['m4'], xc + dx, yc))
        part.sub(Cyl(4.2, ZD1 + 2.5, ZD1 + 5, t=(xc + dx, yc, 0)))     # head recess
    # 4 slotted standoffs: module hole spacing 40..48 mm (MEASURE), M3
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = xc + sx * 22, yc + sy * 22
            part.add(RBox2((cx - 4.5 - 2.5, cy - 4.5 - 2.5, ZD1), (cx + 4.5 + 2.5, cy + 4.5 + 2.5, ZD1 + 10), r=3))
            # diagonal slot along (sx,sy): from 20 to 24 mm half-spacing
            for t in np.linspace(-2.0, 2.0, 9):
                part.sub(Cyl(1.45, ZD1 - 1, ZD1 + 11, t=(xc + sx * (22 + t), yc + sy * (22 + t), 0)))
    return part


# ----------------------------------------------------------------- caster
def caster_parts(p=P, h=0.2):
    cy, tr = p['caster_y'], p['caster_trail']
    wd, ww = p['caster_wd'], p['caster_ww']
    zw = wd / 2
    parts = []
    # base: flange under deck, 608 outer race pocket (pivot vertical)
    base = Part('LD11_Caster_Base', (-28, cy - 28, ZD0 - 11), (28, cy + 28, ZD0), h)
    base.add(RBox2((-28, cy - 28, ZD0 - 5), (28, cy + 28, ZD0), r=5))
    base.add(Cyl(17, ZD0 - 11, ZD0, t=(0, cy, 0)))
    base.sub(Cyl(P['bear_od'] / 2, ZD0 - 11.1, ZD0 - 11 + 7.0 + 0.1, t=(0, cy, 0)))     # bearing from below
    base.sub(Cyl(P['bear_lip_id'] / 2, ZD0 - 12, ZD0 + 1, t=(0, cy, 0)))
    for dx in (-21, 21):
        for dy in (-21, 21):
            base.sub(zhole(p['m4'], dx, cy + dy))
    parts.append(base)
    # fork: crown (with race boss) + two arms, axle hole M8 at trail
    zc_top = ZD0 - 11 - 0.6            # crown top (gap under base), boss touches inner race
    zc0 = zw + wd / 2 + 2.0            # crown bottom above wheel top
    gap = ww / 2 + 1.5
    fork = Part('LD12_Caster_Fork', (-gap - 5, cy - 14, zw - 11), (gap + 5, cy + tr + 10, zc_top + 0.6), h)
    fork.add(RBox2((-gap - 5, cy - 14, zc0), (gap + 5, cy + tr + 10, zc_top), r=4))
    fork.add(Cyl(P['race_od'] / 2, zc_top, zc_top + 0.6, t=(0, cy, 0)))
    for s in (1, -1):
        x0, x1 = (gap, gap + 5) if s > 0 else (-gap - 5, -gap)
        fork.add(Box((x0, cy + tr - 10, zw), (x1, cy + tr + 10, zc0 + 0.5)))
        fork.add(cyl(10, (x0, cy + tr, zw), (x1, cy + tr, zw)))
    fork.sub(cyl(P['m8_clear'] / 2, (-gap - 6, cy + tr, zw), (gap + 6, cy + tr, zw)))
    fork.sub(Cyl(P['m8_clear'] / 2, 0, 200, t=(0, cy, 0)))
    fork.sub(Hex(P['m8_nut_af'], zc0 - 1, zc0 + 8.5, t=(0, cy, 0)))     # M8 nyloc pocket from below
    parts.append(fork)
    # wheel with 608 in hub
    wh = Part('LD13_Caster_Wheel_D32_608', (-ww / 2, cy + tr - wd / 2, 0), (ww / 2, cy + tr + wd / 2, wd), h)
    wh.add(cyl(wd / 2, (-ww / 2, cy + tr, zw), (ww / 2, cy + tr, zw)))
    wh.sub(cyl(P['bear_od'] / 2, (-ww / 2 - 1, cy + tr, zw), (-ww / 2 + 7.0, cy + tr, zw)))
    wh.sub(cyl(P['bear_od'] / 2, (ww / 2 - 7.0, cy + tr, zw), (ww / 2 + 1, cy + tr, zw)))
    wh.sub(cyl(P['bear_lip_id'] / 2, (-ww, cy + tr, zw), (ww, cy + tr, zw)))
    parts.append(wh)
    sp = Part('LD14_Caster_Race_Spacer', (gap - 1.5 - 0.1, cy + tr - 6, zw - 6), (gap, cy + tr + 6, zw + 6), 0.1)
    sp.add(cyl(P['race_od'] / 2, (ww / 2, cy + tr, zw), (gap, cy + tr, zw)))
    sp.sub(cyl(P['m8_clear'] / 2, (0, cy + tr, zw), (gap + 1, cy + tr, zw)))
    parts.append(sp)
    return parts




def caster_parts_bushing(p=P, h=0.2):
    """R22 caster without bearings.
    Pivot: printed tube LD18 is clamped between the M8x25 head and the fork crown (fully
    tightened nyloc), so bolt+tube+fork turn together inside the base bore; robot weight
    goes base-bottom -> crown thrust boss. Wheel: printed tube LD14 is clamped between the
    fork arms by the M8x40 nyloc; the wheel turns on the tube (never on bolt threads)."""
    cy, tr = p['caster_y'], p['caster_trail']
    wd, ww = p['caster_wd'], p['caster_ww']
    zw = wd / 2
    g = p['thrust_gap']
    zb0 = ZD0 - 11.0                    # base bottom
    zboss = zb0 - g                     # crown top = thrust face under the base (flat: prints on the bed)
    parts = []
    base = Part('LD11_Caster_Base_Bushing', (-28, cy - 28, zb0), (28, cy + 28, ZD0), h)
    base.add(RBox2((-28, cy - 28, ZD0 - 5), (28, cy + 28, ZD0), r=5))
    base.add(Cyl(17, zb0, ZD0, t=(0, cy, 0)))
    base.sub(Cyl(p['pin_run'] / 2, zb0 - 1, ZD0 + 1, t=(0, cy, 0)))
    base.sub(Cyl(p['pin_run'] / 2 + 0.5, ZD0 - 0.5, ZD0 + 0.01, t=(0, cy, 0)))     # bed-side chamfer step
    for dx in (-21, 21):
        for dy in (-21, 21):
            base.sub(zhole(p['m4'], dx, cy + dy))
    parts.append(base)
    zc0 = zw + wd / 2 + 2.0
    gap = ww / 2 + 1.5
    fork = Part('LD12_Caster_Fork_Bushing', (-gap - 5, cy - 14, zw - 11), (gap + 5, cy + tr + 10, zboss + 0.5), h)
    fork.add(RBox2((-gap - 5, cy - 14, zc0), (gap + 5, cy + tr + 10, zboss), r=4))
    for s in (1, -1):
        x0, x1 = (gap, gap + 5) if s > 0 else (-gap - 5, -gap)
        fork.add(Box((x0, cy + tr - 10, zw), (x1, cy + tr + 10, zc0 + 0.5)))
        fork.add(cyl(10, (x0, cy + tr, zw), (x1, cy + tr, zw)))
    fork.sub(cyl(P['m8_clear'] / 2, (-gap - 6, cy + tr, zw), (gap + 6, cy + tr, zw)))
    fork.sub(Cyl(P['m8_clear'] / 2, 0, 200, t=(0, cy, 0)))
    fork.sub(Hex(P['m8_nut_af'], zc0 - 1, zc0 + 8.5, t=(0, cy, 0)))     # M8 nyloc pocket from below
    parts.append(fork)
    # pivot tube: crown boss -> 0.2 above base top (bolt head never touches the base)
    pt = Part('LD18_Caster_Pivot_Tube', (-p['pin_od'] / 2, cy - p['pin_od'] / 2, zboss), (p['pin_od'] / 2, cy + p['pin_od'] / 2, ZD0 + g), 0.1)
    pt.add(Cyl(p['pin_od'] / 2, zboss, ZD0 + g, t=(0, cy, 0)))
    pt.sub(Cyl(P['m8_clear'] / 2, zboss - 1, ZD0 + 1, t=(0, cy, 0)))
    parts.append(pt)
    # wheel turning on the axle tube, full width leaves g end play per side
    yc = cy + tr
    hb = gap - g                        # boss face
    wh = Part('LD13_Caster_Wheel_D32_Bushing', (-hb, yc - wd / 2, 0), (hb, yc + wd / 2, wd), h)
    wh.add(cyl(wd / 2, (-hb, yc, zw), (hb, yc, zw)))    # full width (no stepped boss: flat on the bed)
    wh.sub(cyl(p['pin_run'] / 2, (-hb - 1, yc, zw), (hb + 1, yc, zw)))
    wh.sub(cyl(p['pin_run'] / 2 + 0.4, (hb + 0.01, yc, zw), (hb - 0.4, yc, zw), r1=p['pin_run'] / 2))   # +x face is on the bed
    parts.append(wh)
    at = Part('LD14_Caster_Axle_Tube', (-gap, yc - p['pin_od'] / 2, zw - p['pin_od'] / 2), (gap, yc + p['pin_od'] / 2, zw + p['pin_od'] / 2), 0.1)
    at.add(cyl(p['pin_od'] / 2, (-gap, yc, zw), (gap, yc, zw)))
    at.sub(cyl(P['m8_clear'] / 2, (-gap - 1, yc, zw), (gap + 1, yc, zw)))
    parts.append(at)
    return parts


# ----------------------------------------------------------------- coupons
def qc_608(h=0.15):
    part = Part('QC-L1_608ZZ_Pocket_Coupon', (0, 0, 0), (120, 32, 9), h)
    part.add(RBox2((0, 0, 0), (120, 32, 9), r=3))
    for k, d in enumerate((21.95, 22.05, 22.15, 22.25)):
        cx = 15 + 30 * k
        part.sub(Cyl(d / 2, 2.0, 10, t=(cx, 16, 0)))
        part.sub(Cyl(8.0, -1, 3, t=(cx, 16, 0)))
        for j in range(k + 1):   # index marks
            part.sub(Box((cx - 8 + 3 * j, 0.6, 8.4), (cx - 7 + 3 * j, 3.5, 9.5)))
    return part


def qc_bushing(h=0.15):
    """R22 QC-L1: row A = sleeve-in-block bore (sleeve_bore, sleeve OD 18),
    row B = printed tube running bore (pin_run, tube OD 12; axle sleeves, caster base, caster wheel).
    All holes vertical, like the real parts. Index notches (1..n) above-left of each hole;
    row bars on the left edge: A = 1 bar, B = 2 bars."""
    part = Part('QC-L1_Bushing_Fit_Coupon', (0, 0, 0), (110, 52, 10), h)
    part.add(RBox2((0, 0, 0), (110, 52, 10), r=3))
    rows = [(14.0, 17.0, 25.0, (18.00, 18.10, 18.20, 18.30)),   # A
            (38.0, 17.0, 25.0, (12.25, 12.40, 12.55))]          # B
    for yc, x0, pitch, ds in rows:
        for k, d in enumerate(ds):
            cx = x0 + pitch * k
            part.sub(Cyl(d / 2, -1, 11, t=(cx, yc, 0)))
            part.sub(Cyl(d / 2 + 0.4, -0.01, 0.4, t=(cx, yc, 0)))   # bed-side relief
            for j in range(k + 1):
                part.sub(Box((cx - d / 2 - 1.5 - 2.5 * j - 1, yc + d / 2 - 1, 9.3), (cx - d / 2 - 1.5 - 2.5 * j, yc + d / 2 + 2, 10.5)))
    for r, (yc, *_r) in enumerate(rows):
        for j in range(r + 1):
            part.sub(Box((2.0 + 2.2 * j, yc - 3, 9.3), (3.0 + 2.2 * j, yc + 3, 10.5)))
    return part


def qc_test_pieces(p=P):
    """Loose pieces for QC-L1: a plain sleeve (OD 18 nominal, bore pin_run) and a plain tube (OD 12).
    The tube also checks the running fit inside the test sleeve."""
    ts = Part('QC-L1b_Test_Sleeve_OD18', (-9.5, -9.5, 0), (9.5, 9.5, 10), 0.1)
    ts.add(Cyl(p['sleeve_od'] / 2, 0, 10))
    ts.sub(Cyl(p['pin_run'] / 2, -1, 11))
    tp = Part('QC-L1c_Test_Tube_OD12', (-6.5, -6.5, 0), (6.5, 6.5, 12), 0.1)
    tp.add(Cyl(p['pin_od'] / 2, 0, 12))
    tp.sub(Cyl(p['m8_clear'] / 2, -1, 13))
    return [ts, tp]


def qc_hex_d6(h=0.12):
    part = Part('QC-L2_M8Hex_D6_Coupon', (0, 0, 0), (110, 46, 8), h)
    part.add(RBox2((0, 0, 0), (110, 46, 8), r=3))
    for k, af in enumerate((13.05, 13.25, 13.45)):
        cx = 14 + 22 * k
        part.sub(Hex(af, 2.4, 9, t=(cx, 13, 0)))
        part.sub(Cyl(P['m8_clear'] / 2, -1, 9, t=(cx, 13, 0)))
    part.sub(Cyl(P['m8_clear'] / 2, -1, 9, t=(84, 13, 0)))
    part.sub(Cyl(8.2 / 2, -1, 9, t=(98, 13, 0)))
    for k, d in enumerate((6.05, 6.15, 6.25)):
        cx = 14 + 22 * k
        part.sub(Intersect2(Cyl(d / 2, -1, 9, t=(cx, 34, 0)), Box((cx - 5, 34 - 5, -2), (cx + 5, 34 + 2.5 + (d - 6) / 2, 10))))
    for k in range(3):
        for j in range(k + 1):
            part.sub(Box((4 + 22 * k + 3 * j, 42, 7.4), (5 + 22 * k + 3 * j, 45, 8.5)))
    return part


def qc_motor_face(h=0.15):
    """Hold against the real gearbox face: boss, 11 screw positions, eccentric check."""
    p = P
    part = Part('QC-L3_Motor_Face_Template', (-24, -24, 0), (24, 24, 4), h)
    part.add(Cyl(23, 0, 4))
    zc = -p['motor_ecc']
    part.sub(Cyl(p['boss_d'] / 2, -1, 5))
    for k in range(12):
        a = np.radians(90 + 30 * k)
        yy, zz = p['motor_pcd'] / 2 * np.cos(a), zc + p['motor_pcd'] / 2 * np.sin(a)
        if np.hypot(yy, zz) < p['boss_d'] / 2 + 2.0:
            continue
        part.sub(Cyl(p['motor_screw'] / 2, -1, 5, t=(yy, zz, 0)))
    part.sub(Box((-1, 20, 3), (1, 24, 5)))   # 'up' mark = shaft side
    return part


def factories():
    F = [(f'Deck_{q}', (lambda q=q: [deck_quarter(q)])) for q in ('FL', 'FR', 'RL', 'RR')]
    bush = P['axle'] == 'bushing'
    F += [('Motor_Mount', lambda: [motor_mount()]),
          ('Coupler', lambda: [coupler()]), ('Collar', lambda: [collar()]),
          ('Hub', lambda: [hub()]), ('Battery_Tray', lambda: [battery_tray()]),
          ('Terminal_Guard', lambda: [terminal_guard()]), ('BTS', lambda: [bts_plate()]),
          ('QC-L2', lambda: [qc_hex_d6()]), ('QC-L3', lambda: [qc_motor_face()])]
    if bush:
        F += [('Bushing_Block', lambda: [bushing_block()]), ('Axle_Sleeve', lambda: [axle_sleeve()]),
              ('Axle_Tube', lambda: [axle_tube()]),
              ('Caster', caster_parts_bushing), ('QC-L1', lambda: [qc_bushing()]), ('QC-L1_Test', qc_test_pieces)]
    else:
        F += [('Bearing_Block', lambda: [bearing_block()]), ('Spacer', lambda: [spacer()]),
              ('Caster', caster_parts), ('QC-L1', lambda: [qc_608()])]
    return F
