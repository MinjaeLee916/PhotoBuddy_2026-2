"""Print orientation, plate packing (Bambu Lab P1S) and file export."""
import sys, os, json, numpy as np, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdf import Rx, Ry, Rz
from mesh import write_stl, write_3mf, check, quantize_clean

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out') + '/cache'
PKG = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
I = np.eye(3)
MX = np.diag([-1.0, 1, 1])

# name -> list of (export_name, pre-transform (mirror), print rotation, qty, note)
PRINT = {
    # ---------------- lower drive
    'LD01_Deck_FL': [('LD01_Deck_FL', I, I, 1, 'support: build plate only (lap ledge)')],
    'LD02_Deck_FR': [('LD02_Deck_FR', I, I, 1, 'support: build plate only (lap ledge)')],
    'LD03_Deck_RL': [('LD03_Deck_RL', I, I, 1, 'support: build plate only (lap ledge)')],
    'LD04_Deck_RR': [('LD04_Deck_RR', I, I, 1, 'support: build plate only (lap ledge)')],
    'LD05_Motor_Mount_R': [('LD05_Motor_Mount_R', I, Ry(90), 1, 'face plate down'),
                           ('LD05_Motor_Mount_L', MX, Ry(-90), 1, 'mirror of R, face plate down')],
    'LD06_Bearing_Block_608': [('LD06_Bearing_Block_608', I, Ry(-90), 4, 'lip face down; same part for inner/outer (turn 180)')],
    'LD07_Coupler_D6_M8Head': [('LD07_Coupler_D6_M8Head', I, Ry(-90), 2, 'D-bore end down, 100% infill')],
    'LD08_Race_Collar_2p5': [('LD08_Race_Collar_2p5', I, Ry(90), 4, '100% infill; 2 for axles, 2 stacked under caster pivot head')],
    # ---- R22 bushing variant
    'LD06_Bushing_Block': [('LD06_Bushing_Block', I, Ry(90), 4, 'plain face down, counterbore up; same part for inner/outer (turn 180)')],
    'LD08_Thrust_Collar_2p5': [('LD08_Thrust_Collar_2p5', I, Ry(90), 2, '100% infill')],
    'LD09_Axle_Sleeve_OD18': [('LD09_Axle_Sleeve_OD18', I, Ry(-90), 4, 'flange down, 100% infill, 0.12 layer')],
    'LD11_Caster_Base_Bushing': [('LD11_Caster_Base_Bushing', I, Rx(180), 1, 'flange down')],
    'LD12_Caster_Fork_Bushing': [('LD12_Caster_Fork_Bushing', I, Rx(180), 1, 'crown down')],
    'LD13_Caster_Wheel_D32_Bushing': [('LD13_Caster_Wheel_D32_Bushing', I, Ry(90), 1, '60% infill')],
    'LD14_Caster_Axle_Tube': [('LD14_Caster_Axle_Tube', I, Ry(90), 1, '100% infill')],
    'LD18_Caster_Pivot_Tube': [('LD18_Caster_Pivot_Tube', I, I, 1, '100% infill')],
    'LD19_Axle_Tube_35.1': [('LD19_Axle_Tube_35.1', I, Ry(90), 2, 'standing, 100% infill, 0.12 layer')],
    'QC-L1_Bushing_Fit_Coupon': [('QC-L1_Bushing_Fit_Coupon', I, I, 1, 'print FIRST')],
    'QC-L1b_Test_Sleeve_OD18': [('QC-L1b_Test_Sleeve_OD18', I, I, 1, 'print FIRST, 100% infill')],
    'QC-L1c_Test_Tube_OD12': [('QC-L1c_Test_Tube_OD12', I, I, 1, 'print FIRST, 100% infill')],
    'LD09_608_Inner_Spacer_21.1': [('LD09_608_Inner_Spacer_21.1', I, Ry(90), 2, '100% infill')],
    'LD10_Wheel_Hub': [('LD10_Wheel_Hub', I, Ry(90), 2, 'nut end down; tree support under flange')],
    'LD11_Caster_Base': [('LD11_Caster_Base', I, Rx(180), 1, 'flange down')],
    'LD12_Caster_Fork': [('LD12_Caster_Fork', I, Rx(180), 1, 'crown down')],
    'LD13_Caster_Wheel_D32_608': [('LD13_Caster_Wheel_D32_608', I, Ry(90), 1, '')],
    'LD14_Caster_Race_Spacer': [('LD14_Caster_Race_Spacer', I, Ry(90), 2, '100% infill')],
    'LD15_Battery_Tray_ES7-12': [('LD15_Battery_Tray_ES7-12', I, I, 1, '')],
    'LD16_Battery_Terminal_Guard': [('LD16_Battery_Terminal_Guard', I, Rx(180), 1, 'top face down')],
    'LD17_BTS7960_Plate': [('LD17_BTS7960_Plate_R', I, I, 1, ''), ('LD17_BTS7960_Plate_L', MX, I, 1, '')],
    'QC-L1_608ZZ_Pocket_Coupon': [('QC-L1_608ZZ_Pocket_Coupon', I, I, 1, 'print FIRST')],
    'QC-L2_M8Hex_D6_Coupon': [('QC-L2_M8Hex_D6_Coupon', I, I, 1, 'print FIRST')],
    'QC-L3_Motor_Face_Template': [('QC-L3_Motor_Face_Template', I, I, 1, 'print FIRST')],
    # ---------------- camera lift
    'UM01_Lift_Base_Block': [('UM01_Lift_Base_Block', I, I, 1, '')],
    'UM02_Lift_Top_Block': [('UM02_Lift_Top_Block', I, Rx(180), 1, 'top face down (socket up)')],
    'UM03_Backbone_Lower': [('UM03_Backbone_Lower', I, Rx(180), 1, 'joint flanges down, stands 216 mm')],
    'UM04_Backbone_Upper': [('UM04_Backbone_Upper', I, I, 1, 'joint flanges down, stands 191 mm')],
    'UM05_Rack_m2_244_EndStops': [('UM05_Rack_m2_244_EndStops', I, Ry(-90), 1, 'side down: tooth profile in XY; 0.12-0.16 layer')],
    'UM06_Carriage': [('UM06_Carriage', I, I, 1, 'tree support (lock plate / rear bar)')],
    'UM07_Rod_Bushing': [('UM07_Rod_Bushing', I, I, 4, 'bore from QC-U1')],
    'UM08_Lift_Sector_Gear_m2_r80': [('UM08_Lift_Sector_Gear_m2_r80', I, Ry(90), 1, 'flat; 0.12-0.16 layer, 5 walls')],
    'UM09_Horn_Adapter': [('UM09_Horn_Adapter', I, I, 3, 'lift / pan / tilt')],
    'UM10_Horn_Adapter_Lock_Finger': [('UM10_Horn_Adapter_Lock_Finger', I, I, 1, '100% infill')],
    'UM11_Lock_Pin_Carrier': [('UM11_Lock_Pin_Carrier', I, I, 1, '100% infill')],
    'UM12_Pan_Servo_Bracket': [('UM12_Pan_Servo_Bracket', I, Rx(-90), 1, 'back plate down')],
    'UM13_Pan_Yoke_Tilt_Mount': [('UM13_Pan_Yoke_Tilt_Mount', I, I, 1, '')],
    'UM14_Camera_Tilt_Tray': [('UM14_Camera_Tilt_Tray', I, Ry(90), 1, 'flange down')],
    'UM15_Pulley': [('UM15_Pulley', I, Ry(90), 1, '')],
    'UM16_Pulley_Bracket': [('UM16_Pulley_Bracket', I, I, 1, '')],
    'UM17_CW_Canister_Body': [('UM17_CW_Canister_Body', I, I, 1, '')],
    'UM18_CW_Canister_Lid': [('UM18_CW_Canister_Lid', I, I, 1, '')],
    'UM19_Rod_Stop_Collar': [('UM19_Rod_Stop_Collar', I, I, 4, '')],
    'UM20_FFC_Clip_Fixed': [('UM20_FFC_Clip_Fixed', I, I, 1, 'flat, no support')],
    'UM21_FFC_Clip_Moving': [('UM21_FFC_Clip_Moving', I, I, 1, 'flat, no support')],
    'QC-U1_Rod_Bushing_Coupon': [('QC-U1_Rod_Bushing_Coupon', I, I, 1, 'print FIRST')],
    'QC-U2_MG996R_Fit_Coupon': [('QC-U2_MG996R_Fit_Coupon', I, I, 1, 'print FIRST')],
    'QC-U4_Cam3_Hole_Coupon': [('QC-U4_Cam3_Hole_Coupon', I, I, 1, 'print FIRST')],
}

