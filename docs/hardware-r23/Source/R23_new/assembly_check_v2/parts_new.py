"""New printed parts, 2026-12-12 (assembly check).
LD17b rev2 : BTS7960 IBT_2 stand, now on the 2 existing deck BTS holes (M4, 40 apart along x at y 205).
PB19-F    : rod foot (L/R mirror), on the plywood front extension, bolted through the 2 existing LD06 holes.
PB19-T    : rod top saddle (L/R mirror), holds the stand plate bottom edge in a channel.
"""
import numpy as np
from geom import *

# ------------------------------------------------------------------ LD17b rev2
def ld17b_local():
    Tb = 5.0; H = 32.0; P = 20.0; FLAT = 17.8
    m = box(-31, -28, 0, 31, 28, Tb)
    for sx in (-1, 1):
        for sy in (-1, 1):
            post = zcyl(3.6, sx * P, sy * P, 0, Tb + H, 48)
            post = post + box(min(sx * P, sx * (P + 9)), sy * P - 1.5, 0, max(sx * P, sx * (P + 9)), sy * P + 1.5, Tb + H * 0.6)
            post = post - box(-50, -FLAT, Tb, 50, FLAT, Tb + H + 1)
            m = m + post
            m = m - zcyl(1.25, sx * P, sy * P, Tb + 4, Tb + H + 1, 24)     # M3 tapping screw
    for x in (-12, 0, 12):
        m = m - box(x - 3.5, -14, -1, x + 3.5, 14, Tb + 1)                  # vents under the fins
    for y in (-20, 20):                                                    # deck BTS holes, 40 apart
        m = m - zcyl(2.25, 0, y, -1, Tb + 1, 32)
        m = m - hexz(7.3, 0, y, Tb - 3.4, Tb + 1)                           # M4 nut pocket on top
    return m

def ld17b_robot(side=1):
    """local x -> robot -y, local y -> robot +x (fins point at the side wall)."""
    M = frame(np.array([118.0, 205.0, ZD1]), np.array([0, -1.0, 0]), np.array([1.0, 0, 0]), np.array([0, 0, 1.0]))
    m = tf(ld17b_local(), M)
    return m if side > 0 else mirror_x(m)

def bts_board_robot(side=1):
    """IBT_2 board 50x50 (holes 40x40) on the posts, heatsink 28.5 under it, parts ~15 on top."""
    z0 = ZD1 + 5 + 32
    m = box(118 - 25, 205 - 25, z0, 118 + 25, 205 + 25, z0 + 1.6)
    m = m + box(118 - 25, 205 - 16, z0 - 28.5, 118 + 25, 205 + 16, z0)          # heatsink (fins along x)
    m = m + box(118 - 20, 205 - 18, z0 + 1.6, 118 + 20, 205 + 18, z0 + 16)      # components / terminals
    return m if side > 0 else mirror_x(m)

# ------------------------------------------------------------------ rod foot
HEAD_R = 4.6          # M4 socket head (dia 7) + clearance
def setscrew_block(z_c, open_dir):
    """front (-e2) block with M3 nut slot; open_dir +1 = slot opens to +z (rod-local)."""
    b = box(-5, -15, z_c - 5, 5, -4, z_c + 5)
    hole = Manifold.cylinder(30, 1.6, 1.6, 24).rotate([90, 0, 0]).translate([0, 5, z_c])   # along -y
    if open_dir > 0:
        slot = box(-2.95, -11.4, z_c - 3.3, 2.95, -8.6, z_c + 30)
    else:
        slot = box(-2.95, -11.4, z_c - 30, 2.95, -8.6, z_c + 3.3)
    return b, hole + slot

