import sys, os
sys.path.insert(0, '/tmp/r23/work')
from shot import shot
from man_lib import Manual, PW, PH
from PIL import Image
OUT = sys.argv[1]
IMG = '/tmp/r23/data/img_lower/'; os.makedirs(IMG, exist_ok=True)
RENDER = '--norender' not in sys.argv
DECK = ['LD01_deck', 'LD02_deck', 'LD03_deck', 'LD04_deck']
BLK = ['LD06_block', 'LD09_sleeve']
DRV = ['LD05_motor_mount', 'motor_', 'LD20A_shaft']
HUB = ['LD20B_hub', 'wheel_']
RC = ['LD11_caster_base_rear', 'LD12_caster_fork_rear', 'LD13_caster_wheel_rear']
FC = ['LD11_caster_base_front', 'LD12_caster_fork_front', 'LD13_caster_wheel_front']
EXT = ['LD21L_front_ext', 'LD21R_front_ext', 'PB19-F_rod_foot']
BTS = ['LD17b_BTS_stand', 'BTS7960_board']
BAT = ['LD15_battery_tray', 'battery_ES7-12', 'LD16_guard']
def lap_bolts():
    b = [(0, y, 56, 66, 4, 'top') for y in (-28, 22, 75, 150, 175)]
    b += [(x, 119, 56, 66, 4, 'top') for x in (-140, -100, -40, 0, 40, 100, 140)]
    return b
def S(name, **kw):
    p = IMG + name + '.png'
    if RENDER or not os.path.exists(p): shot(**kw).save(p)
    return p
under = dict(elev=-32, azim=-60)
imgs = {}
imgs[1] = S('s1', now_print=DECK, bolts=lap_bolts(), elev=40, azim=-60,
            labels=[('LD01', (-80, -10, 66), (-60, -60)), ('LD02', (80, -10, 66), (40, -80)), ('LD03', (-80, 190, 66), (-40, -70)), ('LD04', (80, 190, 66), (60, -50))])
b2 = [(s * x, 24, 50, 66, 4, 'bottom') for s in (1, -1) for x in (121.7, 147.2)]
imgs[2] = S('s2', prev=DECK, now_print=BLK, bolts=b2, **under,
            labels=[('LD06 안쪽', (-121.7, 0, 30), (-90, 70)), ('LD06 바깥', (-147.2, 0, 30), (-160, -40)), ('LD09', (121.7, 0, 42), (80, 80))])
imgs[3] = S('s3', now_print=['LD20A_shaft_R'], now_buy=['motor_R'], prev=[], elev=20, azim=-35, W=1000, H=700,
            labels=[('LD20A 긴 축', (130, 0, 54), (60, -90)), ('모터 6mm D축', (60, 0, 60), (-80, -90))])
b4 = [(s * x, 27, 50, 66, 4, 'bottom') for s in (1, -1) for x in (64, 78)]
imgs[4] = S('s4', prev=DECK + BLK, now_print=['LD05_motor_mount', 'LD20A_shaft'], now_buy=['motor_'], bolts=b4, **under,
            labels=[('LD05', (-73, 0, 20), (-60, 90)), ('LD20A', (-130, 0, 32), (-60, -80))])
imgs[5] = S('s5', prev=DECK + BLK + DRV, now_print=['LD20B_hub'], now_buy=['wheel_'], elev=15, azim=-30,
            labels=[('LD20B 허브', (175, 0, 52), (40, -120)), ('바퀴 (12mm 육각)', (-190, -30, 70), (-30, -80))])
b6 = [(dx, 215 + dy, 50, 66, 4, 'bottom') for dx in (-21, 21) for dy in (-21, 21)]
imgs[6] = S('s6', prev=DECK + BLK + DRV + HUB, now_print=RC, bolts=b6, **under,
            labels=[('뒤 캐스터 (R22)', (0, 230, 20), (80, 80))])
