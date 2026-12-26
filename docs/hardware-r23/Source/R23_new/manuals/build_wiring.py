import sys, csv
sys.path.insert(0, '/tmp/r23/work')
from man_lib import Manual, PW, PH, wrap
from reportlab.lib.colors import HexColor, white
OUT = sys.argv[1]
WF = '/tmp/r23/data/wfig/R22_Wiring_2026-12-12/'
M = Manual(OUT, 'PhotoBuddy R23 전체 결선도 및 상세 결선도', '#0b4f3c', '결선도')
c = M.c
# ------------- page 1: overall block diagram
M.header(None, 'PhotoBuddy R23 전체 결선도 (한 장 요약)', '2026-12-12 · XL4015 2개로 서보 전원 나눔')
COL = {'12V': '#e03131', '5V': '#f08c00', 'SV': '#e8590c', 'SIG': '#1c7ed6', 'USB': '#7048e8', 'FFC': '#0ca678', 'GND': '#495057', 'MOT': '#c2255c'}
def blk(x, y, w, h, t, sub='', fill='#ffffff', stroke='#495057', bold=True):
    c.setFillColor(HexColor(fill)); c.setStrokeColor(HexColor(stroke)); c.setLineWidth(1.1); c.roundRect(x, y, w, h, 5, 1, 1)
    c.setFillColor(HexColor('#111111')); c.setFont('NGB' if bold else 'NG', 8.6); c.drawCentredString(x + w / 2, y + h / 2 + (2 if sub else -3), t)
    if sub: c.setFont('NG', 6.6); c.setFillColor(HexColor('#555555')); c.drawCentredString(x + w / 2, y + h / 2 - 8, sub)
    return (x, y, w, h)
def ln(pts, kind, lab=None, at=0, dx=0, dy=3, w=1.6):
    c.setStrokeColor(HexColor(COL[kind])); c.setLineWidth(w)
    p = c.beginPath(); p.moveTo(*pts[0])
    for q in pts[1:]: p.lineTo(*q)
    c.drawPath(p, 1, 0)
    x1, y1 = pts[-1]; x0, y0 = pts[-2]
    import math
    a = math.atan2(y1 - y0, x1 - x0); c.setFillColor(HexColor(COL[kind]))
    ar = c.beginPath(); ar.moveTo(x1, y1); ar.lineTo(x1 - 6 * math.cos(a - 0.4), y1 - 6 * math.sin(a - 0.4)); ar.lineTo(x1 - 6 * math.cos(a + 0.4), y1 - 6 * math.sin(a + 0.4)); ar.close(); c.drawPath(ar, 0, 1)
    if lab:
        (ax, ay), (bx, by) = pts[at], pts[at + 1]
        c.setFont('NG', 6.4); c.setFillColor(HexColor(COL[kind])); c.drawCentredString((ax + bx) / 2 + dx, (ay + by) / 2 + dy, lab)
