"""Fastener probe: rebuild every bolt axis from the part definitions and check it in the
assembled pose. For each bolt: core cylinder must clear all printed parts (hole alignment),
an annulus around it shows which parts it clamps and the grip length along the axis."""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sdf import *
from interfere import overlap
import assembly as A, parts_lower as L, parts_upper as Uu

U, P, C = Uu.U, L.P, L.C
ZA, ZD0, ZD1 = L.ZA, L.ZD0, L.ZD1
CORE = {'M3': 1.25, 'M3T': 1.0, 'M4': 1.75, 'M4T': 1.4, 'M5': 2.3, 'M8': 3.7, 'M2T': 0.8}


def bolts_lower():
    B = []
    xi, xo = sum(C['block_in']) / 2, sum(C['block_out']) / 2
    for s in (1, -1):
        for xc in (xi, xo):
            for yy in (-24, 24):
                B.append(('LD06 블록-데크', 'M4', (s * xc, yy, ZD0 - 8), (s * xc, yy, ZD1 + 2)))
        for xx in (64.0, 78.0):
            for yy in (-27, 27):
                B.append(('LD05 마운트-데크', 'M4', (s * xx, yy, ZD0 - 8), (s * xx, yy, ZD1 + 2)))
        for yy in (52.0, 98.0):
            B.append(('LD15 트레이-데크', 'M4', (s * 88.0, yy, ZD0 - 2), (s * 88.0, yy, ZD1 + 8)))
        for dx in (-20, 20):
            B.append(('LD17 BTS판-데크', 'M4', (s * (118 + dx), 205.0, ZD0 - 2), (s * (118 + dx), 205.0, ZD1 + 6)))
    cy = P['caster_y']
    for dx in (-21, 21):
        for dy in (-21, 21):
            B.append(('LD11 캐스터 베이스-데크', 'M4', (dx, cy + dy, ZD0 - 7), (dx, cy + dy, ZD1 + 2)))
    for yy in (-28.0, 22.0, 75.0, 150.0, 175.0):
        B.append(('데크 겹침(가운데 세로)', 'M4', (0.0, yy, ZD0 - 2), (0.0, yy, ZD1 + 2)))
    for xx in (-140.0, -100.0, -40.0, 40.0, 100.0, 140.0):
        B.append(('데크 겹침(가로)', 'M4', (xx, P['seam_y'] + 4, ZD0 - 2), (xx, P['seam_y'] + 4, ZD1 + 2)))
    B.append(('데크 겹침(모서리)', 'M4', (0.0, P['seam_y'] + 4, ZD0 - 2), (0.0, P['seam_y'] + 4, ZD1 + 2)))
    zb0 = ZD0 - 11.0
    B.append(('캐스터 피벗 M8×25', 'M8', (0, cy, ZD0 + 0.2 - 25.0), (0, cy, ZD0 + 0.2)))
    tr, zw = P['caster_trail'], P['caster_wd'] / 2
    B.append(('캐스터 바퀴축 M8×40', 'M8', (-14.5, cy + tr, zw), (25.5, cy + tr, zw)))
    return B


def bolts_upper():
    B = []
    bx0, bx1, by0, by1 = Uu.backbone_outline()
    for zz in Uu.RACK_SCREW_Z:
        B.append(('랙-백본(오른쪽 줄) 탭핑', 'M3T', (28.0, by0 - 12, zz), (28.0, by0 + 5.0, zz)))
    for zz in Uu.RACK_SCREW_L:
        B.append(('랙 끝 턱-백본 탭핑', 'M3T', (-2.0, Uu.LUG_Y[0] - 2, zz), (-2.0, by0 + 5.0, zz)))
    zj = Uu.BB_SPLIT_Z
    for yy in (by0 + 26, by1 - 14):
        for xx in (bx0 - 5, bx1 + 5):
            B.append(('백본 하·상 결합', 'M4', (xx, yy, zj - 16), (xx, yy, zj + 16)))
    for xx in (bx0 + 16, bx1 - 16):
        B.append(('백본 하·상 결합', 'M4', (xx, by1 + 4.5, zj - 16), (xx, by1 + 4.5, zj + 16)))
    for zc, lab in ((U['base_t'] - 4, '베이스'), (U['top_z0'] + 4, '탑')):
        for yy in (by0 + 30, by1 - 12):
            B.append((f'{lab} 블록-백본 가로 탭핑', 'M4T', (bx0 - 6.3, yy, zc), (bx0 + U['bb_wall'] + 8.0, yy, zc)))
            B.append((f'{lab} 블록-백본 가로 탭핑', 'M4T', (bx1 + 6.3, yy, zc), (bx1 - U['bb_wall'] - 8.0, yy, zc)))
    for (z0, z1), lab in (((5.0, U['base_t']), '베이스'), ((U['top_z0'], U['top_z0'] + U['top_t']), '탑')):
        zc = (z0 + z1) / 2
        for s in (1, -1):
            xb = s * 45 - s * 9.5
            B.append((f'{lab} 봉 클램프', 'M3', (xb, -14, zc), (xb, 14, zc)))
    z1 = U['top_z0'] + U['top_t']
    for yy in (Uu.PB_Y0 + 8, Uu.PB_Y1 - 8):
        for dx in (-22, 22):
            B.append(('도르래 브래킷 탭핑', 'M4T', (U['cord_x'] + dx, yy, z1 - 14), (U['cord_x'] + dx, yy, z1 + 8)))
    pc = Uu.PULLEY_C
    B.append(('도르래 축 M5', 'M5', (pc[0] - 16, pc[1], pc[2]), (pc[0] + 16, pc[1], pc[2])))
    for xx in (-64.0, 54.0):
        for yy in (60.0, 120.0):
            B.append(('베이스-기둥(PB00) M5', 'M5', (xx, yy, -6), (xx, yy, U['base_t'] + 2)))
    return B