b7 = [(s * x, -24, 50, 82, 4, 'top') for s in (1, -1) for x in (121.7, 147.2)] + [(s * x, -27, 50, 76, 4, 'top') for s in (1, -1) for x in (64, 78)] + [(0, -28, 50, 76, 4, 'top')] + [(0, y, 58, 76, 4, 'top') for y in (-60, -110, -210)]
imgs[7] = S('s7', prev=DECK + BLK + DRV + HUB + RC, now_print=EXT, bolts=b7, elev=35, azim=-60,
            labels=[('LD21L', (-80, -150, 76), (-40, -80)), ('LD21R', (80, -150, 76), (60, -60)), ('PB19-F 철봉 발', (134, -30, 110), (90, -70))])
b8 = [(dx, -180 + dy, 51, 76, 4, 'top') for dx in (-21, 21) for dy in (-21, 21)]
imgs[8] = S('s8', prev=DECK + BLK + DRV + HUB + RC + EXT, now_print=FC, bolts=b8, **under,
            labels=[('앞 캐스터 (한 벌 더)', (0, -180, 20), (-60, 100)), ('고무판 2~3mm', (0, -180, 56), (140, 30))])
b9 = [(s * x, 205, 50, 72, 4, 'bottom') for s in (1, -1) for x in (98, 138)]
imgs[9] = S('s9', prev=DECK + BLK + DRV + HUB + RC + EXT + FC, now_print=['LD17b_BTS_stand'], now_buy=['BTS7960_board'], bolts=b9, elev=40, azim=-125,
            labels=[('LD17b rev2', (118, 230, 80), (60, -60)), ('BTS7960 (IBT_2)', (-118, 205, 119), (-40, -70))])
b10 = [(s * 88, y, 66, 72, 4, 'top') for s in (1, -1) for y in (52, 98)]
imgs[10] = S('s10', prev=DECK + BLK + DRV + HUB + RC + EXT + FC + BTS, now_print=['LD15_battery_tray', 'LD16_guard'], now_buy=['battery_ES7-12'], bolts=b10, elev=35, azim=-125,
             labels=[('LD15 트레이', (80, 75, 80), (60, -40)), ('배터리 ES7-12', (0, 75, 165), (-60, -60)), ('LD16 덮개', (-60, 60, 192), (-80, -40))])
imgs[11] = S('s11', prev=DECK + BLK + DRV + HUB + RC + EXT + FC + BTS + BAT, elev=22, azim=-55)
imgs['cover'] = S('cover', now_print=EXT + ['LD20A_shaft', 'LD20B_hub', 'LD17b_BTS_stand'] + FC, prev=DECK + BLK + ['LD05_motor_mount', 'LD15_battery_tray', 'LD16_guard'] + RC, now_buy=['motor_', 'wheel_', 'BTS7960_board', 'battery_ES7-12'], elev=24, azim=-50, W=1300, H=850)

M = Manual(OUT, 'PhotoBuddy R23 조립 설명서 - 하단 구동부', '#e07a1f', '하단 구동부')
c = M.c
# ---------------- cover
M.header(None, 'PhotoBuddy R23 조립 설명서 · 하단 구동부', '2026-12-12')
M.image(imgs['cover'], 10, 60, 540, 470)
from man_lib import wrap
blocks_x = 560
c.setFont('NGX', 22); c.setFillColorRGB(0.1, 0.1, 0.1); c.drawString(blocks_x, PH - 100, '하단 구동부 11단계')
c.setFont('NG', 9.5)
y = PH - 130
for t in ['레고처럼 한 장에 한 단계입니다.',
          '주황 = 이번 단계에 다는 출력물, 파랑 = 산 부품, 회색 = 이미 단 것, 노랑 = 나사 자리.',
          '나사 그림은 실제 크기(1:1)입니다. 인쇄할 때 "실제 크기 / 100%"로 뽑으면 나사를 그림에 대서 길이를 맞출 수 있습니다.',
          '',
          'R22와 다른 점 (12/12)',
          '• 바퀴축: LD07·LD08·LD19·LD10·M8×110 → 긴 축 LD20A + 허브 LD20B',
          '• BTS 받침: LD17 판 → LD17b rev2 받침 (구멍 2개, 40 간격)',
          '• 앞쪽: 앞 연장판 LD21 L·R + 앞 캐스터 한 벌 더 출력',
          '• 철봉 발 PB19-F를 LD06 앞 구멍에 같이 조임',
          '• 볼트만 긴 것으로: LD06 앞 M4×40, LD05 앞 M4×30, 데크 이음 1개 M4×25',
          '',
          '이미 뽑은 R22 출력물(데크 LD01~04, LD05, LD06, LD09, 뒤 캐스터, LD15, LD16)은 고치지 않습니다.']:
    for l in wrap(t, 'NGB' if t.startswith('R22와') else 'NG', 9.5, PW - blocks_x - 30):
        c.setFont('NGB' if t.startswith('R22와') else 'NG', 9.5); c.drawString(blocks_x, y, l); y -= 14
