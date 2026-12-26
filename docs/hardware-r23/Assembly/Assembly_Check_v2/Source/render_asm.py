import sys, os, numpy as np, trimesh
sys.path.insert(0, '/home/user/work'); from zr import render
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont('/usr/share/fonts/truetype/nanum/NanumGothic.ttf'); plt.rcParams['font.family'] = 'NanumGothic'; plt.rcParams['axes.unicode_minus'] = False
from geom import *
import asm, parts_new as pn
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
P = asm.build()
RED = (0.9, 0.1, 0.1)
def mt(m): t = to_trimesh(m); return t.vertices, t.faces
def item(n, clip=None, alpha=1.0, col=None):
    m = P[n][0] if clip is None else (P[n][0] ^ clip)
    v, f = mt(m); return (v, f, col or P[n][1], alpha)
BODY = [n for n in P if P[n][2] == 'danpla' and n not in ('stand plate', 'printer shelf')]
CORE = [n for n in P if n not in BODY]
def clash(a, b): return item(a, clip=P[b][0], col=RED)

# ---------- 1 overview
fig = plt.figure(figsize=(17, 9), dpi=100)
ax = fig.add_subplot(1, 2, 1); ax.imshow(render([item(n) for n in CORE], 16, -58, 760, 900)); ax.axis('off')
ax.set_title('전체 조립 (상자 벽 빼고)\n회색 = 이미 뽑은 R22, 주황 = 새 출력, 검정 = 산 부품', fontsize=13)
ms = [item(n) for n in CORE] + [item(n, alpha=0.18) for n in BODY]
ms += [clash('LD17b BTS stand R', '1F rear column R'), clash('BTS7960 board R', '1F rear column R'), clash('LD20B hub R', 'side wall R'), clash('LD20A shaft R', 'side wall R'), clash('LD01-04 deck', 'back wall')]
ax = fig.add_subplot(1, 2, 2); ax.imshow(render(ms, 16, -58, 760, 900)); ax.axis('off')
ax.set_title('상자 벽·기둥까지 넣은 모습\n빨강 = 부딪히는 곳 (모두 단프라 쪽에서 해결)', fontsize=13)
fig.tight_layout(); fig.subplots_adjust(top=0.88); fig.savefig(f'{OUT}/Fig1_Overview.png'); plt.close(fig)

# ---------- 2 rod foot
cl = box(40, -110, 0, 220, 60, 160)
names = ['LD01-04 deck', 'LD21R front ext', 'LD05 motor mount R', 'LD06 block inner R', 'LD06 block outer R', 'LD09 sleeve inner R', 'LD09 sleeve outer R', 'LD20A shaft R', 'LD20B hub R', 'wheel R', 'motor R', 'PB19-F rod foot R', 'steel rod R']
ms = [item(n, clip=cl) for n in names]
bolts = []
for x in (XI, XO):
    bolts.append((*mt(zcyl(2.0, x, -24, 44, 84, 16) + zcyl(3.5, x, -24, 82, 86, 16) + hexz(7.0, x, -24, 46.8, 50, 0)), (0.85, 0.75, 0.2), 1))
fig = plt.figure(figsize=(17, 7.5), dpi=100)
ax = fig.add_subplot(1, 2, 1); ax.imshow(render(ms + bolts, 22, -62, 760, 640)); ax.axis('off')
ax.set_title('철봉 발 PB19-F (오른쪽)\nLD21 위에 얹고, 기존 LD06 블록 구멍 2개를 M4×40으로 같이 조임', fontsize=13)
ms2 = [item(n, clip=box(40, -110, 0, 166, 60, 160)) for n in names if n not in ('wheel R',)]
ax = fig.add_subplot(1, 2, 2); ax.imshow(render(ms2 + bolts, 0, 0, 760, 640)); ax.axis('off')
ax.set_title('옆에서 (왼쪽이 앞)\n볼트: 발 6 + LD21 10 + 데크 10 + 블록 6 = 32mm → M4×40, 너트는 블록 아래', fontsize=13)
fig.tight_layout(); fig.subplots_adjust(top=0.88); fig.savefig(f'{OUT}/Fig2_Rod_Foot.png'); plt.close(fig)

# ---------- 3 top saddle
cl = box(60, -260, 540, 170, -120, 680)
names = ['PB19-T rod saddle R', 'steel rod R', 'PB20-M monitor cradle', 'monitor']
ms = [item(n, clip=cl) for n in names] + [item('front wall (slanted)', clip=cl, alpha=0.25)]
Mp = plate_frame(); sb = []
for x in pn.SADDLE_BOLTS_X:
    sb.append((*mt(tf(Manifold.cylinder(20, 2.0, 2.0, 16).rotate([-90, 0, 0]).translate([x, -4, pn.SADDLE_BOLT_S]) + Manifold.cylinder(4, 3.5, 3.5, 16).rotate([-90, 0, 0]).translate([x, -8, pn.SADDLE_BOLT_S]), Mp)), (0.85, 0.75, 0.2), 1))
fig = plt.figure(figsize=(17, 7.5), dpi=100)
ax = fig.add_subplot(1, 2, 1); ax.imshow(render(ms + sb, 20, -40, 760, 640)); ax.axis('off')
ax.set_title('윗 받침 PB19-T (오른쪽, 뒤에서)\n모니터 받침판 PB20-M 아래 끝을 홈에 끼우고 M4×20 2개', fontsize=13)
ax = fig.add_subplot(1, 2, 2); ax.imshow(render(ms + sb, 0, 0, 760, 640)); ax.axis('off')
ax.set_title('옆에서 (왼쪽이 앞)\n받침 윗면 지면 599 → 모니터 아래 끝(605)보다 6mm 아래', fontsize=13)
fig.tight_layout(); fig.subplots_adjust(top=0.88); fig.savefig(f'{OUT}/Fig3_Top_Saddle.png'); plt.close(fig)