BED = (230.0, 246.0)   # P1S 256x256: x starts at 21 to stay clear of the front-left cutter zone (18x28)
GAP = 8.0              # includes 3 mm brim per side


def oriented(src, pre, rot):
    d = np.load(f'{CACHE}/{src}.npz')
    v, f = d['v'] @ pre.T, d['f']
    if np.linalg.det(pre) < 0:
        f = f[:, ::-1]
    v = v @ np.asarray(rot).T
    v = v - np.array([(v[:, 0].min() + v[:, 0].max()) / 2, (v[:, 1].min() + v[:, 1].max()) / 2, v[:, 2].min()])
    return v, f


def pack(items):
    """items: list of (name, v, f). Shelf packing into P1S plates. Returns list of plates."""
    items = sorted(items, key=lambda it: -(it[1][:, 1].max() - it[1][:, 1].min()))
    plates, cur, x, y, shelf_h = [], [], 0.0, 0.0, 0.0
    for name, v, f in items:
        w = v[:, 0].max() - v[:, 0].min(); h = v[:, 1].max() - v[:, 1].min()
        if w > BED[0] or h > BED[1]:
            # try 90 deg
            v = v @ Rz(90).T; w, h = h, w
            assert w <= BED[0] and h <= BED[1], name
        if x + w > BED[0]:
            x, y, shelf_h = 0.0, y + shelf_h + GAP, 0.0
        if y + h > BED[1]:
            plates.append(cur); cur, x, y, shelf_h = [], 0.0, 0.0, 0.0
        off = np.array([x - v[:, 0].min() + 21, y - v[:, 1].min() + 5, 0])
        cur.append((name, v + off, f))
        x += w + GAP; shelf_h = max(shelf_h, h)
    if cur:
        plates.append(cur)
    return plates


