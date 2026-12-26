"""Assembly placement, purchased-part proxies and interference / sweep checks."""
import sys, os, numpy as np, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); 
from sdf import *
from mesh import mesh_part
from interfere import overlap
import parts_lower as L
import parts_upper as Uu

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out') + '/cache'


def load(name):
    d = np.load(f'{CACHE}/{name}.npz')
    return d['v'], d['f']


def tri(v, f):
    return v[f]


def xf(T, R=None, t=None, mirror_x=False):
    """Apply p' = R p + t (then optional mirror x) to triangle array."""
    T = T.reshape(-1, 3)
    if R is not None:
        T = T @ np.asarray(R).T
    if t is not None:
        T = T + np.asarray(t)
    if mirror_x:
        T = T * np.array([-1, 1, 1])
    return T.reshape(-1, 3, 3)


def rot_about(T, R, c):
    c = np.asarray(c, float)
    return xf(xf(T, t=-c), R=R, t=c)


def proxy(name, prims, h=0.4, subs=()):
    lo = np.min([p.bbox()[0] for p in prims], 0)
    hi = np.max([p.bbox()[1] for p in prims], 0)
    P = Part(name, lo, hi, h)
    P.add(*prims)
    if subs:
        P.sub(*subs)
    v, f = mesh_part(P)
    return v[f]


# ------------------------------------------------------------------ LOWER
def lower_assembly(get):
    """get(name) -> triangles of a cached printed part. Returns {group: [(label, tris)]}"""
    C, P, ZA = L.C, L.P, L.ZA
    G = {'static': [], 'rot_R': [], 'rot_L': [], 'caster_swivel': [], 'caster_wheel': []}
    deck = [get(f'LD0{i}_Deck_{q}') for i, q in enumerate(('FL', 'FR', 'RL', 'RR'), 1)]
    for i, d in enumerate(deck):
        G['static'].append((f'deck{i}', d))
    mm = get('LD05_Motor_Mount_R')
    G['static'] += [('mount_R', mm), ('mount_L', xf(mm, mirror_x=True))]
    bush = P['axle'] == 'bushing'
    xi = sum(C['block_in']) / 2; xo = sum(C['block_out']) / 2
    blk = get('LD06_Bushing_Block' if bush else 'LD06_Bearing_Block_608')
    statics = [('blk_in', blk), ('blk_out', xf(blk, R=Rz(180), t=(xi + xo, 0, 0)))]   # x' = -x + xi + xo
    if bush:
        sl = get('LD09_Axle_Sleeve_OD18')
        statics += [('slv_in', sl), ('slv_out', xf(sl, R=Rz(180), t=(xi + xo, 0, 0)))]
    for lab, T in statics:
        G['static'] += [(lab + '_R', T), (lab + '_L', xf(T, mirror_x=True))]
    rot = ('LD07_Coupler_D6_M8Head', 'LD08_Thrust_Collar_2p5', 'LD19_Axle_Tube_35.1', 'LD10_Wheel_Hub') if bush else \
          ('LD07_Coupler_D6_M8Head', 'LD08_Race_Collar_2p5', 'LD09_608_Inner_Spacer_21.1', 'LD10_Wheel_Hub')
    for nm in rot:
        T = get(nm)
        G['rot_R'].append((nm, T)); G['rot_L'].append((nm, xf(T, mirror_x=True)))
    G['static'] += [('tray', get('LD15_Battery_Tray_ES7-12')), ('guard', get('LD16_Battery_Terminal_Guard'))]
    bts = get('LD17_BTS7960_Plate')
    G['static'] += [('bts_R', bts), ('bts_L', xf(bts, mirror_x=True))]
    if bush:
        G['static'].append(('caster_base', get('LD11_Caster_Base_Bushing')))
        G['caster_swivel'] += [('fork', get('LD12_Caster_Fork_Bushing')), ('pivot_tube', get('LD18_Caster_Pivot_Tube')),
                               ('axle_tube', get('LD14_Caster_Axle_Tube'))]
        G['caster_wheel'] += [('cwheel', get('LD13_Caster_Wheel_D32_Bushing'))]
    else:
        G['static'].append(('caster_base', get('LD11_Caster_Base')))
        G['caster_swivel'] += [('fork', get('LD12_Caster_Fork'))]
        sp = get('LD14_Caster_Race_Spacer')
        G['caster_swivel'] += [('csp_R', sp), ('csp_L', xf(sp, mirror_x=True, t=(0, 0, 0)))]
        G['caster_wheel'] += [('cwheel', get('LD13_Caster_Wheel_D32_608'))]
    # ---- purchased proxies (right side; mirrored)
    zc = ZA - P['motor_ecc']
    motor = proxy('motor', [cyl(P['motor_d'] / 2, (C['plate'][0] - 70, 0, zc), (C['plate'][0], 0, zc)),
                            cyl(6.0, (C['plate'][0] - 0.01, 0, ZA), (C['plate'][1], 0, ZA))])
    shaft = proxy('shaft', [L.Intersect2(cyl(3.0, (C['plate'][1], 0, ZA), (C['plate'][1] + 15.5, 0, ZA)),
                                         Box((C['plate'][1] - 1, -5, ZA - 5), (C['plate'][1] + 16, 5, ZA + 2.5)))], h=0.15)
    bolt = proxy('bolt', [Hex(13.0, 0, 5.3, R=Ry(90), t=(C['head_under'] - 5.3, 0, ZA)),
                          cyl(3.95, (C['head_under'], 0, ZA), (C['bolt_tip'], 0, ZA)),
                          Hex(13.0, 0, 6.5, R=Ry(90), t=(C['nut_pocket'][0] + 0.2, 0, ZA)),    # captured inner nut
                          Hex(13.0, 0, 6.5, R=Ry(90), t=(C['jam_nut'][0], 0, ZA))], h=0.2)   # jam nut outside hub
    bear = [] if bush else [proxy('608', [cyl(11.0, (a, 0, ZA), (b, 0, ZA))], h=0.2, subs=[cyl(4.0, (a - 1, 0, ZA), (b + 1, 0, ZA))])
            for a, b in (C['bear_in'], C['bear_out'])]
    w0, w1 = C['wheel']
    wheel = proxy('wheel', [cyl(P['wheel_d'] / 2, (w0, 0, ZA), (w1, 0, ZA))], h=0.6,
                  subs=[cyl(P['wheel_bore'] / 2, (w0 - 1, 0, ZA), (w1 + 1, 0, ZA))])
    G['static'] += [('motor_R', motor), ('motor_L', xf(motor, mirror_x=True))]
    if not bush:
        for k, b in enumerate(bear):
            G['static'] += [(f'bear{k}_R', b), (f'bear{k}_L', xf(b, mirror_x=True))]
    for lab, T in (('shaft', shaft), ('bolt', bolt), ('wheel', wheel)):
        G['rot_R'].append((lab, T)); G['rot_L'].append((lab, xf(T, mirror_x=True)))
    Lb, Wb, Hb = P['batt']
    batt = proxy('battery', [Box((-Lb / 2, P['batt_y'] - Wb / 2, L.ZD1 + 3), (Lb / 2, P['batt_y'] + Wb / 2, L.ZD1 + 3 + Hb))], h=0.8)
    G['static'].append(('battery', batt))
    return G