def bolts_carriage(q=100.0):
    """In carriage frame, then lifted to zs(q). Gear at q=100 has phi=0."""
    B = []
    dz = np.array([0, 0, Uu.zs(q)])

    def add(lab, kind, a, b):
        B.append((lab, kind, tuple(np.asarray(a, float) + dz), tuple(np.asarray(b, float) + dz)))

    def tabs(lab, R, t, z_lo, z_hi):
        for hx in U['sv_tab_holes']:
            for hy in (-U['sv_tab_hole_y'], U['sv_tab_hole_y']):
                p = R @ np.array([hx, hy, 0]) + t
                ax = R @ np.array([0, 0, 1.0])
                add(lab, 'M3', p + ax * z_lo, p + ax * z_hi)
    tz0, tz1 = U['sv_tab_z']
    tabs('승강 서보 귀-캐리지', Uu.R_LIFT, Uu.T_LIFT, tz0 - 8, tz1 + 2)
    tabs('잠금 서보 귀-캐리지', Uu.R_LOCK, Uu.T_LOCK, tz0 - 8, tz1 + 2)
    tabs('팬 서보 귀-팬 브래킷', Uu.R_PAN, Uu.T_PAN, tz0 - 8, tz1 + 2)
    tabs('틸트 서보 귀-요크', Uu.R_TILT, Uu.T_TILT, tz0 - 8, tz1 + 2)
    for xx in (-15, 15):
        for zz in (-20, 20):
            add('팬 브래킷-캐리지 앞보', 'M3', (xx, -52, zz), (xx, -30, zz))
    for k in range(4):
        a = np.radians(45 + 90 * k)
        yy, zz = U['yg'] + U['adapter_pcd'] / 2 * np.cos(a), U['adapter_pcd'] / 2 * np.sin(a)
        add('혼 어댑터-섹터기어', 'M3', (Uu.GX0 - 0.5, yy, zz), (Uu.GX1 + U['adapter_t'], yy, zz))
    z0 = 70.0 + U['adapter_t']
    for k in range(4):
        a = np.radians(45 + 90 * k)
        off = np.array([U['adapter_pcd'] / 2 * np.cos(a), U['adapter_pcd'] / 2 * np.sin(a), 0])
        c = np.array([Uu.PAN_XY[0], Uu.PAN_XY[1], 0]) + off
        add('혼 어댑터-팬 요크', 'M3', c + [0, 0, 70.0], c + [0, 0, z0 + 6.5])
    xa = 18.0 - U['adapter_t']
    for k in range(4):
        a = np.radians(45 + 90 * k)
        yy, zz = Uu.PAN_XY[1] + U['adapter_pcd'] / 2 * np.cos(a), Uu.TILT_Z + U['adapter_pcd'] / 2 * np.sin(a)
        add('혼 어댑터-카메라 트레이', 'M3', (xa - 4.5, yy, zz), (18.0, yy, zz))
    ztop = Uu.TILT_Z + Uu.CAM['lens_from_top']
    for hx in (-Uu.CAM['hole_dx'] / 2, Uu.CAM['hole_dx'] / 2):
        for hz in (ztop - Uu.CAM['hole_top'], ztop - Uu.CAM['hole_top'] - Uu.CAM['hole_dy']):
            add('카메라 보드 M2 탭핑', 'M2T', (-10 + hx, Uu.PAN_XY[1] - 8, hz), (-10 + hx, Uu.PAN_XY[1] - 2, hz))
    return B


