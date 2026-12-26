"""Nut-pocket insertion check: can a nut reach each Hex pocket from outside by a straight slide?"""
import sys, os, json, time, numpy as np
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); os.chdir(SRC)
import sdf
from scipy.ndimage import map_coordinates
sdf.Part.COARSE = float(os.environ.get('COARSE', '0.25'))
mods = sys.argv[2].split(',')
only = sys.argv[3].split(',') if len(sys.argv) > 3 and sys.argv[3] else None
NUT_T = {6.4: 2.4, 7.9: 3.2, 8.2: 4.0, 13.25: 6.5}
def nut_t(af):
    k = min(NUT_T, key=lambda a: abs(a - af)); return NUT_T[k] if abs(k - af) < 0.6 else 0.4 * af
def air(part, P):
    idx = ((P - part.lo) / part.h).T
    v = map_coordinates(part.F, idx, order=1, mode='constant', cval=1e3)
    return v > -0.03
def nut_pts(af, t):
    a = af - 0.35; R = a / np.sqrt(3)
    g = np.linspace(-R, R, 9); X, Y = np.meshgrid(g, g); X, Y = X.ravel(), Y.ravel()
    ok = np.ones_like(X, bool)
    for k in range(3):
        ang = k * np.pi / 3
        ok &= np.abs(X * np.cos(ang) + Y * np.sin(ang)) <= a / 2
    X, Y = X[ok], Y[ok]
    pts = [np.c_[X, Y, np.full_like(X, z)] for z in (0.1, t / 2, t - 0.1)]
    return np.vstack(pts)
def check(part, hx):
    R, t = hx.R, hx.t
    T = nut_t(hx.af); L = nut_pts(hx.af, T)
    rot = np.array([[np.cos(hx.rot), -np.sin(hx.rot), 0], [np.sin(hx.rot), np.cos(hx.rot), 0], [0, 0, 1]])
    ax = R @ np.array([0, 0, 1.0])
    lo, hi = part.lo, part.lo + (np.array(part.F.shape) - 1) * part.h
    diag = np.linalg.norm(hi - lo)
    dirs = [ax, -ax] + [s * e for e in np.eye(3) for s in (1, -1)]
    starts = np.arange(hx.z0, max(hx.z0, hx.z1 - T) + 1e-6, 0.5)
    seated = False
    for z in starts:
        P = ((L + [0, 0, z]) @ rot.T) @ R.T + t
        if not air(part, P).all():
            continue
        seated = True
        for d in dirs:
            ok = True; s = 0.0
            while s < diag:
                s += 0.3
                Q = P + d * s
                if (Q < lo).all(1).any() and False: pass
                inside_box = ((Q >= lo) & (Q <= hi)).all(1)
                if not inside_box.any():
                    break
                if not air(part, Q).all():
                    ok = False; break
            if ok:
                return dict(ok=True, seat_z=round(float(z), 2), dir=np.round(d, 2).tolist())
    # two-leg path: slide out along the pocket axis up to 40 mm, then any world direction
    for z in starts:
        P = ((L + [0, 0, z]) @ rot.T) @ R.T + t
        if not air(part, P).all():
            continue
        for d1 in (ax, -ax):
            s1 = 0.0
            while s1 < 40:
                s1 += 0.5
                Q1 = P + d1 * s1
                if not air(part, Q1).all():
                    break
                for d in [s * e for e in np.eye(3) for s in (1, -1)]:
                    ok = True; s = 0.0
                    while s < diag:
                        s += 0.3
                        Q = Q1 + d * s
                        if not ((Q >= lo) & (Q <= hi)).all(1).any():
                            break
                        if not air(part, Q).all():
                            ok = False; break
                    if ok:
                        return dict(ok=True, two_leg=True, leg1=round(s1, 1), dir1=np.round(d1, 2).tolist(), dir=np.round(d, 2).tolist())
    return dict(ok=False, seated=seated)
res = []
for m in mods:
    mod = __import__(m)
    for key, fac in mod.factories():
        if only and key not in only: continue
        t0 = time.time()
        for part in fac():
            hexes = [p for op, p in part.ops if op == 'sub' and isinstance(p, sdf.Hex)]
            for i, hx in enumerate(hexes):
                r = check(part, hx)
                c = (hx.R @ np.array([0, 0, (hx.z0 + hx.z1) / 2]) + hx.t)
                r.update(part=part.name, i=i, af=hx.af, depth=round(hx.z1 - hx.z0, 2), center=np.round(c, 1).tolist(),
                         axis=np.round(hx.R @ [0, 0, 1.0], 2).tolist())
                res.append(r)
                print(('OK  ' if r['ok'] else 'FAIL'), part.name, i, 'af', hx.af, 'c', r['center'], 'ax', r['axis'], r.get('dir', ''), '' if r['ok'] else ('seated' if r.get('seated') else 'NOT SEATABLE'), flush=True)
        print('#', key, round(time.time() - t0, 1), 's', flush=True)
json.dump(res, open(os.environ.get('OUT', os.path.join(SRC, 'out', 'nut_check.json')), 'w'), indent=1)