def rod_foot(side=1):
    base = box(110, -50, ZP1, 154, -12, ZP1 + 6)
    Mb = rod_frame(B)
    boss = Manifold.cylinder(43, 8.0, 8.0, SEG).translate([0, 0, -25])
    flare = Manifold.cylinder(12, 11.0, 8.0, SEG).translate([0, 0, -16])
    blk, cut = setscrew_block(8.0, +1)
    blk_r = tf(blk, Mb); bb = blk_r.bounding_box()
    pillar = (blk_r + box(bb[0], bb[1], ZP1, bb[3], bb[4], ZP1 + 1)).hull()   # prints without support
    solid = (tf(boss + flare, Mb) + pillar) ^ box(100, -80, ZP1, 170, 40, 200)
    sock = Manifold.cylinder(40, 5.15, 5.15, SEG) + Manifold.cylinder(1.0, 5.15, 5.9, SEG).translate([0, 0, 17.0])
    m = base + solid
    m = m - tf(sock + cut, Mb)
    for x in (XI, XO):
        m = m - zcyl(2.25, x, -24, ZP1 - 1, ZP1 + 7, 32)
        m = m - zcyl(HEAD_R, x, -24, ZP1 + 6, ZP1 + 60, 32)          # bolt head + hex key room
    return m if side > 0 else mirror_x(m)

def rod_foot_print(side=1):
    return rod_foot(side).translate([0, 0, -ZP1])

# ------------------------------------------------------------------ top saddle
S_TOP = 9.5; SLOT = 6.5; X0, X1 = ROD_X - 15, ROD_X + 15
SADDLE_BOLTS_X = (ROD_X - 10, ROD_X + 10); SADDLE_BOLT_S = 4.5
def rod_saddle(side=1):
    Mp = plate_frame()
    back = box(X0, SLOT, -6, X1, SLOT + 8, S_TOP)
    ledge = box(X0, -4, -6, X1, SLOT + 8, 0)
    lip = box(X0, -4, -6, X1, 0, S_TOP)
    ch = tf(back + ledge + lip, Mp)
    Mt = rod_frame(T)
    boss = Manifold.cylinder(32, 8.0, 8.0, SEG).translate([0, 0, -22])
    m = ch + tf(boss, Mt)          # no set screw at the top: plate weight + L-brackets keep the rod seated
    m = m - tf(box(X0 - 20, 0, 0, X1 + 20, SLOT, 80), Mp)                     # plate slot
    m = m - tf(box(X0 - 20, -40, S_TOP, X1 + 20, 40, 80), Mp)                 # nothing above s 9.5
    m = m - tf(box(X0 - 20, -60, -80, X1 + 20, -4, 80), Mp)                   # nothing in front of the lip
    sock = Manifold.cylinder(40, 5.15, 5.15, SEG).translate([0, 0, -40]) + Manifold.cylinder(1.0, 5.9, 5.15, SEG).translate([0, 0, -22.0])
    m = m - tf(sock, Mt)
    for x in SADDLE_BOLTS_X:                                                   # M4 through lip + plate + back
        bolt = Manifold.cylinder(60, 2.25, 2.25, 32).rotate([-90, 0, 0]).translate([x, -30, SADDLE_BOLT_S])
        m = m - tf(bolt, Mp)
        hx = hexz(7.3, 0, 0, 0, 4.4, 30).rotate([-90, 0, 0]).translate([x, SLOT + 8 - 3.4, SADDLE_BOLT_S])
        m = m - tf(hx, Mp)
    return m if side > 0 else mirror_x(m)

def rod_saddle_print(side=1):
    """upside down: the s = 9.5 face (top of lip and back block) on the bed."""
    Mp = plate_frame()
    R = Mp[:, :3]; o = Mp[:, 3]
    inv = np.zeros((3, 4)); inv[:, :3] = R.T; inv[:, 3] = -R.T @ o
    m = tf(rod_saddle(side), inv)                                  # -> plate coords (x, t, s)
    m = m.rotate([180, 0, 0]).translate([-(ROD_X if side > 0 else -ROD_X), 0, S_TOP])
    return m

def rod(side=1):
    m = tf(Manifold.cylinder(ROD_L, 5.0, 5.0, 24), rod_frame(B))
    return m if side > 0 else mirror_x(m)