GENERATED = ('Lower_Drive/STL', 'Lower_Drive/P1S_Plates', 'Camera_Lift/STL', 'Camera_Lift/P1S_Plates')


def _clear_generated():
    """Delete only the folders this script writes. Never the package root: Source/,
    out/cache, Manual/, Budget/, README stay (R22 review P0-01)."""
    root = os.path.realpath(PKG)
    src = os.path.realpath(os.path.dirname(os.path.abspath(__file__)))
    for rel in GENERATED:
        d = os.path.realpath(os.path.join(root, rel))
        assert d.startswith(root + os.sep) and not src.startswith(d) and d != src, d
        if os.path.isdir(d):
            shutil.rmtree(d)


def _missing_cache(groups):
    need = {src for members in groups.values() for src in members}
    return sorted(n for n in need if not os.path.exists(f'{CACHE}/{n}.npz'))


def export(groups):
    missing = _missing_cache(groups)
    if missing:
        raise SystemExit('캐시 없음 — 먼저 전체 빌드: python3 build.py parts_lower && python3 build.py parts_upper\n'
                         '(없는 부품 ' + str(len(missing)) + '개: ' + ', '.join(missing[:8]) + ' ...)')
    _clear_generated()
    manifest = {}
    for gname, members in groups.items():
        items = []
        for src in members:
            for exp, pre, rot, qty, note in PRINT[src]:
                v, f = quantize_clean(*oriented(src, pre, rot))
                c = check(v, f)
                assert c['boundary'] == 0 and c['nonmanifold'] == 0 and c['shells'] == 1, (exp, c)
                sub = 'Lower_Drive' if exp.startswith(('LD', 'QC-L')) else 'Camera_Lift'
                os.makedirs(f'{PKG}/{sub}/STL', exist_ok=True)
                write_stl(f'{PKG}/{sub}/STL/{exp}.stl', v, f, exp)
                size = (v.max(0) - v.min(0)).round(1).tolist()
                manifest[exp] = dict(qty=qty, size_mm=size, note=note, tris=int(len(f)),
                                     volume_cm3=c['volume_cm3'], group=gname)
                for k in range(qty):
                    items.append((exp if qty == 1 else f'{exp}_{k + 1}', v, f))
        plates = pack(items)
        sub = 'Lower_Drive' if gname.startswith('L') else 'Camera_Lift'
        os.makedirs(f'{PKG}/{sub}/P1S_Plates', exist_ok=True)
        for k, pl in enumerate(plates, 1):
            fn = f'{PKG}/{sub}/P1S_Plates/{gname}_{k}.3mf'
            write_3mf(fn, [(n, v, f, None) for n, v, f in pl], title=f'{gname}_{k}')
            allv = np.vstack([v for _, v, _ in pl])
            manifest.setdefault('_plates', {})[f'{gname}_{k}'] = dict(
                parts=[n for n, _, _ in pl], extent_mm=(allv.max(0) - allv.min(0)).round(1).tolist())
    json.dump(manifest, open(f'{PKG}/manifest.json', 'w'), indent=1, ensure_ascii=False)
    return manifest


