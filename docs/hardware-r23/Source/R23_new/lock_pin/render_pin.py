import sys, os, numpy as np, trimesh
sys.path.insert(0, '/home/user/work'); from zr import render
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont('/usr/share/fonts/truetype/nanum/NanumGothic.ttf'); plt.rcParams['font.family'] = 'NanumGothic'; plt.rcParams['axes.unicode_minus'] = False
OUT = sys.argv[1]
ms = []
for i, d in enumerate((5.8, 5.9, 6.0)):
    t = trimesh.load(os.path.join(OUT, f'UM22_Lock_Pin_Printed_D{d:.1f}.stl')); t.apply_translation([0, i * 12, 0]); ms.append((t.vertices, t.faces, (0.2, 0.45, 0.8), 1))
fig = plt.figure(figsize=(14, 6), dpi=110)
ax = fig.add_subplot(1, 2, 1); ax.imshow(render(ms, 35, -60, 600, 450)); ax.axis('off')
ax.set_title('출력 핀 3종 (Ø5.8 · Ø5.9 · Ø6.0, 길이 32)\n눕혀서 출력, 아래 납작면이 바닥', fontsize=12)
ax = fig.add_subplot(1, 2, 2)
def r(x0, x1, y0, y1, c, t):
    ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fc=c, ec='k')); ax.text((x0 + x1) / 2, y1 + 1.2, t, ha='center', fontsize=10)
r(0, 10.8, -6, 6, '#cfe0f5', 'UM11 캐리어\n꽉 끼움 10.8')
r(17.8, 26.8, -6, 6, '#e8e8e8', '캐리지 안내 구멍 Ø6.4')
r(29.5, 41.5, -8, 8, '#f3dcc0', '백본 구멍 Ø6.6\n8mm 들어감')
ax.add_patch(plt.Rectangle((0, -3), 32, 6, fc='#2766b3', ec='k', alpha=0.85)); ax.text(16, -5.2, '핀 32mm (잠긴 상태)', ha='center', color='#2766b3', fontsize=10)
ax.set_xlim(-3, 45); ax.set_ylim(-12, 16); ax.set_aspect('equal'); ax.axis('off')
ax.set_title('핀이 지나는 곳 (위에서 본 단면, 대략)', fontsize=12)
fig.tight_layout(); fig.savefig(os.path.join(OUT, 'UM22_Lock_Pin_preview.png')); print('ok')