# column positions
y0 = 60
bat = blk(22, 300, 78, 46, '배터리', 'ES7-12 12V 7Ah · 1층')
f0 = blk(118, 300, 62, 46, 'F0 퓨즈', '10A · 1층')
s0 = blk(198, 300, 62, 46, 'S0 스위치', '뒷벽 280')
c.setFillColor(HexColor('#e03131')); c.rect(282, 120, 14, 380, 0, 1); c.setFillColor(HexColor('#343a40')); c.rect(300, 120, 14, 380, 0, 1)
c.setFont('NGB', 7.5); c.setFillColor(HexColor('#111111')); c.drawCentredString(298, 506, 'T 단자대 (2층 전원판)'); c.setFont('NG', 6.5); c.drawCentredString(289, 110, 'T+ 12V'); c.drawCentredString(307, 102, 'T− GND')
ln([(100, 330), (118, 330)], '12V', 'P00', dy=4); ln([(180, 330), (198, 330)], '12V', 'P01', dy=4); ln([(260, 330), (282, 330)], '12V', 'P02', dy=4)
ln([(60, 300), (60, 140), (300, 140)], 'GND', 'P03 BAT− → T−', at=1)
# converters
d1 = blk(350, 440, 92, 40, 'D1 EK366', '12V → 5V 5A'); d2 = blk(350, 380, 92, 40, 'D2 EK366', '12V → 5V')
d4a = blk(350, 310, 92, 44, 'D4A XL4015 #1', '5.0~6.0V', '#fff4e6', '#e8590c'); d4b = blk(350, 245, 92, 44, 'D4B XL4015 #2', '5.0~6.0V', '#fff4e6', '#e8590c')
btl = blk(350, 180, 92, 40, 'BTS-L (IBT_2)', '왼쪽 모터 드라이버 · 1층'); btr = blk(350, 125, 92, 40, 'BTS-R (IBT_2)', '오른쪽 모터 드라이버 · 1층')
for b, lab in ((d1, 'P21-1'), (d2, 'P21-2'), (d4a, 'P24-1'), (d4b, 'P24-2'), (btl, 'P22-1'), (btr, 'P22-2')):
    ln([(296, b[1] + b[3] / 2), (350, b[1] + b[3] / 2)], '12V', lab, dy=4)
# loads
pi = blk(500, 470, 96, 40, 'Raspberry Pi 4', '3층 오른벽 1,100~1,270'); mon = blk(500, 405, 96, 40, '모니터 Z14LITEPRO', '세로 · 철봉 마운트 위')
tsa = blk(500, 315, 70, 36, 'TS-A', '+ 콘덴서 · 3층 오른벽'); tsb = blk(500, 250, 70, 36, 'TS-B', '+ 콘덴서 · 3층 오른벽')
ml = blk(500, 182, 96, 36, '모터 L', 'JGB37 12V'); mr = blk(500, 127, 96, 36, '모터 R', 'JGB37 12V')
ln([(442, 466), (500, 490)], '5V', 'P31 USB-C', dy=6); ln([(442, 400), (500, 425)], '5V', 'P32 USB-C', dy=6)
ln([(442, 452), (478, 452), (478, 210), (442, 210)], '5V', 'P36 BTS VCC 5V', at=2, dy=-9, w=1.0)
ln([(442, 332), (500, 333)], 'SV', 'P34A', dy=4); ln([(442, 267), (500, 268)], 'SV', 'P34B', dy=4)
ln([(442, 200), (500, 200)], 'MOT', 'M0L', dy=4); ln([(442, 145), (500, 145)], 'MOT', 'M0R', dy=4)
sv = [('승강 서보', 'GPIO13', 345), ('잠금 서보', 'GPIO14', 315), ('팬 서보', 'GPIO26', 280), ('틸트 서보', 'GPIO27', 250)]
for i, (n, g, yy) in enumerate(sv):
    blk(612, yy - 2, 76, 26, n, g + ' · MG996R')
    src = tsa if i < 2 else tsb
    ln([(570, src[1] + src[3] / 2), (612, yy + 11)], 'SV', w=1.0)
