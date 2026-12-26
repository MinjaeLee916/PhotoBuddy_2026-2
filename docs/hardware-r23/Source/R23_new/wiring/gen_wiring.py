#!/usr/bin/env python3
"""PhotoBuddy R22 상세 결선도 (2026-12-12) 생성기.
python3 gen_wiring.py <출력폴더>  →  HTML 페이지 + 배선표 CSV 2개
"""
import csv, html, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wires import W, REMOVED

OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
os.makedirs(OUT, exist_ok=True)
E = html.escape

# ---------------------------------------------------------------- CSV
HDR = ['선로ID', '구분', '시작단자', '끝단자', '종류', '선굵기_AWG', '추정길이_mm', '경로(층)', '끝단 처리',
       '12/12_상태', '12/12_비고', '실측길이_mm', '승인상태']
with open(os.path.join(OUT, 'PhotoBuddy_Wire_List_R22_2026-12-12.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(HDR)
    for r in W:
        w.writerow(list(r[:6]) + [r[6] or ''] + list(r[7:11]) + ['', '미승인'])
with open(os.path.join(OUT, 'PhotoBuddy_Wire_List_R22_2026-12-12_removed.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(['선로ID', '시작단자', '끝단자', '삭제·변경일', '사유'])
    for r in REMOVED: w.writerow(r)

n_all = len(W)
n_new = sum(1 for r in W if r[9] == '신규')
n_chg = sum(1 for r in W if r[9] in ('변경', '경로 변경'))
n_rm = sum(1 for r in REMOVED if r[3] == '12/12')

# ---------------------------------------------------------------- SVG helpers
def T(x, y, s, cls='t', a='start'):
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{a}">{E(s)}</text>'
def BOX(x, y, w, h, title, sub='', cls='bx', tcls='tb'):
    o = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" class="{cls}"/>'
    if sub:
        o += T(x + 8, y + h / 2 - 3, title, tcls) + T(x + 8, y + h / 2 + 13, sub, 'ts')
    else:
        o += T(x + 8, y + h / 2 + 4, title, tcls)
    return o
def PL(pts, cls):
    return '<polyline points="' + ' '.join(f'{a:.1f},{b:.1f}' for a, b in pts) + f'" class="{cls}"/>'
def DOT(x, y, cls='dot'):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" class="{cls}"/>'
def svg(vb_w, vb_h, label, body):
    return (f'<svg viewBox="0 0 {vb_w} {vb_h}" role="img" aria-label="{E(label)}">'
            '<defs><marker id="ar" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto">'
            '<path d="M0,0 L8,4 L0,8 z" fill="currentColor"/></marker></defs>' + body + '</svg>')

# ---------------------------------------------------------------- Fig 1: power tree
def fig_power():
    o = []
    # battery, fuse, switch
    o.append(BOX(16, 228, 124, 70, '배터리 ES7-12', '12V 7Ah · 1층'))
    o.append(BOX(170, 238, 84, 50, 'F0 퓨즈', '10A · 1층'))
    o.append(BOX(282, 238, 84, 50, 'S0 스위치', '뒷벽 z280'))
    o.append(PL([(140, 252), (170, 252)], 'w12')); o.append(T(155, 246, 'P00', 'tid', 'middle'))
    o.append(PL([(254, 262), (282, 262)], 'w12')); o.append(T(268, 256, 'P01', 'tid', 'middle'))
    o.append(PL([(366, 262), (374, 262), (374, 14), (424, 14), (424, 30)], 'w12')); o.append(T(368, 130, 'P02', 'tid', 'end'))
    # GND return from battery
    o.append(PL([(50, 298), (50, 548), (392, 548), (392, 540)], 'wg')); o.append(T(200, 542, 'P03  BAT − → T−  (16AWG)', 'tid', 'middle'))
    # busbars (T− left, T+ right)
    o.append('<rect x="385" y="30" width="14" height="510" rx="3" class="bus-g"/>')
    o.append('<rect x="417" y="30" width="14" height="510" rx="3" class="bus-r"/>')
    o.append(T(392, 24, 'T−', 'tb', 'middle')); o.append(T(436, 24, 'T+ 12V 단자대 (2층 전원판)', 'tb', 'start'))
    rows = [  # y, title, sub, ids
        (34, 'D1  EK366', '12V → 5V 5A', 'P21-1 / N01'),
        (114, 'D2  EK366', '12V → 5V 5A', 'P21-2 / N02'),
        (194, 'D4A  XL4015 #1', '12V → 5.0~6.0V', 'P24-1 / N04A'),
        (274, 'D4B  XL4015 #2', '12V → 5.0~6.0V', 'P24-2 / N04B'),
        (374, 'BTS-L  IBT_2', '왼쪽 모터 드라이버 · 1층', 'P22-1 / N1L'),
        (454, 'BTS-R  IBT_2', '오른쪽 모터 드라이버 · 1층', 'P22-2 / N1R'),
    ]
    for y, t1, t2, ids in rows:
        cls = 'bx hot' if t1.startswith('D4') else 'bx'
        o.append(BOX(478, y, 160, 54, t1, t2, cls))
        o.append(PL([(431, y + 20), (478, y + 20)], 'w12'))
        o.append(T(454, y + 14, ids.split(' / ')[0], 'tid', 'middle'))
        o.append(T(454, y + 44, '− → T−', 'tid', 'middle'))
    # D1 outputs
    o.append(PL([(638, 50), (692, 50), (692, 31), (716, 31)], 'w5')); o.append(BOX(716, 16, 264, 30, 'Raspberry Pi 4  USB-C 5V 3A', '', 'bx', 'tl'))
    o.append(PL([(692, 50), (692, 71), (716, 71)], 'w5')); o.append(BOX(716, 56, 264, 30, 'BTS-L · BTS-R  VCC (로직 5V)', '', 'bx', 'tl'))
    o.append(T(704, 25, 'P31', 'tid', 'middle')); o.append(T(704, 87, 'P36', 'tid', 'middle')); o.append(DOT(692, 50))
    # D2
    o.append(PL([(638, 140), (716, 140)], 'w5')); o.append(BOX(716, 124, 264, 32, '모니터 USB-C 전원 5V 3A', '', 'bx', 'tl'))
    o.append(T(676, 134, 'P32', 'tid', 'middle'))
    # D4A / D4B -> TS -> servos
    for y, ts, ids, sv in ((194, 'TS-A', 'P34A', ('승강 서보  GPIO13', '잠금 서보  GPIO14')),
                           (274, 'TS-B', 'P34B', ('팬 서보  GPIO26', '틸트 서보  GPIO27'))):
        o.append(PL([(638, y + 27), (680, y + 27)], 'w5')); o.append(T(659, y + 21, ids, 'tid', 'middle'))
        o.append(BOX(680, y + 2, 96, 50, ts + ' 3층', '+ 콘덴서', 'bx hot'))
        o.append(PL([(776, y + 14), (790, y + 14), (790, y + 12), (804, y + 12)], 'w5'))
        o.append(PL([(790, y + 14), (790, y + 40), (804, y + 40)], 'w5')); o.append(DOT(790, y + 14))
        o.append(BOX(804, y - 1, 176, 26, sv[0], '', 'bx', 'tl'))
        o.append(BOX(804, y + 28, 176, 26, sv[1], '', 'bx', 'tl'))
    # ESP32 GND common
    o.append(BOX(680, 344, 96, 30, 'ESP32 GND', '', 'bx', 'tl'))
    o.append(PL([(728, 344), (728, 326)], 'wg dash')); o.append(T(788, 356, 'C04 → TS-A−,  C04J: TS-A− ↔ TS-B−', 'tid'))
    o.append(T(788, 372, '서보 GND와 ESP32 GND를 한 점에', 'ts'))
    # BTS outputs to motors
    for y, m, ids in ((374, '모터 L  (GDM-ED37)', 'M0L'), (454, '모터 R  (GDM-ED37)', 'M0R')):
        o.append(PL([(638, y + 27), (804, y + 27)], 'w12m')); o.append(T(720, y + 21, ids + '  M+ / M−', 'tid', 'middle'))
        o.append(BOX(804, y + 12, 176, 30, m, '', 'bx', 'tl'))
    o.append(T(980, 552, '인화기 S1은 자체 배터리 + Pi USB(U04). 12V·5V 선을 직접 연결하지 않음', 'ts', 'end'))
    return svg(1000, 560, '전원 계통: 배터리 12V가 퓨즈 F0와 스위치 S0를 거쳐 2층 전원판 단자대 T로 가고, 거기서 5V 컨버터 2개(Pi·BTS 로직, 모니터), 서보용 XL4015 2개(승강·잠금, 팬·틸트), 모터 드라이버 2개로 나뉩니다', ''.join(o))

# ---------------------------------------------------------------- Fig 2: signals
def fig_signal():
    o = []
    # Pi
    o.append('<rect x="20" y="40" width="320" height="170" rx="6" class="bx"/>')
    o.append(T(32, 64, 'Raspberry Pi 4', 'tb')); o.append(T(32, 82, '3층 오른벽 (z 1068~1240)', 'ts'))
    o.append(T(32, 104, '전원: USB-C ← D1 5V (P31)', 'ts'))
    ports = [(55, 'HDMI0', 'U02', 'wu'), (115, 'USB-A', 'U03', 'wu'), (200, 'USB-A', 'U04', 'wu'), (290, 'CSI', 'F01', 'wf')]
    for x, nm, wid, c in ports:
        o.append(f'<rect x="{x-20}" y="190" width="40" height="20" rx="3" class="port"/>'); o.append(T(x, 204, nm, 'tp', 'middle'))
        o.append(PL([(x, 210), (x, 300)], c)); o.append(T(x + 6, 258, wid, 'tid'))
    # peripherals
    o.append('<rect x="20" y="300" width="140" height="110" rx="6" class="bx"/>')
    o.append(T(30, 322, '모니터 Z14LITEPRO', 'tb')); o.append(T(30, 340, '세로, 2층 스탠드', 'ts'))
    o.append(T(30, 358, 'mini-HDMI ← U02', 'ts')); o.append(T(30, 376, 'USB-C 터치 ← U03', 'ts'))
    o.append(T(30, 394, 'USB-C 전원 ← D2', 'ts'))
    o.append('<rect x="166" y="300" width="88" height="110" rx="6" class="bx"/>')
    o.append(T(174, 322, '인화기 S1', 'tb')); o.append(T(174, 340, 'USB-C', 'ts')); o.append(T(174, 358, '자체 배터리', 'ts')); o.append(T(174, 376, 'USB 인쇄', 'ts')); o.append(T(174, 394, '미확인', 'ts'))
    o.append('<rect x="260" y="300" width="80" height="110" rx="6" class="bx"/>')
    o.append(T(268, 322, '카메라', 'tb')); o.append(T(268, 340, 'Module 3', 'ts')); o.append(T(268, 358, '60cm FFC', 'ts')); o.append(T(268, 376, '헤드(가동)', 'ts'))
    # Pi -> ESP32 USB
    o.append(PL([(340, 100), (400, 100)], 'wu')); o.append(T(370, 94, 'U01', 'tid', 'middle'))
    # ESP32
    o.append('<rect x="400" y="40" width="170" height="340" rx="6" class="bx"/>')
    o.append(T(410, 64, 'ESP32 DevKitC', 'tb')); o.append(T(410, 82, '3층 오른벽, Pi 아래', 'ts'))
    o.append(T(410, 100, '← USB (U01)', 'ts'))
    pins = [(130, 'GPIO13'), (160, 'GPIO14'), (190, 'GPIO26'), (220, 'GPIO27'), (242, 'GND'),
            (285, 'GPIO17'), (301, 'GPIO16'), (317, 'GPIO21'), (345, 'GPIO19'), (361, 'GPIO18')]
    for y, nm in pins:
        o.append(f'<rect x="556" y="{y-6}" width="14" height="12" rx="2" class="pin"/>'); o.append(T(550, y + 4, nm, 'tp', 'end'))
    o.append(T(410, 140, '빈 핀:', 'ts')); o.append(T(410, 156, '23 · 25 · 32 · 33', 'ts'))
    o.append(T(410, 290, '10kΩ → GND', 'ts')); o.append(T(410, 306, '(RD16~RD21)', 'ts')); o.append(T(410, 322, '16·17·18·19·21', 'ts'))
    # servos
    sv = [(130, '승강 CH1', 'S1S'), (160, '잠금 CH2', 'S2S'), (190, '팬 CH3', 'S3S'), (220, '틸트 CH4', 'S4S')]
    for y, nm, wid in sv:
        o.append(PL([(570, y), (700, y)], 'ws')); o.append(T(635, y - 5, wid, 'tid', 'middle'))
        o.append(BOX(700, y - 12, 150, 24, nm, '', 'bx', 'tl'))
        o.append(PL([(850, y), (880, y)], 'w5'))
    o.append(BOX(880, 112, 100, 66, 'TS-A', 'D4A 5~6V', 'bx hot'))
    o.append(BOX(880, 176, 100, 62, 'TS-B', 'D4B 5~6V', 'bx hot'))
    o.append(T(870, 104, '서보 +/− 는 여기서', 'ts', 'end'))
    o.append(PL([(570, 242), (930, 242), (930, 238)], 'wg dash')); o.append(T(635, 237, 'C04', 'tid', 'middle'))
    # IBT_2 boards (pin order drawn top->bottom)
    hdr = ['LPWM', 'RPWM', 'L_EN', 'R_EN', 'L_IS', 'R_IS', 'GND', 'VCC']
    def board(y0, name, side):
        b = [f'<rect x="720" y="{y0}" width="260" height="{8*16+40}" rx="6" class="bx"/>',
             T(800, y0 + 20, name, 'tb')]
        for i, p in enumerate(hdr):
            y = y0 + 34 + i * 16
            b.append(f'<rect x="712" y="{y-5}" width="12" height="10" rx="2" class="pin"/>'); b.append(T(730, y + 4, p, 'tp'))
            note = {'L_IS': '연결 안 함', 'R_IS': '연결 안 함', 'GND': '← D1 − (P36' + side + 'N)', 'VCC': '← D1 5V (P36' + side + 'P)'}.get(p, '')
            if note: b.append(T(780, y + 4, note, 'ts'))
        b.append(T(972, y0 + 50, 'B+ B− ← 12V', 'ts', 'end'))
        b.append(T(972, y0 + 66, '(P22 · N1' + side + ')', 'ts', 'end'))
        b.append(T(972, y0 + 90, 'M+ M− → 모터 ' + side, 'ts', 'end'))
        b.append(T(972, y0 + 106, '(M0' + side + ')', 'ts', 'end'))
        return ''.join(b), [y0 + 34 + i * 16 for i in range(8)]
    bL, yL = board(251, 'BTS-L  (IBT_2, 1층)', 'L')
    bR, yR = board(440, 'BTS-R  (IBT_2, 1층)', 'R')
    o += [bL, bR]
    # GPIO17 -> L LPWM, GPIO16 -> L RPWM
    o.append(PL([(570, 285), (712, yL[0])], 'ws')); o.append(T(600, 280, 'C17', 'tid', 'middle'))
    o.append(PL([(570, 301), (712, yL[1])], 'ws')); o.append(T(600, 297, 'C16', 'tid', 'middle'))
    # EN
    o.append(PL([(570, 317), (672, 317), (672, yL[2]), (712, yL[2])], 'ws'))
    o.append(PL([(672, yL[2]), (672, yR[3])], 'ws'))
    for yy in (yL[3], yR[2], yR[3]):
        o.append(PL([(672, yy), (712, yy)], 'ws')); o.append(DOT(672, yy))
    o.append(DOT(672, yL[2])); o.append(T(600, 313, 'C21', 'tid', 'middle'))
    o.append(T(678, 433, 'EN 분기점', 'ts'))
    # GPIO19 -> R LPWM, GPIO18 -> R RPWM
    o.append(PL([(570, 345), (620, 345), (620, yR[0]), (712, yR[0])], 'ws')); o.append(T(596, 341, 'C19', 'tid', 'middle'))
    o.append(PL([(570, 361), (606, 361), (606, yR[1]), (712, yR[1])], 'ws')); o.append(T(590, 376, 'C18', 'tid', 'middle'))
    o.append(T(600, 600, '1.3m 랜선 한 줄: 신호 5가닥 + GND 1가닥(C05)', 'ts', 'middle'))
    o.append(T(20, 440, '점이 있는 곳만 연결. 점 없이 겹친 선은 연결 아님', 'ts')); o.append(T(20, 480, '검은 점선 C04: ESP32 GND → TS-A− (TS-B−는 점퍼 C04J)', 'ts'))
    o.append(T(20, 460, 'L·R은 앞에서 볼 때 기준', 'ts'))
    return svg(1000, 612, '신호 결선: Pi가 USB로 ESP32, 모니터 터치, 인화기와 연결되고 HDMI로 모니터, FFC로 카메라. ESP32는 GPIO13·14·26·27로 서보 4개, GPIO16·17·18·19로 모터 드라이버 PWM, GPIO21로 네 개의 EN을 함께 켭니다', ''.join(o))

# ---------------------------------------------------------------- Fig 3: routing in the body
S = 0.5
GY = 700
def Yz(z): return GY - (z + 30) * S
def Xf(x): return 272 + x * S
def Xs(y): return 528 + (y + 100) * S
def yfront(z):
    if z <= 420: return -100.0
    if z >= 900: return 0.0
    return -100 + (z - 420) * 100 / 480

def fig_route():
    o = []
    # outlines
    o.append(f'<line x1="{Xf(-230):.1f}" y1="{Yz(-30):.1f}" x2="{Xf(230):.1f}" y2="{Yz(-30):.1f}" class="gnd"/>')
    o.append(f'<line x1="{Xs(-160):.1f}" y1="{Yz(-30):.1f}" x2="{Xs(420):.1f}" y2="{Yz(-30):.1f}" class="gnd"/>')
    o.append(f'<rect x="{Xf(-160):.1f}" y="{Yz(1280):.1f}" width="{320*S:.1f}" height="{1280*S:.1f}" class="shell"/>')
    sk = [(-100, 0), (-100, 420), (0, 900), (0, 1280), (380, 1280), (380, 0)]
    o.append('<polygon points="' + ' '.join(f'{Xs(y):.1f},{Yz(z):.1f}' for y, z in sk) + '" class="shell"/>')
    for z0, z1 in ((26, 36), (300, 304), (705, 735)):
        o.append(f'<rect x="{Xf(-157):.1f}" y="{Yz(z1):.1f}" width="{314*S:.1f}" height="{max(2,(z1-z0)*S):.1f}" class="floor"/>')
        ya = -97 if z0 < 700 else -56
        if z0 == 705: ya = -56
        o.append(f'<rect x="{Xs(ya):.1f}" y="{Yz(z1):.1f}" width="{(377-ya)*S:.1f}" height="{max(2,(z1-z0)*S):.1f}" class="floor"/>')
    # wheels
    for sg in (1, -1): o.append(f'<rect x="{Xf(sg*170.5) if sg>0 else Xf(-209.5):.1f}" y="{Yz(55):.1f}" width="{39*S:.1f}" height="{85*S:.1f}" rx="3" class="ctx"/>')
    o.append(f'<circle cx="{Xs(140):.1f}" cy="{Yz(12.5):.1f}" r="{42.5*S:.1f}" class="ctx"/>')
    # context parts (rods, stand, lift)
    for sg in (1, -1): o.append(f'<line x1="{Xf(sg*95):.1f}" y1="{Yz(56):.1f}" x2="{Xf(sg*95):.1f}" y2="{Yz(556):.1f}" class="rod"/>')
    o.append(f'<line x1="{Xs(-45):.1f}" y1="{Yz(56):.1f}" x2="{Xs(-45):.1f}" y2="{Yz(556):.1f}" class="rod"/>')
    o.append(f'<rect x="{Xf(-74):.1f}" y="{Yz(1185):.1f}" width="{136*S:.1f}" height="{450*S:.1f}" class="ctx"/>')
    o.append(f'<rect x="{Xs(123):.1f}" y="{Yz(1185):.1f}" width="{246*S:.1f}" height="{450*S:.1f}" class="ctx"/>')
    o.append(f'<line x1="{Xs(yfront(560)+14):.1f}" y1="{Yz(560):.1f}" x2="{Xs(yfront(800)+14):.1f}" y2="{Yz(800):.1f}" class="rod"/>')

    def cube(x0, x1, y0, y1, z0, z1, cls):
        return (f'<rect x="{Xf(x0):.1f}" y="{Yz(z1):.1f}" width="{(x1-x0)*S:.1f}" height="{(z1-z0)*S:.1f}" rx="2" class="{cls}"/>'
                f'<rect x="{Xs(y0):.1f}" y="{Yz(z1):.1f}" width="{(y1-y0)*S:.1f}" height="{(z1-z0)*S:.1f}" rx="2" class="{cls}"/>')
    parts = {
        'bat': (-75.5, 75.5, 100, 165, 36, 130, 'pt'),
        'btsl': (-140, -90, 270, 335, 36, 100, 'pt hot2'),
        'btsr': (90, 140, 270, 335, 36, 100, 'pt hot2'),
        'f0': (52, 72, 180, 200, 130, 152, 'pt'),
        's0': (-12, 12, 370, 380, 268, 292, 'pt'),
        'plate': (-80, 80, 220, 350, 304, 334, 'pt hot2'),
        'mon': (-61.5, 148.5, -66, -56, 575, 886, 'mon'),
        's1': (-151.5, -68.5, -70, 13, 560, 604, 'pt'),
        'pi': (126, 157, 100, 200, 1068, 1240, 'pt hot2'),
        'ts': (122, 150, 230, 290, 760, 800, 'pt hot2'),
        'cam': (-22, 43, 41, 95, 928, 1112, 'pt'),
    }
    for k, v in parts.items():
        if k == 'mon':
            o.append(f'<rect x="{Xf(-61.5):.1f}" y="{Yz(886):.1f}" width="{210*S:.1f}" height="{311*S:.1f}" rx="3" class="mon"/>')
            o.append(f'<line x1="{Xs(yfront(575)+4):.1f}" y1="{Yz(575):.1f}" x2="{Xs(yfront(886)+4):.1f}" y2="{Yz(886):.1f}" class="monl"/>')
        else:
            o.append(cube(*v))
    # holes
    for (x, y, z, d, nm) in ((100, 300, 302, 30, 'H1'), (100, 200, 720, 40, 'H2')):
        o.append(f'<circle cx="{Xf(x):.1f}" cy="{Yz(z):.1f}" r="{d*S/2+2:.1f}" class="hole"/>')
        o.append(f'<circle cx="{Xs(y):.1f}" cy="{Yz(z):.1f}" r="{d*S/2+2:.1f}" class="hole"/>')
    # routes (3D polylines projected)
    def route(pts, cls):
        f = PL([(Xf(x), Yz(z)) for x, y, z in pts], cls)
        s = PL([(Xs(y), Yz(z)) for x, y, z in pts], cls)
        return f + s
    R = []
    R.append(([(40, 130, 130), (60, 190, 141), (62, 376, 141), (0, 376, 280), (100, 376, 286), (100, 300, 286), (100, 300, 322), (0, 285, 322)], 'r12'))
    R.append(([(-40, 130, 130), (-40, 292, 136), (94, 292, 136), (94, 296, 318), (0, 288, 318)], 'rg'))
    R.append(([(0, 290, 326), (106, 302, 326), (106, 302, 112), (118, 302, 104)], 'r12'))
    R.append(([(106, 302, 112), (-118, 302, 112), (-118, 302, 104)], 'r12'))
    R.append(([(-40, 236, 330), (110, 306, 330), (110, 306, 118), (-114, 306, 118), (-114, 306, 104)], 'r5'))
    R.append(([(110, 306, 118), (114, 306, 104)], 'r5'))
    R.append(([(140, 160, 1080), (142, 200, 790), (96, 200, 722), (96, 252, 600), (96, 252, 340), (98, 300, 300), (98, 326, 60), (0, 330, 52)], 'rs'))
    R.append(([(0, 330, 52), (-112, 310, 70)], 'rs')); R.append(([(0, 330, 52), (112, 310, 70)], 'rs'))
    R.append(([(50, 285, 330), (112, 250, 334), (112, 250, 690), (104, 200, 722), (128, 250, 770)], 'r5'))
    R.append(([(136, 262, 800), (100, 300, 860), (40, 300, 960)], 'r5 dash'))
    R.append(([(136, 250, 800), (90, 160, 900), (20, 90, 1000)], 'r5 dash'))
    R.append(([(-50, 240, 330), (116, 250, 336), (116, 250, 700), (106, 200, 724), (146, 180, 1060), (146, 150, 1100)], 'r5'))
    R.append(([(-50, 330, 330), (-30, -30, 312), (-20, -40, 540), (-12, -58, 572)], 'r5'))
    R.append(([(140, 150, 1150), (138, 192, 1050), (92, 200, 726), (92, 200, 696), (40, -10, 690), (-8, -40, 600), (-10, -58, 574)], 'ru'))
    R.append(([(-8, -40, 600), (-100, -20, 600), (-110, -10, 590)], 'ru'))
    R.append(([(10, 70, 1010), (40, 150, 1150), (80, 230, 1180), (130, 160, 1200)], 'rf'))
    for pts, c in R: o.append(route(pts, c))
    # labels: front-view (left)
    lx = Xf(-160) - 14
    labs_f = [(1150, 'Pi + ESP32 (오른벽)', 140), (1010, '카메라 헤드', -10), (780, 'TS-A · TS-B (오른벽)', 130), (720, 'H2  Ø40 (3층 바닥)', 100),
              (820, '모니터 (세로)', -61), (582, '인화기 S1', -151), (318, '2층 전원판', -80), (302, 'H1  Ø30 (2층 바닥, 새 구멍)', 100),
              (280, 'S0 스위치 (뒷벽)', -12), (141, 'F0 퓨즈', 52), (90, 'BTS-L', -140), (60, '배터리', -75)]
    prev = -99
    for z, t, xx in sorted(labs_f, key=lambda a: -a[0]):
        ly = max(Yz(z), prev + 16); prev = ly
        o.append(PL([(lx + 2, ly), (lx + 8, ly), (Xf(xx), Yz(z))], 'lead'))
        o.append(T(lx, ly + 4, t, 'tl', 'end'))
    rx = Xs(380) + 16
    labs_s = [(1240, '뚜껑 1280', 380), (1080, '오른벽 쪽 길: 폭 약 89mm', 380), (720, '3층 바닥 705~735', 377), (600, '모니터 단자 → 아래 왼쪽', 380),
              (420, '2층 (300~705)', 380), (302, '2층 바닥 300', 377), (160, '1층 · 뒷문 50~260', 380), (31, '데크 26~36', 377)]
    for z, t, yy in labs_s:
        o.append(f'<line x1="{Xs(yy)+2:.1f}" y1="{Yz(z):.1f}" x2="{rx-4:.1f}" y2="{Yz(z):.1f}" class="lead"/>')
        o.append(T(rx, Yz(z) + 4, t, 'tl'))
    o.append(T(Xf(0), GY + 30, '앞에서 본 모습 (비침)', 'tb', 'middle'))
    o.append(T(Xs(140), GY + 30, '옆에서 본 모습 (왼쪽이 앞)', 'tb', 'middle'))
    return svg(1000, 750, '차체 안 배선 경로: 12V는 1층 배터리에서 2층 전원판으로, 전원판에서 1층 모터 드라이버로 H1 구멍을 지나 내려가고, Pi 전원·서보 전원·HDMI·USB·모터 신호는 3층 바닥 오른쪽 H2 구멍과 오른벽 길을 따라 오르내립니다', ''.join(o))

# ---------------------------------------------------------------- tables
def wire_tables():
    out = []
    groups = []
    for r in W:
        if r[1] not in groups: groups.append(r[1])
    for g in groups:
        rows = [r for r in W if r[1] == g]
        out.append(f'<h3>{E(g)} <span class="cnt">{len(rows)}선</span></h3><table class="stack"><thead><tr><th>ID</th><th>어디서 → 어디로</th><th>선</th><th>길이</th><th>상태 · 메모</th></tr></thead><tbody>')
        for r in rows:
            st = r[9]; stc = {'신규': 'new', '변경': 'chg', '경로 변경': 'chg'}.get(st, '')
            ln = f'{r[6]/1000:.2f} m' if r[6] else '—'
            memo = ' · '.join(x for x in (r[7], r[10]) if x)
            out.append(f'<tr><td><b>{E(r[0])}</b></td><td>{E(r[2])} → {E(r[3])}</td><td>{E(r[4])}<br><span class="mut">{E(r[5])}{" AWG" if r[5].isdigit() else ""}</span></td>'
                       f'<td>{ln}</td><td><span class="st {stc}">{E(st)}</span> {E(memo)}</td></tr>')
        out.append('</tbody></table>')
    out.append('<h3>뺀 선 <span class="cnt">' + str(len(REMOVED)) + '</span></h3><table class="stack"><thead><tr><th>ID</th><th>예전 연결</th><th>언제</th><th>이유</th></tr></thead><tbody>')
    for r in REMOVED:
        out.append(f'<tr><td><b>{E(r[0])}</b></td><td>{E(r[1])} → {E(r[2])}</td><td>{E(r[3])}</td><td>{E(r[4])}</td></tr>')
    out.append('</tbody></table>')
    return ''.join(out)

tmpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'page.html'), encoding='utf-8').read()
page = (tmpl.replace('%%FIG1%%', fig_power()).replace('%%FIG2%%', fig_signal()).replace('%%FIG3%%', fig_route())
        .replace('%%TABLES%%', wire_tables()).replace('%%N_ALL%%', str(n_all)).replace('%%N_NEW%%', str(n_new))
        .replace('%%N_CHG%%', str(n_chg)).replace('%%N_RM%%', str(n_rm)))
open(os.path.join(OUT, 'PhotoBuddy_Wiring_R22_2026-12-12.html'), 'w', encoding='utf-8').write(page)
print('ok', n_all, n_new, n_chg, n_rm)