M.footer(legend=False); c.showPage()

# ---------------- parts overview
rows = [
 ('LD01~04 데크 4조각', '1 벌', 'R22 그대로', 'R22 L1~L4 판'),
 ('LD05 모터 마운트 L·R', '각 1', 'R22 그대로', 'R22 STL'),
 ('LD06 부싱 블록', '4', 'R22 그대로', 'R22 STL'),
 ('LD09 축 슬리브', '4', 'R22 그대로', 'R22 STL'),
 ('LD11·12·13·14·18 캐스터 (뒤)', '1 벌', 'R22 그대로', 'R22 STL'),
 (('LD11·12·13·14·18 캐스터 (앞)', '1 벌', '한 벌 더 출력', 'R22 STL 그대로 한 번 더'), '#fff0e6'),
 ('LD15 배터리 트레이, LD16 단자 덮개', '각 1', 'R22 그대로', 'R22 STL'),
 (('QC-H1 육각 시험편, QC-H2 축 구멍 시험편', '각 1', '새 출력 (먼저)', 'R23 Lower_Drive/STL_New'), '#fff0e6'),
 (('LD20A 긴 축', '2 (+예비 2)', '새 출력', 'PETG 0.16, 벽 5, 채움 100%, 브림 5'), '#fff0e6'),
 (('LD20B 바퀴 허브', '2', '새 출력', 'PETG 0.16, 벽 4, 채움 60%'), '#fff0e6'),
 (('LD21L·LD21R 앞 연장판', '각 1', '새 출력', 'PETG 0.2, 벽 4, 채움 25~30%, 윗면이 바닥'), '#fff0e6'),
 (('PB19-F 철봉 발 L·R', '각 1', '새 출력', 'PETG, 벽 4, 채움 50%'), '#fff0e6'),
 (('LD17b rev2 BTS 받침', '2', '다시 출력', '오전 v1(구멍 4개)은 안 맞음. PETG 벽 4, 채움 40%'), '#ffe3e3'),
]
buy = [('ASLONG JGB37 12V 모터 6mm D축', '2'), ('바퀴 85mm (12mm 육각 + M4 구멍)', '2'), ('BTS7960 (IBT_2) 모터 드라이버', '2'), ('배터리 ES7-12 (12V 7Ah)', '1'),
       ('고무판 2~3mm (56×56, 가운데 Ø24 + 구멍 4)', '1'), ('그리스 (슬리브·캐스터)', '조금'), ('벨크로 끈 (배터리)', '1')]
