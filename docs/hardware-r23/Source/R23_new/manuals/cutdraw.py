import sys, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Polygon, Rectangle, Circle
fm.fontManager.addfont('/tmp/r23/fonts/NanumGothic-Regular.ttf'); fm.fontManager.addfont('/tmp/r23/fonts/NanumGothic-Bold.ttf')
plt.rcParams['font.family'] = 'NanumGothic'; plt.rcParams['axes.unicode_minus'] = False
PC = '#dbe8f7'; EC = '#2b5d9c'; CUT = '#e03131'
def dim(ax, x0, y0, x1, y1, t, off=0, rot=0, fs=8):
    ax.annotate('', (x0, y0), (x1, y1), arrowprops=dict(arrowstyle='<->', lw=0.7, color='#333'))
    ax.text((x0 + x1) / 2 + (off if rot else 0), (y0 + y1) / 2 + (0 if rot else off), t, ha='center', va='center', fontsize=fs, rotation=rot, bbox=dict(fc='white', ec='none', pad=0.5))
def hole(ax, x, y, w, h, t=None, fs=7):
    ax.add_patch(Rectangle((x, y), w, h, fc='white', ec=CUT, lw=1, hatch='///'))
    if t: ax.text(x + w / 2, y + h / 2, t, ha='center', va='center', fontsize=fs, color=CUT, bbox=dict(fc='white', ec='none', pad=0.3))
fig = plt.figure(figsize=(16.5, 11.2), dpi=110)
# 1 side wall (R shown, L = mirror)
ax = fig.add_axes([0.02, 0.05, 0.26, 0.9]); ax.set_title('옆판 L·R (2장, L은 좌우 대칭)', fontsize=12, weight='bold')
prof = [(0, 0), (483, 0), (483, 1280), (100, 1280), (100, 900), (0, 420)]
ax.add_patch(Polygon(prof, fc=PC, ec=EC, lw=1.4))
ax.add_patch(Rectangle((225 - 12, 0), 24, 26, fc='white', ec=CUT, lw=1.2, hatch='///')); ax.text(225, 50, 'U홈 24×26\n(가운데 앞에서 225)', ha='center', fontsize=7.5, color=CUT)
hole(ax, 330, 40, 120, 50, '환기(BTS)')
hole(ax, 180, 990, 200, 250, '옆문\n(오른쪽만)\n990~1240')
dim(ax, 0, -40, 483, -40, '아래 483 (뒷판 바깥까지)')
dim(ax, 100, 1320, 483, 1320, '위 383')
dim(ax, -45, 0, -45, 420, '420', rot=90); dim(ax, -45, 420, -45, 900, '기울기 100', rot=90); dim(ax, -45, 900, -45, 1280, '380', rot=90)
dim(ax, 530, 0, 530, 1280, '1280', rot=90)
ax.text(10, 1200, '← 앞', fontsize=9); ax.set_xlim(-90, 570); ax.set_ylim(-80, 1360); ax.set_aspect('equal'); ax.axis('off')
# 2 front panel (unfolded)
ax = fig.add_axes([0.29, 0.05, 0.22, 0.9]); ax.set_title('앞판 (1장, 접는 선 2줄)', fontsize=12, weight='bold')
L1, L2, L3 = 420, 491, 380
ax.add_patch(Rectangle((0, 0), 320, L1 + L2 + L3, fc=PC, ec=EC, lw=1.4))
for yy in (L1, L1 + L2): ax.plot([0, 320], [yy, yy], ls='--', color=EC, lw=1)
# monitor face 214x315 on slant: x center 43+160=203 from left
# 12/16 fix: hole starts at the monitor bottom edge (box 575 -> 155/0.9776 = 158.6 along the slant) minus 2 mm, not at the cradle bottom (140)
hole(ax, 203 - 107, L1 + 157, 214, 315, '모니터 얼굴\n214×315\n(기울기 시작선에서 157 위)')
hole(ax, 4, L1 + (568 - 420) / 0.9785, 92, 57 / 0.9785, '인화기\n92×58', fs=6.5)
hole(ax, 150 - 110, L1 + L2 + 0, 220, 325, '카메라 창\n220×325')
dim(ax, 0, -40, 320, -40, '320')
dim(ax, 350, 0, 350, L1, '420 (세로)', rot=90); dim(ax, 350, L1, 350, L1 + L2, '491 (12° 기울기)', rot=90); dim(ax, 350, L1 + L2, 350, L1 + L2 + L3, '380 (세로)', rot=90)
ax.text(160, -95, '구멍 위치는 앞에서 본 기준(왼쪽 = 로봇 왼쪽).\n모니터 구멍 가운데: 왼쪽 끝에서 203', ha='center', fontsize=7.5)
ax.set_xlim(-30, 400); ax.set_ylim(-140, 1330); ax.set_aspect('equal'); ax.axis('off')
# 3 back panel
ax = fig.add_axes([0.52, 0.05, 0.15, 0.9]); ax.set_title('뒷판 (1장)', fontsize=12, weight='bold')
ax.add_patch(Rectangle((0, 0), 320, 1280, fc=PC, ec=EC, lw=1.4))
hole(ax, 50, 50, 220, 210, '뒷문\n220×210')
ax.add_patch(Circle((160, 280), 6.2, fc='white', ec=CUT, lw=1.2)); ax.text(190, 280, 'S0 스위치 Ø12.4 (높이 280)', fontsize=7, color=CUT, va='center')
dim(ax, 0, -40, 320, -40, '320'); dim(ax, 350, 0, 350, 1280, '1280', rot=90)
ax.text(160, 700, '데크 뒤 끝 바깥에 붙임\n(아래 깊이 483)', ha='center', fontsize=8)
ax.set_xlim(-30, 400); ax.set_ylim(-80, 1330); ax.set_aspect('equal'); ax.axis('off')
# 4 floors
ax = fig.add_axes([0.68, 0.52, 0.31, 0.43]); ax.set_title('2층 바닥 314×474 (위에서 본 모습, 아래가 앞)', fontsize=11, weight='bold')
ax.add_patch(Rectangle((0, 0), 314, 474, fc=PC, ec=EC, lw=1.4))
for x in (157 - 134, 157 + 134): hole(ax, x - 6, 127 - 20, 12, 40)
ax.text(157, 127, '철봉 긴 구멍 12×40 ×2\n(좌우 ±134, 앞에서 127)', ha='center', fontsize=7, color=CUT)
ax.add_patch(Circle((157 + 100, 397), 15, fc='white', ec=CUT, lw=1.2, hatch='///')); ax.text(257, 430, 'H1 Ø30', ha='center', fontsize=7.5, color=CUT)
ax.add_patch(Rectangle((77, 317), 160, 130, fc='none', ec='#888', ls=':')); ax.text(157, 382, '전원판 PB16-B 자리', ha='center', fontsize=7, color='#555')
for x in (0, 274): ax.add_patch(Rectangle((x, 434), 40, 40, fc='#b8cde8', ec=EC)); 
ax.text(157, 485, '뒤 (2층 기둥 40×40 2개)', ha='center', fontsize=7)
dim(ax, 0, -25, 314, -25, '314'); dim(ax, 340, 0, 340, 474, '474', rot=90)
ax.set_xlim(-20, 380); ax.set_ylim(-50, 500); ax.set_aspect('equal'); ax.axis('off')
ax = fig.add_axes([0.68, 0.05, 0.31, 0.43]); ax.set_title('3층 바닥 = 선반 박스 314×367, 두께 30 (윗판·아랫판 2장)', fontsize=11, weight='bold')
ax.add_patch(Rectangle((0, 0), 314, 367, fc=PC, ec=EC, lw=1.4))
ax.add_patch(Circle((157 + 112, 147), 20, fc='white', ec=CUT, lw=1.2, hatch='///')); ax.text(269, 180, 'H2 Ø40', ha='center', fontsize=7.5, color=CUT)
for x in (-64, 54):
    for y in (186, 246): ax.add_patch(Circle((157 + x, y), 2.75, fc='white', ec=CUT, lw=1.2))