# ---------- 4 BTS vs rear column, hub vs side wall
fig = plt.figure(figsize=(17, 7.5), dpi=100)
cl = box(40, 120, 0, 170, 270, 200)
ms = [item(n, clip=cl) for n in ['LD01-04 deck', 'LD17b BTS stand R', 'BTS7960 board R', 'LD11 caster base rear', 'LD15 battery tray']]
ms += [item('1F rear column R', clip=cl, alpha=0.3), item('side wall R', clip=cl, alpha=0.2), item('back wall', clip=cl, alpha=0.2)]
ms += [clash('LD17b BTS stand R', '1F rear column R'), clash('BTS7960 board R', '1F rear column R'), item('LD01-04 deck', clip=P['back wall'][0] ^ cl, col=RED)]
ax = fig.add_subplot(1, 2, 1); ax.imshow(render(ms, 30, 35, 760, 640)); ax.axis('off')
ax.set_title('뒤에서 본 BTS 자리: 뒤쪽 1층 기둥(40×40)과 겹침 (빨강)\n→ 기둥을 납작하게(40×15, 뒷벽에 붙임). 데크 뒤 끝은 뒷벽과 3mm 겹침 → 뒷벽을 데크 바깥에', fontsize=13)
cl = box(80, -60, 0, 220, 60, 120)
ms = [item(n, clip=cl) for n in ['LD01-04 deck', 'LD06 block outer R', 'LD20A shaft R', 'LD20B hub R']]
ms += [item('side wall R', clip=cl, alpha=0.3), clash('LD20B hub R', 'side wall R'), clash('LD20A shaft R', 'side wall R')]
ax = fig.add_subplot(1, 2, 2); ax.imshow(render(ms, 12, 25, 760, 640)); ax.axis('off')
ax.set_title('바퀴 뺀 모습: 허브가 옆판 아래를 지나감 (빨강)\n→ 옆판 아래 끝에 U자 홈 폭 24 × 높이 26 (상자 밑단 기준)', fontsize=13)
fig.tight_layout(); fig.subplots_adjust(top=0.88); fig.savefig(f'{OUT}/Fig4_Clashes.png'); plt.close(fig)

# ---------- 5 print parts
# ---------- 6 mount on the rods (user plan)
cl = box(-200, -260, 520, 200, -90, 940)
names = ['PB19-T rod saddle R', 'PB19-T rod saddle L', 'steel rod R', 'steel rod L', 'PB20-M monitor cradle', 'PB20-P printer shelf', 'PB18-W washer strip (joint)']
fig = plt.figure(figsize=(17, 8), dpi=100)
ms = [item(n, clip=cl) for n in names]
ax = fig.add_subplot(1, 3, 1); ax.imshow(render(ms, 15, -75, 560, 700)); ax.axis('off')
ax.set_title('철봉 위 마운트 (모니터·인화기 빼고)\n받침판 PB20-M + 인화기 선반 PB20-P', fontsize=13)
ms2 = ms + [item('monitor', clip=cl), item('printer S1', clip=cl)]
ax = fig.add_subplot(1, 3, 2); ax.imshow(render(ms2, 15, -75, 560, 700)); ax.axis('off')
ax.set_title('모니터(세로, 폭 210 × 높이 311)와 인화기를 올린 모습\n모니터: 받침턱에 세우고 VESA M4 4개 또는 양면테이프', fontsize=13)
ax = fig.add_subplot(1, 3, 3); ax.imshow(render(ms + [item('monitor', clip=cl), item('printer S1', clip=cl)], 15, 120, 560, 700)); ax.axis('off')
ax.set_title('뒤에서 본 모습\n양쪽 받침 볼트 M4×20, 가운데 이음은 와셔띠 PB18-W + M4×16', fontsize=13)
fig.tight_layout(); fig.subplots_adjust(top=0.88); fig.savefig(f'{OUT}/Fig6_Rod_Mount.png'); plt.close(fig)

fig = plt.figure(figsize=(17, 11), dpi=100)
O = (0.95, 0.55, 0.15)
for k, (m, t) in enumerate([(pn.ld17b_local(), 'LD17b rev2 BTS 받침 ×2\n62×56×37, 바닥 구멍 2개(40 간격) + 위쪽 너트 홈'),
                            (pn.rod_foot_print(1), 'PB19-F 철봉 발 (R 1, L 1 = 거울)\n바닥 그대로 출력, 서포트 없음'),
                            (pn.monitor_cradle_print(), 'PB20-M 모니터 받침판 ×1\n215×230, 뒷면을 바닥에, 서포트 없음'),
                            (pn.printer_shelf_print(), 'PB20-P 인화기 선반 ×1\n선반 윗면을 바닥에(뒤집어서), 서포트 없음'),
                            (pn.rod_saddle_print(1), 'PB19-T 윗 받침 (R 1, L 1 = 거울)\n뒤집어서(홈 쪽이 바닥) 출력, 서포트 없음')]):
    v, f = mt(m); ax = fig.add_subplot(2, 3, k + 1); ax.imshow(render([(v, f, O, 1)], 28, -60, 600, 520)); ax.axis('off'); ax.set_title(t, fontsize=12)
fig.tight_layout(); fig.subplots_adjust(top=0.88); fig.savefig(f'{OUT}/Fig5_New_Parts.png'); plt.close(fig)
print('ok')
