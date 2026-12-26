import sys, os, pickle, json, numpy as np, trimesh
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
sys.path.insert(0, '/home/user/work'); from zr import render as zrender
from manifold3d import Manifold
fm.fontManager.addfont('/usr/share/fonts/truetype/nanum/NanumGothic.ttf')
plt.rcParams['font.family'] = 'NanumGothic'; plt.rcParams['axes.unicode_minus'] = False
OUT = sys.argv[1]; CRADLE = sys.argv[2]
asm = {k: trimesh.Trimesh(v, f) for k, (v, f) in pickle.load(open('/home/user/work/asm.pkl', 'rb')).items()}
info = json.load(open(os.path.join(OUT, 'manifest_missing_cad.json')))
LIGHT = np.array([0.4, -0.7, 0.8]); LIGHT /= np.linalg.norm(LIGHT)

def draw(ax, tm, color=(0.15, 0.4, 0.75), alpha=1.0):
    tri = tm.vertices[tm.faces]
    n = tm.face_normals
    shade = 0.45 + 0.55 * np.clip(n @ LIGHT, 0, 1)
    c = np.clip(np.outer(shade, color), 0, 1)
    pc = Poly3DCollection(tri, facecolors=np.c_[c, np.full(len(c), alpha)], edgecolors='none')
    ax.add_collection3d(pc)

def frame(ax, pts, elev=22, azim=-60):
    lo, hi = pts.min(0), pts.max(0); c = (lo + hi) / 2; r = (hi - lo).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elev, azim); ax.set_axis_off()

# ---------- 1) parts sheet
names = list(asm.keys())
views = {'PB17-M1_Monitor_Shoe': (15, -50), 'PB17-P2_Printer_Shelf': (25, -50), 'PB17-P3_Printer_Niche_Bezel': (20, -70),
         'PB16-A_Pi4_ESP32_Plate': (40, -60), 'PB16-B_Power_Plate': (45, -60), 'PB18-L_L_Bracket': (25, -50)}
titles = {'PB17-M1_Monitor_Shoe': 'PB17-M1 모니터 받침 발 ×4', 'PB17-P2_Printer_Shelf': 'PB17-P2 인화기 선반 ×1',
          'PB17-P3_Printer_Niche_Bezel': 'PB17-P3 인화기 창 테두리 ×1', 'PB16-A_Pi4_ESP32_Plate': 'PB16-A Pi4·ESP32 판 ×1',
          'PB16-B_Power_Plate': 'PB16-B 전원판 ×1', 'PB18-SW_Switch_Plate': 'PB18-SW 스위치 판 ×1',
          'PB18-G1_Grommet_Front': 'PB18-G1 전선 구멍 링(앞) ×2', 'PB18-G2_Grommet_Back': 'PB18-G2 전선 구멍 링(뒤) ×2',
          'PB18-W_Washer_Strip': 'PB18-W 와셔띠 ×40', 'PB18-L_L_Bracket': 'PB18-L L브래킷 ×22', 'PB18-S_M5_Sleeve_D10x24': 'PB18-S M5 슬리브 ×8'}
BLUE = (0.2, 0.45, 0.8)
fig = plt.figure(figsize=(16, 12), dpi=110)
for i, k in enumerate(names):
    ax = fig.add_subplot(3, 4, i + 1)
    tm = asm[k]; el, az = views.get(k, (30, -60))
    ax.imshow(zrender([(tm.vertices, tm.faces, BLUE, 1)], el, az, 520, 400)); ax.axis('off')
    sz = info[k]['size_mm']
    ax.set_title(f"{titles[k]}\n{sz[0]:g}×{sz[1]:g}×{sz[2]:g} mm", fontsize=11)
ax = fig.add_subplot(3, 4, 12); ax.axis('off')
ax.text(0, 0.9, 'PhotoBuddy R22 빠진 부품 CAD\n2026-12-12', fontsize=14, weight='bold', va='top')
ax.text(0, 0.55, '파란색 = 이번에 새로 만든 출력물\n단위 mm, M4 구멍 Ø4.5\n와셔띠·L브래킷·발 구멍 간격 44 통일', fontsize=11, va='top')
fig.tight_layout(); fig.savefig(os.path.join(OUT, '00_부품_한눈에.png')); plt.close(fig)

