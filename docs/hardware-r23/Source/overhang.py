"""First-layer / unsupported-overhang scan on exported STLs (print orientation)."""
import numpy as np, glob, struct, os, sys, json
def read_stl(fn):
    d = open(fn, 'rb').read()
    n = struct.unpack('<I', d[80:84])[0]
    if 84 + n * 50 != len(d):
        V = [[float(x) for x in l.split()[1:]] for l in d.decode().splitlines() if l.strip().startswith('vertex')]
        return np.array(V).reshape(-1, 3, 3)
    a = np.frombuffer(d[84:84 + n * 50], dtype=np.dtype([('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')]))
    return a['v'].reshape(-1, 3, 3).astype(float)
man = json.load(open(sys.argv[1] + '/manifest.json'))
rows = []
for fn in sorted(glob.glob(sys.argv[1] + '/*/STL/*.stl')):
    T = read_stl(fn); nm = os.path.basename(fn)[:-4]
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A = 0.5 * np.linalg.norm(N, axis=1)
    nz = N[:, 2] / (2 * A + 1e-12); zc = T[:, :, 2].mean(1)
    down = (nz < -0.87) & (zc > 0.15)          # faces steeper than 60 deg from vertical, above the bed
    low = down & (zc < 2.0)                     # starting within 2 mm of the bed: first-layer step
    note = man.get(nm, {}).get('note', '')
    rows.append((nm, A[down].sum(), A[low].sum(), note))
for nm, a, l, note in rows:
    flag = 'LOW-STEP' if l > 20 else ''
    print(f"{nm:38s} overhang {a:8.0f} mm2  near-bed {l:6.0f}  {flag:8s} {note[:60]}")
