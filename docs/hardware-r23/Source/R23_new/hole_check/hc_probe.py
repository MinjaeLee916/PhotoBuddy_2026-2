import sys, pickle, numpy as np, trimesh, json
sys.path.insert(0, '/tmp/r23/work')
from holes import find_holes, is_through
P = pickle.load(open('/tmp/r23/data/scene.pkl', 'rb'))
H = '/mnt/project-files/hw_r22/'
S = H + 'assembly_check_2026-12-12_v2/STL_Print/'
pairs = {
 'LD21L_front_ext': H+'front_ext_2026-12-12/LD21L_Front_Extension_L.stl',
 'LD21R_front_ext': H+'front_ext_2026-12-12/LD21R_Front_Extension_R.stl',
 'PB19-F_rod_foot_L': S+'PB19-F_Rod_Foot_L.stl', 'PB19-F_rod_foot_R': S+'PB19-F_Rod_Foot_R.stl',
 'PB19-T_rod_saddle_L': S+'PB19-T_Rod_Saddle_L.stl', 'PB19-T_rod_saddle_R': S+'PB19-T_Rod_Saddle_R.stl',
 'PB20-M_monitor_cradle': S+'PB20-M_Monitor_Cradle_Portrait.stl', 'PB20-P_printer_shelf': S+'PB20-P_Printer_Shelf.stl',
 'LD17b_BTS_stand_L': S+'LD17b_rev2_BTS7960_Stand_x2.stl', 'LD17b_BTS_stand_R': S+'LD17b_rev2_BTS7960_Stand_x2.stl',
 'LD20A_shaft_L': H+'wheel_hub_2026-12-12/LD20A_Drive_Shaft_D6.stl', 'LD20B_hub_L': H+'wheel_hub_2026-12-12/LD20B_Wheel_Hub_Hex12.stl',
 'LD20A_shaft_R': H+'wheel_hub_2026-12-12/LD20A_Drive_Shaft_D6.stl', 'LD20B_hub_R': H+'wheel_hub_2026-12-12/LD20B_Wheel_Hub_Hex12.stl',
}
# exclude body walls etc from blockers? keep all, but report names
names = list(P.keys())
Vs, Fs, owner = [], [], []
off = 0
for i, k in enumerate(names):
    V, F = P[k]; Vs.append(V); Fs.append(F + off); owner += [i]*len(F); off += len(V)
ALL = trimesh.Trimesh(np.vstack(Vs), np.vstack(Fs), process=False); owner = np.array(owner)

def kabsch(A, B):
    ca, cb = A.mean(0), B.mean(0)
    Hm = (A-ca).T @ (B-cb); U, s, Vt = np.linalg.svd(Hm)
    d = np.sign(np.linalg.det(Vt.T @ U.T)); D = np.diag([1, 1, d])
    R = Vt.T @ D @ U.T; t = cb - R @ ca
    return R, t, np.sqrt(((A @ R.T + t - B)**2).sum(1).mean()), d

from scipy.spatial import cKDTree
import itertools
def register(A, B):
    """rigid (or mirrored) A->B without correspondences: PCA starts + ICP."""
    tb = cKDTree(B); best = None
    ca, cb = A.mean(0), B.mean(0)
    ea = np.linalg.eigh(np.cov((A-ca).T))[1]; eb = np.linalg.eigh(np.cov((B-cb).T))[1]
    for perm in itertools.permutations(range(3)):
        for sg in itertools.product((1, -1), repeat=3):
            Ea = ea[:, perm] * sg
            R = eb @ Ea.T; t = cb - R @ ca
            mir = np.linalg.det(R) < 0
            for it in range(30):
                X = A @ R.T + t; d, j = tb.query(X)
                if d.mean() < 1e-3: break
                Hm = (A - A.mean(0)).T @ (B[j] - B[j].mean(0)); U, sv, Vt = np.linalg.svd(Hm)
                D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
                R = Vt.T @ D @ U.T; t = B[j].mean(0) - R @ A.mean(0)
            X = A @ R.T + t; d, j = tb.query(X)
            # also reverse direction
            d2, _ = cKDTree(X).query(B)
            sc = max(d.max(), d2.max())
            if best is None or sc < best[0]: best = (sc, R, t, np.linalg.det(R) < 0)
            if sc < 0.01: return best[1], best[2], best[0], best[3]
    return best[1], best[2], best[0], best[3]

