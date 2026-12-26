"""Assembly renders + assembly 3MF (for Fusion 360 'Insert Mesh')."""
import sys, os, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import assembly as A, parts_upper as Uu
from mesh import write_3mf
plt.rcParams['font.family'] = 'Noto Sans CJK JP'
OUT = sys.argv[1] if len(sys.argv) > 1 else 'PhotoBuddy_CAD_R21_3/Assembly'
os.makedirs(OUT, exist_ok=True)


def get(n):
    d = np.load(f'{A.CACHE}/{n}.npz')
    return d['v'][d['f']]


COL = {'deck': '#9bb7e0', 'mount': '#e07b00', 'blk': '#2a9d8f', 'bear': '#555', 'motor': '#d33', 'shaft': '#333',
       'bolt': '#777', 'wheel': '#222', 'LD07': '#8a2be2', 'LD08': '#2a9d8f', 'LD09': '#2a9d8f', 'LD10': '#6a4',
       'tray': '#f2c14e', 'guard': '#f2c14e', 'battery': '#e9d48a', 'bts': '#b55', 'caster': '#666', 'fork': '#666',
       'csp': '#666', 'cwheel': '#444',
       'base': '#7a8ca8', 'top': '#7a8ca8', 'bbL': '#9bb7e0', 'bbU': '#9bb7e0', 'rack': '#e07b00', 'rod': '#999',
       'collar': '#b00', 'limit': '#444', 'pulley': '#2a9d8f', 'carriage': '#2f6fdf', 'bush': '#ddd',
       'lift_servo': '#222', 'lock_servo': '#222', 'pan_servo': '#222', 'tilt_servo': '#222', 'pan_bracket': '#6a4',
       'gear': '#d33', 'lift_adapter': '#d33', 'lock_adapter': '#8a2be2', 'carrier': '#8a2be2', 'pin': '#333',
       'pan_yoke': '#6a4', 'tilt_adapter': '#6a4', 'tray_cam': '#6a4', 'camera': '#0a0', 'cw': '#2a9d8f'}


def colour(lab):
    for k, c in COL.items():
        if lab.startswith(k) or k in lab:
            return c
    return '#888'


def draw(ax, items, view, title, maxtri=5000, alpha=0.75):
    allp = []
    for lab, T in items:
        n = len(T)
        idx = np.random.default_rng(0).choice(n, min(n, maxtri), replace=False)
        ax.add_collection3d(Poly3DCollection(T[idx], facecolor=colour(lab), edgecolor='none', alpha=alpha))
        allp.append(T.reshape(-1, 3))
    P = np.vstack(allp); lo, hi = P.min(0), P.max(0); r = (hi - lo).max() / 2; m = (hi + lo) / 2
    ax.set_xlim(m[0] - r, m[0] + r); ax.set_ylim(m[1] - r, m[1] + r); ax.set_zlim(m[2] - r, m[2] + r)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(*view); ax.set_title(title, fontsize=11)
    ax.set_xlabel('x'); ax.set_ylabel('y'); ax.set_zlabel('z')


def upper_items(G, q, pan=0, tilt=0, lock=True):
    S = A.upper_pose(G, q, pan, tilt, lock)
    return S['fixed'] + S['moving'] + S['cw']


if __name__ == '__main__':
    import pickle
    G = A.upper_assembly(get)
    fig = plt.figure(figsize=(18, 8))
    for k, q in enumerate((0, 100, 200)):
        ax = fig.add_subplot(1, 3, k + 1, projection='3d')
        draw(ax, upper_items(G, q), (18, -55), f'카메라 승강부  q = {q} mm  (렌즈 z = {Uu.zs(q) + 110:.0f})')
    fig.tight_layout(); fig.savefig(f'{OUT}/Camera_Lift_q0_q100_q200.png', dpi=100); plt.close(fig)
    fig = plt.figure(figsize=(16, 8))
    ax = fig.add_subplot(1, 2, 1, projection='3d'); draw(ax, upper_items(G, 100, 30, 20), (25, 210), '뒤에서 본 모습 (팬 30°, 틸트 20°)')
    ax = fig.add_subplot(1, 2, 2, projection='3d')
    sub = [(a, t) for a, t in upper_items(G, 100) if a in ('carriage', 'gear', 'lift_adapter', 'lift_servo', 'rack', 'lock_servo', 'lock_adapter', 'carrier', 'pin', 'bbL', 'bbU')]
    draw(ax, sub, (12, 20), '구동부 확대: 섹터기어-고정 랙, 잠금 핀')
    fig.tight_layout(); fig.savefig(f'{OUT}/Camera_Lift_detail.png', dpi=100); plt.close(fig)
    L = A.lower_assembly(get)
    items = L['static'] + [(f'{a}', t) for a, t in L['rot_R'] + L['rot_L']] + L['caster_swivel'] + L['caster_wheel']
    fig = plt.figure(figsize=(18, 8))
    ax = fig.add_subplot(1, 2, 1, projection='3d'); draw(ax, items, (28, -60), '하단 구동부')
    ax = fig.add_subplot(1, 2, 2, projection='3d')
    sub = [(a, t) for a, t in items if not a.startswith(('deck', 'tray', 'guard', 'battery'))]
    draw(ax, sub, (-25, -100), '아래에서 본 구동 축 (데크·배터리 숨김)')
    fig.tight_layout(); fig.savefig(f'{OUT}/Lower_Drive.png', dpi=100); plt.close(fig)
    # assembly 3MF (meshes in place)
    def objs(items):
        out = []
        for lab, T in items:
            v = T.reshape(-1, 3); f = np.arange(len(v)).reshape(-1, 3)
            uv, inv = np.unique(np.round(v, 4), axis=0, return_inverse=True)
            out.append((lab, uv, inv.reshape(-1, 3), None))
        return out
    write_3mf(f'{OUT}/Camera_Lift_Assembly_q100.3mf', objs(upper_items(G, 100)), 'Camera lift q=100')
    write_3mf(f'{OUT}/Lower_Drive_Assembly.3mf', objs(items), 'Lower drive')
    print('ok')