GROUPS = {
    'L0_Coupons': ['QC-L1_Bushing_Fit_Coupon', 'QC-L1b_Test_Sleeve_OD18', 'QC-L1c_Test_Tube_OD12',
                   'QC-L2_M8Hex_D6_Coupon', 'QC-L3_Motor_Face_Template'],
    'L1_Deck_FL': ['LD01_Deck_FL'], 'L2_Deck_FR': ['LD02_Deck_FR'], 'L3_Deck_RL': ['LD03_Deck_RL'], 'L4_Deck_RR': ['LD04_Deck_RR'],
    'L5_Drive': ['LD05_Motor_Mount_R', 'LD06_Bushing_Block', 'LD07_Coupler_D6_M8Head', 'LD08_Thrust_Collar_2p5',
                 'LD09_Axle_Sleeve_OD18', 'LD19_Axle_Tube_35.1', 'LD10_Wheel_Hub'],
    'L6_Caster_Battery': ['LD11_Caster_Base_Bushing', 'LD12_Caster_Fork_Bushing', 'LD13_Caster_Wheel_D32_Bushing',
                          'LD14_Caster_Axle_Tube', 'LD18_Caster_Pivot_Tube',
                          'LD15_Battery_Tray_ES7-12', 'LD16_Battery_Terminal_Guard', 'LD17_BTS7960_Plate'],
    'U0_Coupons': ['QC-U1_Rod_Bushing_Coupon', 'QC-U2_MG996R_Fit_Coupon', 'QC-U4_Cam3_Hole_Coupon', 'UM09_Horn_Adapter'],
    'U1_Base': ['UM01_Lift_Base_Block'], 'U2_Top': ['UM02_Lift_Top_Block', 'UM16_Pulley_Bracket'],
    'U3_Backbone_Lower': ['UM03_Backbone_Lower'], 'U4_Backbone_Upper': ['UM04_Backbone_Upper'],
    'U5_Rack_Gear': ['UM05_Rack_m2_244_EndStops', 'UM08_Lift_Sector_Gear_m2_r80'],
    'U6_Carriage': ['UM06_Carriage', 'UM07_Rod_Bushing', 'UM10_Horn_Adapter_Lock_Finger', 'UM11_Lock_Pin_Carrier'],
    'U7_Head': ['UM12_Pan_Servo_Bracket', 'UM13_Pan_Yoke_Tilt_Mount', 'UM14_Camera_Tilt_Tray'],
    'U8_Counterweight_Misc': ['UM15_Pulley', 'UM17_CW_Canister_Body', 'UM18_CW_Canister_Lid', 'UM19_Rod_Stop_Collar',
                              'UM20_FFC_Clip_Fixed', 'UM21_FFC_Clip_Moving'],
}

if __name__ == '__main__':
    m = export(GROUPS)
    for k, v in m['_plates'].items():
        print(k, v['extent_mm'], len(v['parts']))