# ---------- 2) front-wall assembly (body coords: X right, Y inward from wall outer face, Z up)
def T(tm, M):
    t = tm.copy(); t.apply_transform(M); return t
def mat(R, t):
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = t; return M
Rshoe = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])          # (x,y,z)->(x,-z,y)
Rflip = np.diag([-1, -1, 1])
scene = []
Z0 = 465.0
scene.append((T(asm['PB17-P2_Printer_Shelf'], mat(np.eye(3), [0, 3, Z0])), (0.15, 0.4, 0.75)))
scene.append((T(asm['PB17-P3_Printer_Niche_Bezel'], mat(np.eye(3), [0, 3, Z0])), (0.15, 0.4, 0.75)))
cr = trimesh.load(CRADLE); b = cr.bounds
cr.apply_translation([-(b[0][0] + b[1][0]) / 2, 3.5 + (b[1][1] - b[0][1]) / 2 - (b[0][1] + b[1][1]) / 2, Z0 - b[0][2]])
scene.append((cr, (0.3, 0.55, 0.85)))
scene.append((trimesh.creation.box([83, 83, 44], trimesh.transformations.translation_matrix([0, 3.5 + 3.75 + 41.5, Z0 + 3 + 22])), (0.75, 0.75, 0.75)))
for xs in (-105, 105):
    scene.append((T(asm['PB17-M1_Monitor_Shoe'], mat(Rshoe, [xs, 0, 596])), (0.15, 0.4, 0.75)))
    scene.append((T(asm['PB17-M1_Monitor_Shoe'], mat(Rshoe @ Rflip, [xs, 0, 814])), (0.15, 0.4, 0.75)))
scene.append((trimesh.creation.box([311, 10, 210], trimesh.transformations.translation_matrix([0, -9, 705])), (0.2, 0.2, 0.22)))
wall = Manifold.cube([320, 3, 560]).translate([-160, 0, 360])
wall = wall - Manifold.cube([104, 5, 96]).translate([-52, -1, Z0 + 2])
wall = wall - Manifold.cube([220, 5, 50]).translate([-110, -1, 851])
mw = wall.to_mesh(); wtm = trimesh.Trimesh(np.array(mw.vert_properties)[:, :3], np.array(mw.tri_verts))
fig = plt.figure(figsize=(15, 10), dpi=110)
ms = [(t.vertices, t.faces, c, 1) for t, c in scene]
for j, (el, az, ttl) in enumerate([(10, -75, '앞(바깥)에서 본 모습'), (15, 115, '뒤(안쪽)에서 본 모습')]):
    ax = fig.add_subplot(1, 2, j + 1)
    ax.imshow(zrender(ms + [(wtm.vertices, wtm.faces, (0.92, 0.9, 0.82), 0.55)], el, az, 700, 900)); ax.axis('off'); ax.set_title(ttl, fontsize=13)
fig.suptitle('앞벽 조립 미리보기: 모니터(검정)·받침 발 4개, 아래 인화기 창 + 선반 + 기존 받침 + S1(회색)', fontsize=13)
fig.tight_layout(rect=(0, 0, 1, 0.94)); fig.savefig(os.path.join(OUT, '01_앞벽_조립_미리보기.png')); plt.close(fig)

# ---------- 3) front wall cut / drill layout (seen from OUTSIDE)
fig, ax = plt.subplots(figsize=(9, 12), dpi=120)
ax.add_patch(plt.Rectangle((-160, 380), 320, 520, fill=False, lw=1.5))
def rect(x0, z0, w, h, **kw): ax.add_patch(plt.Rectangle((x0, z0), w, h, **kw))
rect(-110, 850, 220, 50, fc='#ddd', ec='k', hatch='//'); ax.text(0, 875, '카메라 창(850~1255) 시작', ha='center', fontsize=9)
rect(-155.5, 600, 311, 210, fc='none', ec='0.4', ls='--'); ax.text(0, 790, '모니터 311×210 (실물로 확인)', ha='center', color='0.3', fontsize=9)
for xs in (-105, 105):
    rect(xs - 35, 566, 70, 34 + 4, fc='#cfe0f5', ec='#2766b3'); rect(xs - 35, 810, 70, 34 + 4, fc='#cfe0f5', ec='#2766b3')