esp = blk(720, 300, 100, 70, 'ESP32 DevKitC', '3층 오른벽 (Pi 옆)', '#e7f5ff', '#1c7ed6')
for i, (n, g, yy) in enumerate(sv): ln([(720, 312 + i * 14), (688, yy + 11)], 'SIG', w=0.9)
ln([(770, 300), (770, 160), (596, 160)], 'SIG', 'PWM 16·17·18·19, EN 21 (랜선 1줄 → H2 → H1 → 1층)', at=1, dy=5)
ln([(596, 490), (770, 490), (770, 370)], 'USB', 'U01 Pi USB-A → ESP32 (통신+전원)', at=0, dy=5)
s1 = blk(720, 405, 100, 40, '인화기 THOUSTA S1', '자체 배터리 · USB-C 5V')
ln([(596, 482), (700, 482), (700, 430), (720, 430)], 'USB', 'U04 USB', at=1, dx=-14)
ln([(548, 470), (548, 445)], 'USB', 'U02 HDMI·U03 터치', dx=40, dy=0)
cam = blk(720, 520, 100, 32, '카메라 (헤드)', '60cm FFC')
ln([(720, 536), (548, 536), (548, 510)], 'FFC', 'F01 FFC 60cm', at=0, dy=5)
ln([(720, 320), (705, 320), (705, 230), (570, 230)], 'GND', 'C04 ESP32 GND → TS-A− (공통 GND)', at=2, dy=-9, w=1.0)
# legend + notes
lx = 22; ly = 60
for i, (k, t) in enumerate([('12V', '12V'), ('5V', '5V (Pi·모니터·로직)'), ('SV', '서보 5V'), ('MOT', '모터'), ('SIG', '3.3V 신호'), ('USB', 'USB·HDMI'), ('FFC', '카메라 FFC'), ('GND', 'GND')]):
    c.setStrokeColor(HexColor(COL[k])); c.setLineWidth(3); c.line(lx + i * 100, ly, lx + i * 100 + 20, ly); c.setFont('NG', 7.5); c.setFillColor(HexColor('#333333')); c.drawString(lx + i * 100 + 25, ly - 3, t)
c.setFont('NG', 7.6); c.setFillColor(HexColor('#333333'))
for i, t in enumerate(['모든 − 선은 T−(GND 단자대) 한 곳으로 모입니다. ESP32 GND는 TS-A−에, TS-A−와 TS-B−는 점퍼로 잇습니다.',
                       '분기 퓨즈 F1~F4는 사지 않아 없습니다. 선 굵기: 주전원·모터 16AWG, 서보 전원 18AWG, 신호 22AWG. 선 번호는 상세 배선표와 같습니다.']):
    c.drawString(22, 42 - i * 11, t)
M.footer(legend=False); c.showPage()
# ------------- detail figures
for title, f, note in [('상세 결선도 1 · 전원', 'Fig1_Power.png', '선 하나는 +와 − 두 가닥입니다. −는 모두 T−(GND 단자대) 한 곳으로 모입니다. 주황 테두리가 12/12에 바뀐 서보 전원입니다.'),
                       ('상세 결선도 2 · 신호', 'Fig2_Signal.png', '보드 핀 순서는 그림 보기 좋게 적었습니다. 실제 IBT_2 헤더 순서는 VCC, GND, R_IS, L_IS, R_EN, L_EN, RPWM, LPWM이니 보드 글씨를 보고 꽂으세요.'),
                       ('상세 결선도 3 · 차체 안 선 길', 'Fig3_Body_Route.png', '1층↔2층은 H1(Ø30, 2층 바닥 오른쪽 뒤), 2층↔3층은 H2(Ø40, 3층 바닥 오른쪽). 점선 주황은 움직이는 캐리지·헤드로 가는 서보선(여유 고리 250mm 이상).')]:
    M.header(None, title, '2026-12-12')
    M.image(WF + f, 20, 52, PW - 40, PH - 110)
    c.setFont('NG', 8); c.setFillColorRGB(0.25, 0.25, 0.25)
    for i, l in enumerate(wrap(note, 'NG', 8, PW - 40)): c.drawString(20, 40 - i * 10, l)
    M.footer(legend=False); c.showPage()