M.text_page('준비물 한눈에 보기', [
    ('h', '출력물'), ('table', ['부품', '개수', '상태', '파일 / 설정'], rows, [30, 10, 14, 34], 7.4),
    ('col',),
    ('h', '산 부품'), ('table', ['부품', '개수'], buy, [40, 10], 7.6),
    ('h', '공구'), ('ul', ['육각 렌치 2.5mm(M3)·3mm(M4), 13mm 스패너 2개(M8)', '십자 드라이버(탭핑나사), 자 또는 버니어캘리퍼스']),
    ('h', '이제 안 쓰는 것 (출력하지 마세요)'),
    ('ul', ['LD07 커플러, LD08 칼라, LD19 축 튜브, LD10 바퀴 허브, M8×110 볼트 → LD20A/B로 바뀜',
            'QC-L2 M8 육각 시험편 (M8 축이 없어짐)', 'LD17 BTS 판 L·R, LD17b 첫 버전 → LD17b rev2', 'R22 L0·L5·L6 출력판(.3mf): 안 쓰는 부품이 섞여 있어 R23에서 뺌. STL로 하나씩 뽑으세요']),
], right='하단 구동부 · 준비물')

T = 11
M.step(1, T, '데크 4조각 잇기 (R22 그대로)', imgs[1],
       prints=[('LD01_Deck_FL', 'LD01 데크 앞왼쪽', 1, 'old'), ('LD02_Deck_FR', 'LD02 데크 앞오른쪽', 1, 'old'), ('LD03_Deck_RL', 'LD03 데크 뒤왼쪽', 1, 'old'), ('LD04_Deck_RR', 'LD04 데크 뒤오른쪽', 1, 'old')],
       hw=[('cap', 4, 16, 11, 'M4×16 볼트 + 너트', '데크 이음', 4), ('cap', 4, 16, 1, 'M4×16 (임시)', '앞 가운데 이음 (0, −28): 7단계에서 M4×25로 바꿈', 4)],
       steps=['데크 4조각의 겹치는 턱을 반씩 겹쳐 맞춥니다.', '이음 구멍 12곳에 M4×16을 넣고 너트로 조입니다.', '이미 R22로 조립해 두었으면 이 단계는 넘어갑니다.'],
       check='데크가 평평하고 이음에 틈이 없습니다.')
M.step(2, T, '부싱 블록과 슬리브 (R22 그대로)', imgs[2],
       prints=[('LD06_Bushing_Block', 'LD06 부싱 블록', 4, 'old'), ('LD09_Axle_Sleeve_OD18', 'LD09 축 슬리브', 4, 'old')],
       buys=[('그리스', '조금')],
       hw=[('cap', 4, 25, 4, 'M4×25 볼트 + 너트', '블록 뒤 구멍 (y +24)', 4), ('cap', 4, 25, 4, 'M4×25 (임시)', '블록 앞 구멍: 7단계에서 M4×40으로 바꿈', 4)],
       steps=['데크를 뒤집습니다.', '블록 4개를 답니다. 슬리브 턱(플랜지) 자리가 서로 등지게: 안쪽 블록은 모터 쪽, 바깥 블록은 바퀴 쪽.', 'M4×25 8개로 고정합니다. 앞 구멍 4개는 나중에 긴 볼트로 바꿉니다.', '슬리브 4개를 블록 구멍에 눌러 끼우고 안쪽에 그리스를 조금 바릅니다.'],
       check='양쪽 슬리브 구멍이 한 줄로 맞습니다.')
M.step(3, T, '긴 축 LD20A를 모터에 끼우기', imgs[3],
       prints=[('QC-H2_D6_Bore_Gauge', 'QC-H2 축 구멍 시험편', 1, 'new'), ('QC-H1_Hex12_Fit_Gauge', 'QC-H1 육각 시험편', 1, 'new'), ('LD20A_Drive_Shaft_D6', 'LD20A 긴 축', 2, 'new')],
       buys=[('ASLONG JGB37 12V 모터 (6mm D축)', 2)],
       hw=[('set', 3, 6, 4, 'M3 무두볼트 6mm', '모터축 고정 (한쪽 2개)', None), ('nut', 3, 0, 4, 'M3 너트', 'LD20A 아래 네모 홈', None)],
       steps=['시험편 QC-H1·QC-H2를 먼저 뽑아 모터축(6mm D)과 바퀴 육각(12mm)에 맞는 크기를 확인합니다. (10분)', 'LD20A 아래쪽 네모 홈 2곳에 M3 너트를 넣습니다.', 'D축의 평평한 면이 너트 쪽 구멍을 보게 LD20A를 모터축에 끝까지 끼웁니다.', 'M3 무두볼트 2개로 조입니다.'],
       note='LD20A는 가늘고 길어서 채움 100%, 벽 5, 브림 5mm로 뽑습니다. 예비 2개를 같이 뽑아 두면 좋습니다.',
       check='축을 손으로 흔들어도 모터축에서 헛돌지 않습니다.')
