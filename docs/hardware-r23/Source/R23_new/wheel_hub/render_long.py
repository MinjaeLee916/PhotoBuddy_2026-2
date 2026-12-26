import sys, os, json, numpy as np, trimesh
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from zr import render
import gen_long as G
from gen_hub import cyl, hexprism, box
from manifold3d import Manifold
import logging; logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
fm.fontManager.addfont('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'); plt.rcParams['font.family'] = 'WenQuanYi Zen Hei'
OUT = sys.argv[1]; P = G.P; ZA = 42.5
def tm(m):
    t = m.to_mesh(); return trimesh.Trimesh(np.array(t.vert_properties)[:, :3], np.array(t.tri_verts))
def toX(m, dx=0):   # axis z -> robot x, centre at z = 42.5
    return m.rotate([0, 90, 0]).translate([dx, 0, ZA])
BLUE = (0.2, 0.45, 0.85); BLUE2 = (0.1, 0.65, 0.8); GREY = (0.72, 0.72, 0.74); WALL = (0.9, 0.88, 0.8); DARK = (0.2, 0.2, 0.22); GOLD = (0.8, 0.65, 0.3)
A, B = G.part_a(), G.part_b()
def zc(r, a, b): return Manifold.cylinder(b - a, r, r, 64).translate([0, 0, a])
def block(b0, b1):    # LD06 approx (pillow block, bore 18.15) in robot coords
    m = Manifold.cube([b1 - b0, 32, 56 - ZA]).translate([b0, -16, ZA]) + toX(zc(16, b0, b1)) + Manifold.cube([b1 - b0, 62, 6]).translate([b0, -31, 50])
    return (m - toX(zc(9.1, b0 - 1, b1 + 1))) ^ Manifold.cube([200, 200, 56]).translate([0, -100, 0])
def sleeve(f0, f1, s0, s1):
    return toX(zc(12, f0, f1) + zc(9, min(s0, s1), max(s0, s1)) - zc(6.2, min(f0, s0) - 1, max(f1, s1) + 1))
def scene(ex=0.0):
    S = []
    S.append((tm(Manifold.cube([6, 72, 42.5]).translate([82, -36, 13.5])), GREY, 1))           # LD05 plate
    S.append((tm(toX(zc(18.5, 20, 82)).translate([0, 0, -7])), (0.6, 0.6, 0.63), 1))                              # motor
    S.append((tm(toX(zc(3, 82, 96))), (0.8, 0.8, 0.82), 1))                                    # shaft
    S.append((tm(block(115.7, 127.7)), GREY, 1)); S.append((tm(block(141.2, 153.2)), GREY, 1))
    S.append((tm(sleeve(117.1, 118.6, 118.6, 127.7)), (0.95, 0.75, 0.3), 1))
    S.append((tm(sleeve(150.3, 151.8, 141.2, 150.3)), (0.95, 0.75, 0.3), 1))
    S.append((tm(toX(A).translate([-ex * 0.0, 0, 0])), BLUE, 1))
    S.append((tm(toX(B).translate([ex, 0, 0])), BLUE2, 1))
    w = P['wheel_inner'] + 2 * ex
    tire = trimesh.creation.annulus(r_min=30, r_max=42.5, height=38, sections=64)
    tire.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0])); tire.apply_translation([w + 19, 0, ZA])
    S.append((tire, DARK, 0.3))
    xh = P['wheel_inner'] + P['hex_open_from_inner'] + 2 * ex
    disc = tm(toX(zc(30, xh, xh + 6) - hexprism(12.0, 8, xh - 1)))
    S.append((disc, (0.45, 0.55, 0.75), 0.55))
    S.append((tm(Manifold.cube([150, 200, 10]).translate([0, -100, 56])), WALL, 0.25))           # deck (to x=156)
    S.append((tm(toX(zc(3.5, xh + 6 + ex, xh + 9 + ex) + zc(2, xh + 6 + ex - 14, xh + 6 + ex))), GOLD, 1))
    return S
fig = plt.figure(figsize=(16, 10), dpi=110)
for j, (ex, el, az, t) in enumerate([(30, 20, -60, '분해: 모터 → LD20A(파랑, 긴 축) → 부싱 블록 LD06·슬리브 LD09(기존) → LD20B(청록) → 바퀴 → M4 볼트'),
                                       (0, 20, -60, '조립 완료: 바퀴 중심 x = 190 (데크는 반투명)'),
                                       (0, -2, -90, '앞에서 본 모습 (바닥 z=0, 축 높이 42.5)')]):
    ax = fig.add_subplot(2, 2, j + 1) if j < 2 else fig.add_subplot(2, 1, 2)
    ms = [(t_.vertices, t_.faces, c, a) for t_, c, a in scene(ex)]
    ax.imshow(render(ms, el, az, 900 if j < 2 else 1700, 420 if j < 2 else 380)); ax.axis('off'); ax.set_title(t, fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(OUT, '02_긴허브_조립.png')); plt.close(fig)
# parts sheet with half sections
fig = plt.figure(figsize=(15, 8), dpi=110)
info = json.load(open(os.path.join(OUT, 'manifest_long_hub.json')))
for i, (k, m, z0, t) in enumerate([('LD20A_Drive_Shaft_D6', A, P['x_start'], 'LD20A 긴 축 ×2 (모터 쪽)'), ('LD20B_Wheel_Hub_Hex12', B, P['x_nose'], 'LD20B 바퀴 허브 ×2 (바퀴 쪽)')]):
    mm = m.translate([0, 0, -z0])
    ax = fig.add_subplot(1, 4, 2 * i + 1); t_ = tm(mm)
    ax.imshow(render([(t_.vertices, t_.faces, BLUE if i == 0 else BLUE2, 1)], 20, -60, 420, 700)); ax.axis('off')
    sz = info[k]['size_mm']; ax.set_title(f"{t}\n{sz[0]:g}×{sz[1]:g}×{sz[2]:g} mm (출력 방향)", fontsize=11)
    ax = fig.add_subplot(1, 4, 2 * i + 2); h = tm(mm ^ box(-20, -20, -5, 0, 20, 120))
    ax.imshow(render([(h.vertices, h.faces, BLUE if i == 0 else BLUE2, 1)], 8, 15, 420, 700)); ax.axis('off')
    ax.set_title('반 잘라 본 단면' + ('\n아래 6mm D구멍·M3 무두볼트 2개, 위 육각 키' if i == 0 else '\n아래 육각 키 홈·M3 가로볼트, 위 M4 너트·12 육각'), fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(OUT, '03_긴허브_부품.png')); plt.close(fig)
