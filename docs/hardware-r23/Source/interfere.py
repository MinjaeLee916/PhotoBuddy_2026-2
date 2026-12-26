import sys, numpy as np, json

from stlkit import load_stl, weld, shells, signed_volume
from voxel import voxelize


def split(path):
    tri = load_stl(path)
    v, f = weld(tri)
    roots = shells(f, len(v))
    out = []
    for r in np.unique(roots):
        t = tri[roots == r]
        out.append(t)
    return out


def overlap(ta, tb, h=0.5):
    la, ha = ta.reshape(-1, 3).min(0), ta.reshape(-1, 3).max(0)
    lb, hb = tb.reshape(-1, 3).min(0), tb.reshape(-1, 3).max(0)
    lo, hi = np.maximum(la, lb), np.minimum(ha, hb)
    if (hi - lo <= 0).any():
        return 0.0, None
    shape = tuple(np.maximum(np.ceil((hi - lo) / h).astype(int), 1))
    va = voxelize(ta, lo, h, shape)
    if not va.any():
        return 0.0, None
    vb = voxelize(tb, lo, h, shape)
    both = va & vb
    n = int(both.sum())
    if n == 0:
        return 0.0, None
    idx = np.argwhere(both)
    pts = lo + (idx + 0.5) * h
    return n * h ** 3, (pts.min(0).round(1).tolist(), pts.max(0).round(1).tolist())


if __name__ == '__main__':
    path = sys.argv[1]
    skip = set(json.loads(sys.argv[2])) if len(sys.argv) > 2 else set()
    h = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
    sh = split(path)
    for i in range(len(sh)):
        for j in range(i + 1, len(sh)):
            if i in skip or j in skip:
                continue
            vol, box = overlap(sh[i], sh[j], h)
            if vol > 0:
                print(f'{i:2d} x {j:2d}: {vol:9.2f} mm3  region {box}')