M.step(4, T, '모터 마운트 달고 축을 슬리브에 넣기', imgs[4],
       prints=[('LD05_Motor_Mount_L', 'LD05 모터 마운트 L·R', 2, 'old')],
       hw=[('cap', 3, 10, 8, 'M3×10 볼트', '모터 앞면 → LD05 (모터 구멍 수만큼)', None), ('cap', 4, 25, 4, 'M4×25 볼트 + 너트', 'LD05 뒤 구멍 (y +27)', 4), ('cap', 4, 25, 4, 'M4×25 (임시)', 'LD05 앞 구멍: 7단계에서 M4×30으로 바꿈', 4)],
       steps=['모터 앞면에 LD05를 M3×10으로 먼저 고정합니다.', '가운데에서 바깥쪽으로 밀어 LD20A의 Ø12 부분을 슬리브 2개에 끼웁니다. 끝의 육각 키가 바깥 블록 밖으로 나옵니다.', 'LD05를 데크에 M4×25로 답니다. 앞 구멍 4개는 임시입니다.'],
       note='모터 베어링 + 슬리브 2곳이라 중심이 안 맞으면 뻑뻑합니다. LD05 볼트를 조금 풀어 축이 가볍게 돌 때 다시 조입니다.',
       check='축이 손으로 부드럽게 돕니다.')
M.step(5, T, '바퀴 허브 LD20B와 바퀴', imgs[5],
       prints=[('LD20B_Wheel_Hub_Hex12', 'LD20B 바퀴 허브', 2, 'new')],
       buys=[('바퀴 85mm (가운데 12mm 육각 + M4 구멍)', 2)],
       hw=[('cap', 3, 20, 2, 'M3×20 볼트 + 너트', 'LD20A ↔ LD20B 가로 고정', 3), ('cap', 4, 25, 2, 'M4×25~30 볼트 + 너트', '바퀴 → LD20B (바퀴 두께 + 22mm)', 4)],
       steps=['LD20B를 LD20A 끝 육각 키에 끼우고 M3×20 + 너트로 가로로 고정합니다.', 'LD20B 굵은 몸통 옆 홈에 M4 너트를 넣습니다.', '바퀴를 LD20B 육각에 끼우고 바깥에서 M4 볼트로 조입니다.'],
       note='바퀴 중심이 로봇 가운데에서 190mm(R22와 같음)에 옵니다. 바퀴 하중은 슬리브 2곳이 받습니다.',
       check='바퀴를 돌리면 모터까지 같이 돌고, 바퀴가 좌우로 흔들리지 않습니다.')
M.step(6, T, '뒤 캐스터 (R22 그대로)', imgs[6],
       prints=[('LD11_Caster_Base_Bushing', 'LD11 베이스', 1, 'old'), ('LD12_Caster_Fork_Bushing', 'LD12 포크', 1, 'old'), ('LD13_Caster_Wheel_D32_Bushing', 'LD13 바퀴', 1, 'old'), ('LD14_Caster_Axle_Tube', 'LD14 축 튜브', 1, 'old'), ('LD18_Caster_Pivot_Tube', 'LD18 피벗 튜브', 1, 'old')],
       hw=[('cap', 4, 25, 4, 'M4×25 볼트 + 너트', '베이스 → 데크', 4), ('hex', 8, 25, 1, 'M8×25 육각 볼트', '피벗', None), ('hex', 8, 40, 1, 'M8×40 육각 볼트', '바퀴 축', None), ('nut', 8, 0, 2, 'M8 나일론 너트', '피벗 + 바퀴 축', 'nylon')],
       steps=['베이스를 데크 뒤 아래에 M4×25 4개로 답니다.', '피벗 튜브에 그리스를 바르고 M8×25로 포크를 답니다.', '바퀴와 축 튜브에 그리스를 바르고 M8×40으로 답니다 (나일론 너트).'],
       check='캐스터가 360° 걸림 없이 돌고, 바퀴도 잘 굴러갑니다.')