def lower_checks(G, step=30):
    res = []
    stat = G['static']
    # static pairs
    allst = stat + [(f'R:{a}', b) for a, b in G['rot_R']] + [(f'L:{a}', b) for a, b in G['rot_L']] + \
        [(f'C:{a}', b) for a, b in G['caster_swivel'] + G['caster_wheel']]
    for (a, ta), (b, tb) in itertools.combinations(allst, 2):
        v, box = overlap(ta, tb, 0.25)
        if v > 0.5:
            res.append(('static', a, b, round(v, 2), box))
    # wheel-axle rotation vs static
    ZA = L.ZA
    for side in ('R', 'L'):
        for ang in range(0, 360, step):
            R = Rx(ang)
            for a, ta in G['rot_' + side]:
                tr = rot_about(ta, R, (0, 0, ZA))
                for b, tb in stat:
                    v, box = overlap(tr, tb, 0.25)
                    if v > 0.5:
                        res.append((f'rot{side}{ang}', a, b, round(v, 2), box))
    # caster swivel (about vertical pivot)
    cy = L.P['caster_y']
    for ang in range(0, 360, step):
        R = Rz(ang)
        for a, ta in G['caster_swivel'] + G['caster_wheel']:
            tr = rot_about(ta, R, (0, cy, 0))
            for b, tb in stat:
                v, box = overlap(tr, tb, 0.25)
                if v > 0.5:
                    res.append((f'swivel{ang}', a, b, round(v, 2), box))
    return res


