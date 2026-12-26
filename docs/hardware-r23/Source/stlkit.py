"""Minimal numpy STL toolkit: load, weld, manifold check, shells, volume, point-in-mesh."""
import numpy as np, struct, os


def load_stl(path):
    with open(path, 'rb') as f:
        data = f.read()
    if len(data) >= 84:
        n = struct.unpack('<I', data[80:84])[0]
        if 84 + 50 * n == len(data):
            dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
            arr = np.frombuffer(data, dtype=dt, count=n, offset=84)
            return arr['v'].astype(np.float64)
    # ascii
    txt = data.decode('utf-8', 'ignore').split()
    vs = []
    i = 0
    while i < len(txt):
        if txt[i] == 'vertex':
            vs.append([float(txt[i + 1]), float(txt[i + 2]), float(txt[i + 3])])
            i += 4
        else:
            i += 1
    return np.array(vs, dtype=np.float64).reshape(-1, 3, 3)


def weld(tri, dec=4):
    flat = np.round(tri.reshape(-1, 3), dec)
    uniq, inv = np.unique(flat, axis=0, return_inverse=True)
    return uniq, inv.reshape(-1, 3)


def edge_stats(faces):
    e = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    directed = e.copy()
    es = np.sort(e, axis=1)
    _, cnt = np.unique(es, axis=0, return_counts=True)
    # orientation: each directed edge should appear once
    _, dcnt = np.unique(directed, axis=0, return_counts=True)
    return {
        'edges': int(len(cnt)),
        'boundary': int((cnt == 1).sum()),
        'nonmanifold': int((cnt > 2).sum()),
        'bad_orient': int((dcnt > 1).sum()),
    }


def shells(faces, nverts):
    parent = np.arange(nverts)

    def find(x):
        root = x
        while parent[root] != root:
            root = parent[root]
        while parent[x] != root:
            parent[x], x = root, parent[x]
        return root

    for a, b, c in faces:
        ra, rb, rc = find(a), find(b), find(c)
        parent[rb] = ra
        parent[find(rc)] = ra
    roots = np.array([find(f[0]) for f in faces])
    return roots


def signed_volume(tri):
    return float(np.einsum('ij,ij->i', tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6.0)


def analyze(path):
    tri = load_stl(path)
    v, f = weld(tri)
    st = edge_stats(f)
    roots = shells(f, len(v))
    shell_info = []
    for r in np.unique(roots):
        t = tri[roots == r]
        shell_info.append({'faces': int(len(t)), 'vol': signed_volume(t),
                           'min': t.reshape(-1, 3).min(0).round(3).tolist(),
                           'max': t.reshape(-1, 3).max(0).round(3).tolist()})
    shell_info.sort(key=lambda s: -abs(s['vol']))
    lo, hi = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0)
    return {'faces': int(len(tri)), 'bbox_min': lo.round(3).tolist(), 'bbox_max': hi.round(3).tolist(),
            'size': (hi - lo).round(3).tolist(), 'volume': signed_volume(tri), **st,
            'shells': shell_info}


def point_in_mesh(tri, pts, direction=(0.5773, 0.5774, 0.5775)):
    """Ray-parity test (Moller-Trumbore), vectorised over triangles, loop over points in chunks."""
    d = np.array(direction, dtype=np.float64)
    d /= np.linalg.norm(d)
    v0, e1, e2 = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    pvec = np.cross(d, e2)
    det = np.einsum('ij,ij->i', e1, pvec)
    ok = np.abs(det) > 1e-12
    v0, e1, e2, pvec, det = v0[ok], e1[ok], e2[ok], pvec[ok], det[ok]
    inv = 1.0 / det
    res = np.zeros(len(pts), dtype=bool)
    for i, p in enumerate(pts):
        t = p - v0
        u = np.einsum('ij,ij->i', t, pvec) * inv
        m = (u >= 0) & (u <= 1)
        if not m.any():
            continue
        q = np.cross(t[m], e1[m])
        vv = (q @ d) * inv[m]
        m2 = (vv >= 0) & (u[m] + vv <= 1)
        tt = np.einsum('ij,ij->i', q[m2], e2[m][m2]) * inv[m][m2]
        res[i] = (tt > 1e-9).sum() % 2 == 1
    return res