def ray_hits(o, d, L=80):
    loc, ri, ti = ALL.ray.intersects_location(o, np.tile(d, (len(o), 1)), multiple_hits=True)
    res = []
    for p, r, t in zip(loc, ri, ti):
        s = (p - o[r]) @ d
        if 0 < s < L: res.append((s, names[owner[t]], r))
    return res

def ring(c, ax, r, n=8):
    a = np.array([1.0, 0, 0]) if abs(ax[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(ax, a); u /= np.linalg.norm(u); v = np.cross(ax, u)
    return np.array([c + r*(np.cos(q)*u + np.sin(q)*v) for q in np.linspace(0, 2*np.pi, n, endpoint=False)])

def intervals(hits, nr):
    """per part: [smin, smax] along axis"""
    d = {}
    for s, nm, r in hits:
        a = d.setdefault(nm, [s, s, set()]); a[0] = min(a[0], s); a[1] = max(a[1], s); a[2].add(r)
    return d

report = {}
for k, f in pairs.items():
    loc = trimesh.load(f)
    V, F = P[k]
    R, t, rms, mir = register(np.asarray(loc.vertices), np.asarray(V))
    gs = [g for g in find_holes(loc) if g['kind'] in ('round', 'hex') and g['n'] >= 2]
    rows = []
    for g in gs:
        if g['kind'] == 'round' and not (2.2 <= g['size'] <= 9.0): continue
        ax_l = np.zeros(3); ax_l[g['ax']] = 1
        lo, hi = loc.bounds
        c0 = g['c'].copy(); c0[g['ax']] = (g['h0'] + g['h1'] + 0.5)/2
        c = R @ c0 + t; ax = R @ ax_l
        row = dict(kind=g['kind'], size=round(g['size'], 2), len=round(g['len'], 1), c=np.round(c, 1).tolist(), ax=np.round(ax, 3).tolist())
        if g['kind'] == 'round':
            rb = {2.49: 1.2}.get(round(g['size'], 2), None)
            rb = 1.9 if g['size'] > 4 else (1.4 if g['size'] > 3 else 1.1)
            rw = g['size']/2 + 2.0
            for sgn, tag in ((1, 'pos'), (-1, 'neg')):
                d = ax*sgn
                hb = intervals(ray_hits(ring(c, ax, rb), d), 8)
                hw = intervals(ray_hits(ring(c, ax, rw), d), 8)
                row[tag] = dict(block={n: [round(a[0], 1), round(a[1], 1)] for n, a in hb.items() if n != k},
                                around={n: [round(a[0], 1), round(a[1], 1)] for n, a in hw.items() if n != k})
        rows.append(row)
    report[k] = dict(file=f.split('/')[-1], rms=float(round(rms, 4)), mirrored=bool(mir), holes=rows)
    print(f'== {k}  ({f.split("/")[-1]}) rms={rms:.4f} mir={mir}')
    for r in rows:
        s = f"  {r['kind']:5s} {r['size']:5.2f} len{r['len']:5.1f} c={r['c']} ax={r['ax']}"
        if 'pos' in r:
            for tag in ('pos', 'neg'):
                b = r[tag]['block']; a = r[tag]['around']
                thru = [n for n in a if n not in b]
                s += f"\n      {tag}: passes-through={ {n: a[n] for n in thru} } blocked={b}"
        print(s)
json.dump(report, open('/tmp/r23/holes/probe.json', 'w'), indent=1)