# ------------------------------------------------------------------ UPPER
def upper_assembly(get):
    U = Uu.U
    G = {}
    fixed = [('base', get('UM01_Lift_Base_Block')), ('top', get('UM02_Lift_Top_Block')),
             ('bbL', get('UM03_Backbone_Lower')), ('bbU', get('UM04_Backbone_Upper')),
             ('rack', get('UM05_Rack_m2_244_EndStops'))]
    rod = proxy('rod', [Cyl(5.0, 5.0, 505.0)], h=0.25)
    for s in (1, -1):
        fixed.append((f'rod{s}', xf(rod, t=(s * 45, 0, 0))))
    col = get('UM19_Rod_Stop_Collar')
    zb = Uu.zs(0) - 32 - 6 - 14
    zt = Uu.zs(200) + 32 + 6
    for s in (1, -1):
        for z in (zb, zt):
            fixed.append((f'collar{s}_{int(z)}', xf(col, R=Rz(90 if s > 0 else -90), t=(s * 45, 0, z))))
    fixed.append(('pulley', xf(get('UM15_Pulley'), t=Uu.PULLEY_C)))
    fixed.append(('pulley_bracket', get('UM16_Pulley_Bracket')))
    # FFC fixed clip: cable-tied to the right rod stub above the top block, FFC bridges at the front
    # (R22 review P1-02: clips are now part of the checked assembly).
    R_ffc_fix = np.array([[0, 0, -1], [-1, 0, 0], [0, 1, 0]], float)
    fixed.append(('ffc_fixed', xf(get('UM20_FFC_Clip_Fixed'), R=R_ffc_fix, t=(53.0, -12.0, 477.0))))
    G['fixed'] = fixed
    # carriage-frame bodies (rigid with carriage)
    car = [('carriage', get('UM06_Carriage'))]
    bu = get('UM07_Rod_Bushing')
    for s in (1, -1):
        for z in (-32.0, 16.0):
            car.append((f'bush{s}{int(z)}', xf(bu, t=(s * 45, 0, z))))
    car.append(('lift_servo', proxy('svL', Uu.servo_prims(Uu.R_LIFT, Uu.T_LIFT, horn=True), h=0.3)))
    car.append(('lock_servo', proxy('svK', Uu.servo_prims(Uu.R_LOCK, Uu.T_LOCK, horn=True), h=0.3)))
    car.append(('pan_bracket', get('UM12_Pan_Servo_Bracket')))
    car.append(('pan_servo', proxy('svP', Uu.servo_prims(Uu.R_PAN, Uu.T_PAN, horn=False), h=0.3)))
    # FFC moving clip on the outer face of the right side link (x = 58), ties around the link
    R_ffc_mov = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float)
    car.append(('ffc_moving', xf(get('UM21_FFC_Clip_Moving'), R=R_ffc_mov, t=(58.0, -20.0, 0.0))))
    G['carriage'] = car
    G['gear'] = [('gear', get('UM08_Lift_Sector_Gear_m2_r80')),
                 ('lift_adapter', xf(get('UM09_Horn_Adapter'), R=Ry(-90), t=(Uu.GX1 + U['adapter_t'], U['yg'], 0)))]
    G['lock_rot'] = [('lock_adapter', xf(get('UM10_Horn_Adapter_Lock_Finger'), t=(U['lock_x'], Uu.LOCK_SHAFT[1], 12.0)))]
    carrier = get('UM11_Lock_Pin_Carrier')
    pin = proxy('pin', [cyl(3.0, (U['lock_x'], Uu.LOCK_SHAFT[1] + 5.5 + 3.2, Uu.LOCK_PIN_Z), (U['lock_x'], 153.0, Uu.LOCK_PIN_Z))], h=0.2)
    G['lock_lin'] = [('carrier', carrier), ('pin', pin)]
    G['pan'] = [('pan_adapter', xf(get('UM09_Horn_Adapter'), t=(Uu.PAN_XY[0], Uu.PAN_XY[1], 70.0))),
                ('pan_yoke', get('UM13_Pan_Yoke_Tilt_Mount')),
                ('tilt_servo', proxy('svT', Uu.servo_prims(Uu.R_TILT, Uu.T_TILT, horn=True), h=0.3))]
    G['tilt'] = [('tilt_adapter', xf(get('UM09_Horn_Adapter'), R=Ry(-90), t=(18.0, Uu.PAN_XY[1], Uu.TILT_Z))),
                 ('tray', get('UM14_Camera_Tilt_Tray')),
                 ('camera', proxy('cam', [Box((-22.5, Uu.PAN_XY[1] - 7.0, Uu.TILT_Z + 9.5 - 24), (2.5, Uu.PAN_XY[1] - 6.0, Uu.TILT_Z + 9.5)),
                                          Cyl(4.5, 0, 5, R=Rx(90), t=(-10, Uu.PAN_XY[1] - 7.0, Uu.TILT_Z))], h=0.2))]
    cb = get('UM17_CW_Canister_Body'); cl = get('UM18_CW_Canister_Lid')
    G['cw'] = [('cw_body', xf(cb, t=(U['cord_x'], U['cw_y'], 0))), ('cw_lid', xf(cl, t=(U['cord_x'], U['cw_y'], U['cw_h'])))]
    return G


