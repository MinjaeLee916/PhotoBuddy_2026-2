"""Step-by-step assembly figures: earlier parts grey, this step's parts in colour.
python3 steps.py upper|lower OUTDIR"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import assembly as A
from splat import render
from PIL import Image, ImageDraw, ImageFont
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
GREY, NEW = '#c9c9c9', ['#d9822b', '#2b7bd9', '#3aa655', '#b04ad1', '#d94a4a', '#1fa3a3']


def get(n):
    d = np.load(f'{A.CACHE}/{n}.npz'); return d['v'][d['f']]


def panel(all_items, steps, k, view, size=(640, 560), context=None):
    prev = [n for s in steps[:k] for n in s[1]]
    if context is not None:
        prev = [n for n in prev if n in context]
    cur = steps[k][1]
    items = []
    for n, T in all_items:
        if n in cur:
            items.append((n, T, NEW[cur.index(n) % len(NEW)] if len(cur) <= len(NEW) else NEW[0]))
        elif n in prev:
            items.append((n, T, GREY))
    title = f'{k + 1}. {steps[k][0]}'
    light = (0.4, -0.5, 0.8) if view[0] >= 0 else (0.3, -0.4, -0.85)    # underside views: light from below
    return render(items, elev=view[0], azim=view[1], size=size, title=title, font=FONT, light=light)


def sheet(imgs, cols, fn):
    w, h = imgs[0].width, imgs[0].height
    rows = (len(imgs) + cols - 1) // cols
    S = Image.new('RGB', (w * cols, h * rows), 'white')
    for i, im in enumerate(imgs):
        S.paste(im, ((i % cols) * w, (i // cols) * h))
    d = ImageDraw.Draw(S)
    for i in range(1, cols):
        d.line([(i * w, 10), (i * w, h * rows - 10)], fill=(225, 225, 225), width=2)
    for j in range(1, rows):
        d.line([(10, j * h), (w * cols - 10, j * h)], fill=(225, 225, 225), width=2)
    S.save(fn)


def upper(out):
    G = A.upper_assembly(get)
    S = A.upper_pose(G, 100)
    it = S['fixed'] + S['moving'] + S['cw']
    cols = [n for n, _ in it if n.startswith('collar')]
    lowc = [c for c in cols if int(c.split('_')[1]) < 100]
    topc = [c for c in cols if c not in lowc]
    bush = [n for n, _ in it if n.startswith('bush')]
    steps = [('베이스 블록 + 봉 2개 + 아래 스토퍼 칼라', ['base', 'rod1', 'rod-1'] + lowc),
             ('캐리지(부시 4개) + 위 스토퍼 칼라', ['carriage'] + bush + topc),
             ('백본 아래·위 결합 → 베이스 소켓', ['bbL', 'bbU']),
             ('랙(끝 턱 포함) → 백본 앞면', ['rack']),
             ('탑 블록 + 도르래 브래킷·도르래', ['top', 'pulley_bracket', 'pulley']),
             ('승강 서보 + 혼 어댑터 + 섹터기어 (q=100)', ['lift_servo', 'lift_adapter', 'gear']),
             ('잠금 서보 + 손가락 어댑터 + 핀 캐리어·핀', ['lock_servo', 'lock_adapter', 'carrier', 'pin']),
             ('헤드: 팬 브래킷·팬 서보·어댑터·요크', ['pan_bracket', 'pan_servo', 'pan_adapter', 'pan_yoke']),
             ('헤드: 틸트 서보·어댑터·카메라 트레이·카메라', ['tilt_servo', 'tilt_adapter', 'tray', 'camera']),
             ('추통(몸통·뚜껑) → 줄 연결', ['cw_body', 'cw_lid'])]
    names = {n for n, _ in it}
    for lab, ns in steps:
        miss = [n for n in ns if n not in names]
        assert not miss, (lab, miss)
    left = names - {n for _, ns in steps for n in ns}
    assert not left, left
    views = [(22, -130)] * 5 + [(15, 25), (35, 125), (18, -125), (12, -145), (20, 60)]
    car = ['carriage'] + bush + ['rack', 'gear', 'lift_servo', 'lift_adapter']
    ctx = [None] * 5 + [['carriage', 'rack'] + bush, car, car + ['lock_servo', 'lock_adapter', 'carrier', 'pin'],
                        ['carriage', 'pan_bracket', 'pan_servo', 'pan_adapter', 'pan_yoke'], None]
    imgs = [panel(it, steps, k, views[k], context=ctx[k]) for k in range(len(steps))]
    sheet(imgs[:4], 2, f'{out}/Steps_Camera_Lift_1.png')
    sheet(imgs[4:7], 3, f'{out}/Steps_Camera_Lift_2.png')
    sheet(imgs[7:], 3, f'{out}/Steps_Camera_Lift_3.png')
    return [s[0] for s in steps]


def lower(out):
    G = A.lower_assembly(get)
    it = G['static'] + [(f'{n}_R', T) for n, T in G['rot_R']] + [(f'{n}_L', T) for n, T in G['rot_L']] + \
        G['caster_swivel'] + G['caster_wheel']
    names = {n for n, _ in it}
    rot = lambda *ns: [f'{n}_{s}' for n in ns for s in ('R', 'L')]
    steps = [('데크 4조각 반겹침 결합 (M4 12개)', ['deck0', 'deck1', 'deck2', 'deck3']),
             ('부싱 블록 4개 + 슬리브 4개 (아래에서 본 모습)', ['blk_in_R', 'blk_in_L', 'blk_out_R', 'blk_out_L',
                                                   'slv_in_R', 'slv_in_L', 'slv_out_R', 'slv_out_L']),
             ('M8 볼트 + 커플러 + 칼라 + 축 튜브', rot('bolt', 'LD07_Coupler_D6_M8Head', 'LD08_Thrust_Collar_2p5', 'LD19_Axle_Tube_35.1')),
             ('허브 + 바퀴, 너트 2개 조임', rot('LD10_Wheel_Hub', 'wheel')),
             ('모터 마운트 + 모터 (D축 → 커플러)', ['mount_R', 'mount_L', 'motor_R', 'motor_L'] + rot('shaft')),
             ('캐스터: 베이스·피벗 튜브·포크·바퀴', ['caster_base', 'fork', 'pivot_tube', 'axle_tube', 'cwheel']),
             ('배터리 트레이·배터리·단자 커버, BTS 판', ['tray', 'battery', 'guard', 'bts_R', 'bts_L'])]
    miss = [n for _, ns in steps for n in ns if n not in names]
    assert not miss, miss
    left = names - {n for _, ns in steps for n in ns}
    assert not left, left
    views = [(40, -120), (-35, -110), (-35, -110), (-30, -120), (-30, -120), (-40, -160), (35, -120)]
    imgs = [panel(it, steps, k, views[k]) for k in range(len(steps))]
    sheet(imgs[:4], 2, f'{out}/Steps_Lower_Drive_1.png')
    sheet(imgs[4:], 3, f'{out}/Steps_Lower_Drive_2.png')
    return [s[0] for s in steps]


if __name__ == '__main__':
    print({'upper': upper, 'lower': lower}[sys.argv[1]](sys.argv[2]))