# ------------------------------------------------------------------ PB20 mount on the rod saddles (12/12 pm, user plan)
# Monitor PORTRAIT 210 x 311 x 10 at x -61.5..148.5, bottom edge ground 605; printer S1 left, x -151.5..-68.5, on a shelf at 605.5.
MON_X0, MON_X1 = -61.5, 148.5
MON_S0 = (605.0 - PLATE_Z0) / np.cos(ANG)                 # monitor bottom edge, along the plate
CR_X0, CR_X1, CR_S1 = -63.0, 152.0, 230.0                 # monitor cradle (fits the 256 bed)
VESA_X = (43.5 - 37.5, 43.5 + 37.5)
VESA_S = (165.5 - 37.5, 165.5 + 37.5)                     # VESA centre ground ~752 (spec page, MEASURE)
SPLICE_S = 3.0; SPLICE_X = (-86.0, -42.0)                 # PB18-W washer strip (holes 44 apart) joins shelf + cradle
def ycyl_plate(r, x, s, t0=-30, t1=30, n=32):
    return Manifold.cylinder(t1 - t0, r, r, n).rotate([-90, 0, 0]).translate([x, t0, s])
def monitor_cradle_plate():
    """plate frame (x, t, s). Back plate 6 thick (= stand plate it replaces) + monitor ledge."""
    m = box(CR_X0, 0, 0, CR_X1, PLATE_T, CR_S1)
    m = m + box(MON_X0, -9.5, MON_S0 - 5.3, MON_X1, 0.01, MON_S0)          # ledge the monitor stands on
    m = m - box(-36, -12, MON_S0 - 7, 13, 0.0, MON_S0 + 1)                   # gap for the plugs (ports face down, left)
    holes = [(x, SADDLE_BOLT_S) for x in SADDLE_BOLTS_X] + [(SPLICE_X[1], SPLICE_S)]
    holes += [(x, s) for x in VESA_X for s in VESA_S] + [(0.0, CR_S1 - 8), (100.0, CR_S1 - 8)]   # VESA M4, top L-brackets
    for x, s in holes: m = m - ycyl_plate(2.25, x, s)
    for x in (0.0, 100.0):                                                    # R23 fix: top L-bracket nuts sit in front pockets
        m = m - hexz(7.3, 0, 0, 0, 4.4, 30).rotate([-90, 0, 0]).translate([x, -1.0, CR_S1 - 8])   # t -1..3.4 (monitor side), M4x10 from the back ends flush
    m = m - box(-40, -1, 35, 130, PLATE_T + 1, 108)                           # window behind the monitor (saves ~75 g)
    return m
def monitor_cradle(): return tf(monitor_cradle_plate(), plate_frame())
def monitor_cradle_print():
    """back face (t = 6) on the bed, monitor side up."""
    m = monitor_cradle_plate().rotate([90, 0, 0])      # (x,t,s) -> (x,-s,t)
    m = m.mirror([0, 0, 1]).mirror([1, 0, 0])            # t -> -t (back on bed), keep it a rotation
    return m
SH = (-154.0, -66.0, -197.0, -110.0, 600.5, 605.5)     # printer shelf x0 x1 y0 y1 z0 z1 (ground)
def printer_shelf():
    x0, x1, y0, y1, z0, z1 = SH
    shelf = box(x0, y0, z0, x1, y1, z1)
    tab = box(-155.0, 0, 0, -64.0, PLATE_T, 17.0)          # goes into the left saddle slot
    for x in (-SADDLE_BOLTS_X[0], -SADDLE_BOLTS_X[1], SPLICE_X[0]):
        tab = tab - ycyl_plate(2.25, x, SADDLE_BOLT_S if x != SPLICE_X[0] else SPLICE_S)
    m = shelf + (tf(tab, plate_frame()) ^ box(-200, -300, 0, 0, 0, z1))
    for x in (x0 + 12, x1 - 12):                            # tie / tape holes
        m = m - zcyl(2.25, x, y1 - 10, 590, 610, 24)
    return m
def printer_shelf_print():
    return printer_shelf().rotate([180, 0, 0]).translate([0, 0, SH[5]])   # shelf top on the bed
def washer_strip():
    """PB18-W (60 x 15 x 2.4, holes 44 apart) behind the joint, plate frame t 6..8.4"""
    m = box(-94, PLATE_T, SPLICE_S - 7.5, -34, PLATE_T + 2.4, SPLICE_S + 7.5)
    for x in SPLICE_X: m = m - ycyl_plate(2.25, x, SPLICE_S)
    return tf(m, plate_frame())