def upper_pose(G, q, pan=0.0, tilt=0.0, lock=True):
    U = Uu.U
    z = Uu.zs(q)
    out = {'fixed': G['fixed']}
    mv = []
    for a, t in G['carriage']:
        mv.append((a, xf(t, t=(0, 0, z))))
    phi = -np.degrees((q - 100) / 80.0)
    for a, t in G['gear']:
        mv.append((a, xf(rot_about(t, Rx(phi), (0, U['yg'], 0)), t=(0, 0, z))))
    la = 90.0 if lock else -90.0
    for a, t in G['lock_rot']:
        mv.append((a, xf(rot_about(t, Rz(la), (U['lock_x'], Uu.LOCK_SHAFT[1], 0)), t=(0, 0, z))))
    dy = 0.0 if lock else -10.7     # 10°->170° scotch-yoke stroke (crank 5.5)
    for a, t in G['lock_lin']:
        mv.append((a, xf(t, t=(0, dy, z))))
    c = (Uu.PAN_XY[0], Uu.PAN_XY[1], 0)
    for a, t in G['pan']:
        mv.append((a, xf(rot_about(t, Rz(pan), c), t=(0, 0, z))))
    for a, t in G['tilt']:
        tt = rot_about(t, Rx(tilt), (0, Uu.PAN_XY[1], Uu.TILT_Z))
        mv.append((a, xf(rot_about(tt, Rz(pan), c), t=(0, 0, z))))
    out['moving'] = mv
    # counterweight: body top at q: (top_z0 - 6 - 18) - q at q=0 ...
    zb0 = U['top_z0'] - 6 - 18 - U['cw_h']
    out['cw'] = [(a, xf(t, t=(0, 0, zb0 - q))) for a, t in G['cw']]
    return out


def upper_checks(G, qs=(0, 50, 100, 150, 200), pans=(0, -45, 45), tilts=(0, -20, 30), h=0.3, verbose=False):
    res = []
    seen = set()
    for q in qs:
        for pan in pans:
            for tilt in tilts:
                for lock in (True, False):
                    if (pan, tilt) != (0, 0) and not lock:
                        continue
                    S = upper_pose(G, q, pan, tilt, lock)
                    groups = [('F', S['fixed']), ('M', S['moving']), ('W', S['cw'])]
                    for (ga, A), (gb, B) in itertools.combinations(groups, 2):
                        for a, ta in A:
                            for b, tb in B:
                                v, box = overlap(ta, tb, h)
                                if v > 0.3:
                                    res.append((q, pan, tilt, lock, a, b, round(v, 2), box))
                    # within moving: different rigid bodies only
                    M = S['moving']
                    rig = {}
                    for a, _ in M:
                        rig[a] = 'car' if a in dict(G['carriage']) else a
                    for (a, ta), (b, tb) in itertools.combinations(M, 2):
                        key = (a, b, q, pan, tilt, lock)
                        pair_skip = {('gear', 'lift_adapter'), ('pan_yoke', 'tilt_servo'), ('tilt_adapter', 'tray'),
                                     ('pan_adapter', 'pan_yoke'),
                                     ('tray', 'camera'), ('tilt_adapter', 'camera'), ('carrier', 'pin')}
                        if (a, b) in pair_skip or (b, a) in pair_skip:
                            continue
                        if a in dict(G['carriage']) and b in dict(G['carriage']):
                            if q != qs[0] or pan or tilt or not lock:
                                continue
                        v, box = overlap(ta, tb, h)
                        if v > 0.3:
                            res.append((q, pan, tilt, lock, a, b, round(v, 2), box))
                    if verbose:
                        print('pose', q, pan, tilt, lock, len(res), flush=True)
    return res