M.step(7, T, '앞 연장판 LD21 + 철봉 발 + 긴 볼트로 바꾸기', imgs[7],
       prints=[('LD21L_Front_Extension_L', 'LD21L 앞 연장판', 1, 'new'), ('LD21R_Front_Extension_R', 'LD21R 앞 연장판', 1, 'new'), ('PB19-F_Rod_Foot_L', 'PB19-F 철봉 발 L', 1, 'new'), ('PB19-F_Rod_Foot_R', 'PB19-F 철봉 발 R', 1, 'new')],
       hw=[('cap', 4, 16, 3, 'M4×16 + 너트', 'LD21 두 조각 잇기 (가운데 줄)', 4), ('cap', 4, 40, 4, 'M4×40 + 너트', '철봉 발 + LD21 + 데크 + LD06 앞', 4), ('cap', 4, 30, 4, 'M4×30 + 너트', 'LD21 + 데크 + LD05 앞 (와셔 쓰면 ×35)', 4), ('cap', 4, 25, 1, 'M4×25 + 너트', '데크 앞 가운데 이음 (0, −28)', 4)],
       steps=['LD21 두 조각을 가운데 겹침에 맞대고 M4×16 3개로 묶습니다.', '2·4단계에서 임시로 넣은 앞 볼트 9개(LD06 4, LD05 4, 이음 1)를 뺍니다.', 'LD21을 데크 앞 끝 위에 얹어 빨간 구멍 9개를 데크 구멍에 맞춥니다.', '철봉 발 2개를 LD06 앞 구멍 자리에 얹고 M4×40으로 조입니다 (머리는 위, 너트는 블록 아래).', 'LD05 앞 4개는 M4×30, 가운데 이음은 M4×25로 조입니다.'],
       note='데크에 새 구멍은 없습니다. 철봉은 아직 꽂지 않습니다 (차체 설명서 3단계).',
       check='LD21이 데크 위에 들뜨지 않고, 9개 볼트가 모두 너트까지 물립니다.')
M.step(8, T, '앞 캐스터 (한 벌 더 출력)', imgs[8],
       prints=[('LD11_Caster_Base_Bushing', 'LD11 베이스', 1, 'again'), ('LD12_Caster_Fork_Bushing', 'LD12 포크', 1, 'again'), ('LD13_Caster_Wheel_D32_Bushing', 'LD13 바퀴', 1, 'again'), ('LD14_Caster_Axle_Tube', 'LD14 축 튜브', 1, 'again'), ('LD18_Caster_Pivot_Tube', 'LD18 피벗 튜브', 1, 'again')],
       hw=[('cap', 4, 30, 4, 'M4×30 볼트 + 너트', 'LD21 받침 + 고무판 2~3mm + 베이스', 4), ('hex', 8, 25, 1, 'M8×25 육각 볼트', '피벗', None), ('hex', 8, 40, 1, 'M8×40 육각 볼트', '바퀴 축', None), ('nut', 8, 0, 2, 'M8 나일론 너트', '공방 재고 확인 (4차에서 안 삼)', 'nylon')],
       steps=['R22 캐스터 파일 그대로 한 벌 더 뽑아 6단계처럼 조립합니다. 고무판 56×56(가운데 Ø24, M4 구멍 4개)을 준비합니다.', 'LD21 밑 받침(7.5mm) → 고무판 → 캐스터 베이스 순서로 대고 M4×30 4개로 조입니다. 피벗 M8 머리는 Ø24 구멍 안에 들어갑니다.', '바닥에 내려 앞 캐스터를 손가락으로 돌려 봅니다.'],
       check='바퀴 2개 + 캐스터 2개가 모두 바닥에 닿습니다. 헛돌면 고무를 1mm 두껍게, 큰 바퀴가 뜨면 얇게.')