ax.text(152, 216, 'M5 ×4 (승강부)\n가로 118 × 세로 60', ha='center', fontsize=7, color=CUT)
ax.add_patch(Rectangle((157 - 74, 110), 136, 239, fc='none', ec='#888', ls=':'))
for x in (0, 274):
    for y in (2, 327): ax.add_patch(Rectangle((x, y), 40, 40, fc='#b8cde8', ec=EC))
ax.text(157, -40, '구멍은 윗판·아랫판 모두. 판 사이에 PB18-S 슬리브(24mm)를 볼트 자리마다 끼움', ha='center', fontsize=7)
dim(ax, 0, -18, 314, -18, '314'); dim(ax, 340, 0, 340, 367, '367', rot=90)
ax.set_xlim(-20, 380); ax.set_ylim(-60, 390); ax.set_aspect('equal'); ax.axis('off')
# 12/16: 2 tie holes in the TOP sheet only, for the PB20-M top edge (cable ties instead of L-brackets)
for x in (0, 100): ax.add_patch(Circle((157 + x, 10), 2.5, fc='white', ec=CUT, lw=1.2))
ax.text(207, 52, '케이블타이 구멍 Ø5 ×2\n(윗판만, 앞에서 10, PB20-M 위 끝 묶기)', ha='center', fontsize=7, color=CUT)
fig.savefig(sys.argv[1] if len(sys.argv) > 1 else '/tmp/r23/data/cut_drawing.png'); print('ok')