# ------------- checks page
M.text_page('켜기 전에 꼭 볼 것', [
    ('h', '새로 필요한 것'), ('ul', ['전해 콘덴서 470~1000µF 16V 이상 ×2 (TS-A, TS-B). 구매 목록에 없으니 공방 재고 먼저 확인.', '서보 단자대 2개: 만능기판에 3핀 헤더를 2줄씩 꽂고 +/− 줄을 이으면 됩니다.', 'USB-C 전원 꼬리선 2개 (D1 → Pi, D2 → 모니터). 5V 전용, PD 없는 것.', '랜선 약 1.5m 1줄 (모터 드라이버 신호 5가닥 + GND).', '선 길이: 16AWG 약 7.3m 필요(계획 5m로는 모자람), 18AWG 약 5.5m.']),
    ('h', '전압 맞추기'), ('ul', ['XL4015 두 개는 서보를 꽂기 전에 부하 없이 5.0V로 맞춥니다. 최대 6.0V (MG996R 허용 4.8~7.2V).', '서보 쪽 끝에서 다시 재서 5.0~5.2V면 좋습니다.', 'EK366 출력(D1, D2)도 5.0~5.2V인지 확인합니다.']),
    ('col',),
    ('h', '모터 드라이버 입력 3.3V'), ('p', 'IBT_2의 입력 칩(보통 74HC244)은 VCC 기준으로 HIGH를 읽습니다. VCC가 5V면 ESP32의 3.3V 신호를 못 읽을 수 있습니다. 바퀴가 안 돌면 BTS VCC(P36)를 ESP32 3V3으로 옮깁니다.'),
    ('h', 'ESP32 핀 (펌웨어 그대로)'), ('table', ['기능', 'GPIO'], [('승강 서보', '13'), ('잠금 서보', '14'), ('팬 / 틸트 서보', '26 / 27'), ('모터 PWM', '16, 17, 18, 19'), ('모터 EN (4개 같이)', '21 (10kΩ로 GND)'), ('빈 핀', '23, 25, 32, 33')], [30, 20]),
    ('h', '전원 끄기'), ('p', '잠금 핀이 꽂힌 상태(LOCK=1)를 확인한 뒤 S0를 끕니다. 복귀 스프링이 없어서 핀이 빠진 채 꺼지면 캐리지가 내려올 수 있습니다.'),
], right='결선도 · 점검')
# ------------- wire list tables
rows = list(csv.reader(open(WF + 'PhotoBuddy_Wire_List_R22_2026-12-12.csv', encoding='utf-8-sig')))
hdr, data = rows[0], rows[1:]
idx = {h: i for i, h in enumerate(hdr)}
def r2(r):
    st = r[idx['12/12_상태']]
    memo = (r[idx['경로(층)']] + (' · ' + r[idx['12/12_비고']] if r[idx['12/12_비고']] else ''))
    row = [r[0], r[idx['시작단자']] + ' → ' + r[idx['끝단자']], r[idx['종류']], r[idx['선굵기_AWG']], f"{int(r[idx['추정길이_mm']]) / 1000:.2f} m" if r[idx['추정길이_mm']].isdigit() else r[idx['추정길이_mm']], st, memo]
    fill = '#fff4e6' if st in ('신규',) else ('#fffbe6' if st.startswith('변경') or st.startswith('경로') else None)
    return (row, fill) if fill else row
per = 24
pages = [data[i:i + per] for i in range(0, len(data), per)]
for k, chunk in enumerate(pages):
    M.text_page(f'상세 배선표 ({k + 1}/{len(pages)}) · 70선', [('table', ['ID', '어디서 → 어디로', '종류', 'AWG', '길이', '상태', '경로 · 메모'], [r2(r) for r in chunk], [7, 30, 8, 5, 6, 8, 52], 7.0)], right='결선도 · 배선표', wide=True)
rem = list(csv.reader(open(WF + 'PhotoBuddy_Wire_List_R22_2026-12-12_removed.csv', encoding='utf-8-sig')))
M.text_page('빠진 선 (R22 → R23)', [('table', rem[0], rem[1:], [12, 14, 14, 10, 60], 7.4), ('p', '실측 길이·승인 칸이 있는 원본 CSV는 HW.zip의 Wiring 폴더에 있습니다.')], right='결선도 · 빠진 선', wide=True)
M.save(); print('saved')