M.step(9, T, 'BTS 받침 LD17b rev2와 모터 드라이버', imgs[9],
       prints=[('LD17b_rev2_BTS7960_Stand_x2', 'LD17b rev2 BTS 받침', 2, 'reprint')],
       buys=[('BTS7960 (IBT_2) 모터 드라이버', 2)],
       hw=[('cap', 4, 16, 4, 'M4×16 볼트 + 너트', '데크 아래 → LD17b 위 너트 홈', 4), ('tap', 3, 8, 8, 'M3×8 탭핑나사', 'BTS 보드 → 기둥 (또는 M3×10 볼트)', None)],
       steps=['LD17b 위쪽 육각 홈에 M4 너트를 넣습니다.', '데크 BTS 구멍 2개(가로 40 간격)에 맞춰 얹고, 데크 아래에서 M4×16으로 조입니다.', '보드를 방열판이 아래로 가게 얹고 M3×8 4개로 기둥에 붙입니다. 보드를 먼저 붙이면 너트를 못 넣습니다.'],
       warn='오전에 드린 LD17b 첫 버전(구멍 4개, 60×44)은 데크 구멍과 안 맞습니다. 이미 뽑았다면 rev2로 다시 뽑으세요.',
       note='방열판 핀은 좌우 옆벽 쪽, 나사 단자는 로봇 안쪽을 봅니다. 핀 끝 앞뒤 2cm는 비워 둡니다.',
       check='보드가 흔들리지 않고, 방열판이 기둥이나 데크에 닿지 않습니다.')
M.step(10, T, '배터리 트레이와 배터리', imgs[10],
       prints=[('LD15_Battery_Tray_ES7-12', 'LD15 배터리 트레이', 1, 'old'), ('LD16_Battery_Terminal_Guard', 'LD16 단자 덮개', 1, 'old')],
       buys=[('배터리 ES7-12 (12V 7Ah, 2.2kg)', 1), ('벨크로 끈', 1)],
       hw=[('cap', 4, 25, 4, 'M4×25 볼트 + 너트', '트레이 → 데크', 4)],
       steps=['트레이를 데크에 M4×25 4개로 답니다.', '배터리를 넣고 벨크로로 묶습니다.', '단자 덮개 LD16을 씌웁니다. 선은 결선 설명서에서 연결합니다.'],
       check='배터리가 손으로 밀어도 움직이지 않습니다.')
M.step(11, T, '하단 구동부 완성 점검', imgs[11],
       steps=['바퀴 두 개를 손으로 돌려 봅니다. 걸리는 곳이 없어야 합니다.', '네 점(바퀴 2, 캐스터 2)이 모두 바닥에 닿는지 봅니다.', '처음 1시간 달린 뒤 슬리브 바깥 끝 LD20A에 하얀 줄(갈라짐)이 없는지 봅니다. 있으면 예비로 바꿉니다.'],
       note='볼트 합계 (R23 하단): M4×16 18, M4×25 17, M4×30 8, M4×40 4, M3×10 8, M3×20 2, M3 무두 6mm 4, M3×8 탭핑 8, M4×25~30 2(바퀴), M8×25 2, M8×40 2, M8 나일론 너트 4, M4 너트 약 50, M3 너트 6.',
       check='바퀴 2개가 자유롭게 돌고, 로봇을 바닥에 놓았을 때 덜컥거리지 않습니다.')
M.save(); print('saved', OUT)