rect(-68, Z0 - 14, 136, 128, fc='#cfe0f5', ec='#2766b3')
rect(-52, Z0 + 2, 104, 96, fc='white', ec='r', lw=2); ax.text(0, Z0 + 50, '자르기\n104×96', ha='center', color='r', fontsize=11, weight='bold')
ax.add_patch(plt.Circle((0, 705), 15.5, fc='white', ec='r', lw=2)); ax.text(0, 668, 'Ø31 구멍\n(전선 링)', ha='center', color='r', fontsize=9)
holes = [(x, Z0 + z) for x in (-59, 59) for z in (28, 72)] + [(x, Z0 + z) for x in (-48, 48) for z in (-22, -66)]
holes += [(xs + d, 578) for xs in (-105, 105) for d in (-22, 22)] + [(xs + d, 832) for xs in (-105, 105) for d in (-22, 22)]
for x, z in holes:
    ax.add_patch(plt.Circle((x, z), 3, fc='r', ec='r'))
ax.text(165, 580, '아래 발 구멍\nX ±83·±127\n높이 578', ha='left', va='center', fontsize=8)
ax.text(165, 845, '위 발 구멍\nX ±83·±127\n높이 832', ha='left', va='center', fontsize=8)
ax.text(-75, Z0 + 50, '테두리 구멍\nX ±59\n높이 493·537', ha='right', fontsize=8)
ax.text(-75, Z0 - 44, '선반 구멍\nX ±48\n높이 443·399', ha='right', fontsize=8)
for z, lab in [(Z0 + 2, '467'), (Z0 + 98, '563'), (600, '600 모니터 아래'), (810, '810 모니터 위'), (705, '705')]:
    ax.annotate(lab, (160, z), (200, z), fontsize=8, va='center', arrowprops=dict(arrowstyle='-', color='0.5'))
ax.set_xlim(-175, 250); ax.set_ylim(370, 910); ax.set_aspect('equal')
ax.set_xlabel('가운데에서 좌우 거리 X (mm)'); ax.set_ylabel('바닥에서 높이 Z (mm)')
ax.set_title('앞벽 구멍 자리 (바깥에서 본 모습)\n빨강 = 단프라에 뚫거나 자를 곳 · 파랑 = 출력물이 덮는 자리', fontsize=12)
ax.grid(alpha=0.3); fig.tight_layout(); fig.savefig(os.path.join(OUT, '02_앞벽_구멍_자리.png')); plt.close(fig)

# ---------- 4) single previews for the two plates (with board outlines)
fig = plt.figure(figsize=(15, 7), dpi=110)
pl = asm['PB16-A_Pi4_ESP32_Plate']
pi = trimesh.creation.box([56, 85, 1.6], trimesh.transformations.translation_matrix([0, 112.5, 10.8]))
esp = trimesh.creation.box([54.4, 27.9, 1.6], trimesh.transformations.translation_matrix([0, 35, 29.8]))
ax = fig.add_subplot(1, 2, 1)
ax.imshow(zrender([(pl.vertices, pl.faces, BLUE, 1), (pi.vertices, pi.faces, (0.2, 0.65, 0.3), 1), (esp.vertices, esp.faces, (0.25, 0.25, 0.25), 1)], 40, -65, 650, 650)); ax.axis('off')
ax.set_title('PB16-A: Pi 4(초록)·ESP32(검정) 올린 모습\nPi USB 포트를 아래로. 판은 오른쪽 옆벽 안쪽에 세움', fontsize=11)
pw = asm['PB16-B_Power_Plate']; ms = [(pw.vertices, pw.faces, BLUE, 1)]
for x, y, w, h, c in [(-62, 18, 60, 35, (0.2, 0.3, 0.6)), (2, 18, 60, 35, (0.2, 0.3, 0.6)), (-33, 72, 66, 39, (0.2, 0.55, 0.3))]:
    bx = trimesh.creation.box([w, h, 14], trimesh.transformations.translation_matrix([x + w / 2, y + h / 2, 13])); ms.append((bx.vertices, bx.faces, c, 0.6))
ax = fig.add_subplot(1, 2, 2); ax.imshow(zrender(ms, 50, -65, 650, 650)); ax.axis('off')
ax.set_title('PB16-B: 강압 모듈 자리 예시(크기는 대략)\n작은 구멍 2개에 케이블타이를 꿰어 묶음', fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(OUT, '03_전장판_미리보기.png')); plt.close(fig)
print('ok')