def tube(a, b, r):
    return cyl(r, a, b)


def probe(bolts, parts, purchased=()):
    out = []
    for lab, kind, a, b in bolts:
        a, b = np.asarray(a, float), np.asarray(b, float)
        r = CORE[kind]
        core = A.proxy('core', [tube(a, b, r)], h=0.2)
        ring = A.proxy('ring', [tube(a, b, r + 2.6)], h=0.25, subs=[tube(a - (b - a) * 0.01, b + (b - a) * 0.01, r + 0.6)])
        ax = (b - a) / np.linalg.norm(b - a)
        hits, eng = [], []
        for nm, T in parts:
            lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
            if np.any(np.minimum(a, b) - r - 3 > hi) or np.any(np.maximum(a, b) + r + 3 < lo):
                continue
            v, box = overlap(core, T, 0.2)
            if v > 0.5 and nm not in purchased:
                hits.append((nm, round(v, 1)))
            w, box2 = overlap(ring, T, 0.25)
            if w > 2:
                bx = np.asarray(box2, float).reshape(2, 3)
                s0, s1 = sorted(((bx[0] - a) @ ax, (bx[1] - a) @ ax))
                eng.append((nm, round(s0, 1), round(s1, 1)))
        grip = (min(e[1] for e in eng), max(e[2] for e in eng)) if eng else None
        out.append(dict(label=lab, kind=kind, a=a.round(1).tolist(), b=b.round(1).tolist(), hits=hits,
                        parts=[e[0] for e in eng], grip=None if grip is None else round(grip[1] - grip[0], 1)))
    return out


if __name__ == '__main__':
    def get(n):
        d = np.load(f'{A.CACHE}/{n}.npz'); return d['v'][d['f']]
    GL = A.lower_assembly(get)
    lower_parts = GL['static'] + GL['rot_R'] + GL['caster_swivel'] + GL['caster_wheel']
    lower_parts += [(f'L:{n}', T) for n, T in GL['rot_L']]
    GU = A.upper_assembly(get)
    S = A.upper_pose(GU, 100)
    upper_parts = S['fixed'] + S['moving'] + S['cw']
    purchased = {'motor_R', 'motor_L', 'battery', 'shaft', 'bolt', 'wheel', 'L:shaft', 'L:bolt', 'L:wheel',
                 'rod1', 'rod-1', 'lift_servo', 'lock_servo', 'pan_servo', 'tilt_servo', 'camera', 'pin'}
    res = probe(bolts_lower(), lower_parts, purchased) + probe(bolts_upper() + bolts_carriage(), upper_parts, purchased)
    json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out') + '/fasteners.json', 'w'), ensure_ascii=False, indent=1)
    bad = [r for r in res if r['hits'] or len(r['parts']) < 2]
    print('bolts', len(res), 'problems', len(bad))
    for r in bad:
        print(r['label'], r['kind'], r['a'], '->', r['b'], 'HITS', r['hits'], 'parts', r['parts'])


HEAD_R = {'M3': 3.0, 'M3T': 3.0, 'M4': 3.8, 'M4T': 3.8, 'M5': 4.6, 'M8': 7.0, 'M2T': 2.2}


def access(bolts, parts, purchased=(), L=14.0):
    """Head/nut room beyond each end of the bolt: a cylinder of head radius, length L, must be free
    of printed solid on at least the head side (end a or b) and, for through bolts, on both."""
    out = []
    for lab, kind, a, b in bolts:
        a, b = np.asarray(a, float), np.asarray(b, float)
        ax = (b - a) / np.linalg.norm(b - a)
        r = HEAD_R[kind]
        res = {}
        for end, p0, d in (('a', a, -ax), ('b', b, ax)):
            cyl_ = A.proxy('acc', [tube(p0 + d * 0.6, p0 + d * L, r)], h=0.25)
            hit = []
            for nm, T in parts:
                if nm in purchased:
                    continue
                lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
                q0, q1 = np.minimum(p0, p0 + d * L) - r, np.maximum(p0, p0 + d * L) + r
                if np.any(q0 > hi) or np.any(q1 < lo):
                    continue
                v, _ = overlap(cyl_, T, 0.25)
                if v > 1.0:
                    hit.append((nm, round(v, 1)))
            res[end] = hit
        out.append(dict(label=lab, kind=kind, a=a.round(1).tolist(), b=b.round(1).tolist(), end_a=res['a'], end_b=res['b']))
    return out
