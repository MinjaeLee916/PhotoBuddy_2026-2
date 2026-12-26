"""Meshing, quadric decimation, checks and STL/3MF output."""
import numpy as np, struct, zipfile, io
from scipy import sparse
from skimage import measure


# ------------------------------------------------------------------ meshing
def mesh_part(part):
    F = part.F
    if not (F < 0).any():
        raise ValueError(f'{part.name}: empty solid')
    for ax in range(3):
        for end in (0, -1):
            sl = [slice(None)] * 3
            sl[ax] = end
            if (F[tuple(sl)] < 0).any():
                raise ValueError(f'{part.name}: solid touches grid boundary on axis {"xyz"[ax]} {"min" if end == 0 else "max"} - enlarge bbox')
    v, f, _, _ = measure.marching_cubes(F, 0.0, spacing=(part.h,) * 3, allow_degenerate=False)
    v = v + part.lo
    f = f.astype(np.int64)
    if signed_volume(v, f) < 0:
        f = f[:, ::-1]
    v, f = clean(v, f)
    return v, f


def signed_volume(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    return float(np.einsum('ij,ij->i', a, np.cross(b, c)).sum() / 6.0)


def clean(v, f):
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    used = np.unique(f)
    remap = -np.ones(len(v), np.int64)
    remap[used] = np.arange(len(used))
    return v[used], remap[f]


def edges_of(f):
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    return e


def check(v, f):
    e = edges_of(f)
    es = np.sort(e, 1)
    _, cnt = np.unique(es, axis=0, return_counts=True)
    _, dcnt = np.unique(e, axis=0, return_counts=True)
    # shells
    n = len(v)
    A = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n))
    ncomp, lab = sparse.csgraph.connected_components(A, directed=False)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    return {'tris': int(len(f)), 'verts': int(n), 'boundary': int((cnt == 1).sum()),
            'nonmanifold': int((cnt > 2).sum()), 'bad_orient': int((dcnt > 1).sum()),
            'shells': int(ncomp), 'volume_cm3': round(signed_volume(v, f) / 1000, 3),
            'min_area': float(area.min()),
            'bbox': [np.round(v.min(0), 3).tolist(), np.round(v.max(0), 3).tolist()]}


# ---------------------------------------------------------------- decimation
def _face_quadrics(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    nrm = np.cross(b - a, c - a)
    ar = np.linalg.norm(nrm, axis=1)
    nrm = nrm / np.maximum(ar, 1e-18)[:, None]
    d = -np.einsum('ij,ij->i', nrm, a)
    p = np.column_stack([nrm, d])
    K = p[:, :, None] * p[:, None, :]
    Q = np.zeros((len(v), 4, 4))
    for k in range(3):
        np.add.at(Q, f[:, k], K)
    return Q, nrm


def decimate(v, f, tol=0.02, max_iter=200, min_faces=200, rounds=6, verbose=False):
    v = v.astype(np.float64).copy()
    f = f.copy()
    tol2 = tol * tol
    rng = np.random.default_rng(1)
    for it in range(max_iter):
        n = len(v)
        if len(f) <= min_faces:
            break
        Q, fn = _face_quadrics(v, f)
        e = np.unique(np.sort(edges_of(f), 1), axis=0)
        i, j = e[:, 0], e[:, 1]
        E = len(e)
        cands = np.stack([v[i], v[j], (v[i] + v[j]) / 2])  # (3,E,3)
        costs = np.empty((3, E))
        CH = 200000
        for s0 in range(0, E, CH):
            s1 = min(E, s0 + CH)
            Qe = Q[i[s0:s1]] + Q[j[s0:s1]]
            for k in range(3):
                ph = np.column_stack([cands[k, s0:s1], np.ones(s1 - s0)])
                costs[k, s0:s1] = np.einsum('ni,nij,nj->n', ph, Qe, ph)
            del Qe
        costs[costs > tol2] = np.inf
        A = sparse.coo_matrix((np.ones(E * 2), (np.r_[i, j], np.r_[j, i])), shape=(n, n)).tocsr()
        A.data[:] = 1
        A2 = (A @ A).tocsr()
        common = np.asarray(A2[i, j]).ravel()
        costs[:, common != 2] = np.inf
        noise = rng.random(E) * 1e-12
        locked = np.zeros(n, bool)
        acc_e, acc_p = [], []
        nrej = 0
        # face incidence for fold tests
        m = len(f)
        for r in range(rounds):
            k = np.argmin(costs, 0)
            cbest = costs[k, np.arange(E)]
            elig = np.isfinite(cbest) & ~locked[i] & ~locked[j]
            if not elig.any():
                break
            pri = np.where(elig, cbest + noise, np.inf)
            vmin = np.full(n, np.inf)
            np.minimum.at(vmin, i, pri); np.minimum.at(vmin, j, pri)
            # locked vertices act as blockers for their neighbours too
            ring = vmin.copy()
            np.minimum.at(ring, i, vmin[j]); np.minimum.at(ring, j, vmin[i])
            win = elig & (pri <= ring[i]) & (pri <= ring[j])
            # neighbour of a locked vertex may not collapse (would touch an accepted face)
            nb_locked = np.zeros(n, bool)
            li = locked[i] | locked[j]
            nb_locked[i[locked[j]]] = True; nb_locked[j[locked[i]]] = True
            win &= ~nb_locked[i] & ~nb_locked[j]
            widx = np.flatnonzero(win)
            if len(widx) == 0:
                break
            P = cands[k[widx], widx]
            owner = -np.ones(n, np.int64)
            owner[i[widx]] = np.arange(len(widx)); owner[j[widx]] = np.arange(len(widx))
            fo = owner[f]
            fa = np.flatnonzero((fo >= 0).any(1))
            ff = f[fa]
            w = np.max(fo[fa], 1)
            ei, ej = i[widx][w], j[widx][w]
            keep = ~((ff == ei[:, None]).any(1) & (ff == ej[:, None]).any(1))
            fa, ff, w = fa[keep], ff[keep], w[keep]
            newpos = v[ff].copy()
            ow = owner[ff]
            mv = ow >= 0
            newpos[mv] = P[ow[mv]]
            a, b, c = newpos[:, 0], newpos[:, 1], newpos[:, 2]
            nn = np.cross(b - a, c - a)
            na = np.linalg.norm(nn, axis=1)
            dot = np.einsum('ij,ij->i', nn, fn[fa]) / np.maximum(na, 1e-18)
            bad = (dot < 0.2) | (na < 1e-10)
            badw = np.zeros(len(widx), bool)
            badw[np.unique(w[bad])] = True
            # rejected: drop that candidate position, retry next round
            rej = widx[badw]
            costs[k[rej], rej] = np.inf
            nrej += len(rej)
            good = widx[~badw]
            if len(good):
                acc_e.append(good); acc_p.append(P[~badw])
                # lock 1-ring of accepted edges
                vs = np.r_[i[good], j[good]]
                locked[vs] = True
                nbr = A[vs].indices
                locked[nbr] = True
        if not acc_e:
            break
        good = np.concatenate(acc_e); Pg = np.concatenate(acc_p)
        wi, wj = i[good], j[good]
        v[wi] = Pg
        remap = np.arange(n)
        remap[wj] = wi
        f = remap[f]
        f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        v, f = clean(v, f)
        if verbose:
            print(it, 'acc', len(good), 'rej', nrej, 'faces', len(f))
        if len(good) < max(5, 0.002 * n):
            break
    return v, f


# --------------------------------------------------------------------- output
def quantize_clean(v, f, decimals=4):
    """Round to the precision the files store (3MF text 1e-4 mm; float32 STL is finer), weld
    vertices that become identical and drop the triangles that collapse to zero area. Without
    this a few sliver triangles turn degenerate in the written STL (12/4 package check)."""
    q = np.round(np.asarray(v, float), decimals)
    u, inv = np.unique(q, axis=0, return_inverse=True)
    g = inv.reshape(-1)[np.asarray(f)]
    keep = (g[:, 0] != g[:, 1]) & (g[:, 1] != g[:, 2]) & (g[:, 0] != g[:, 2])
    g = g[keep]
    used, remap = np.unique(g, return_inverse=True)
    return u[used], remap.reshape(-1, 3)


def write_stl(path, v, f, name='part'):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    nrm = np.cross(b - a, c - a)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-18)[:, None]
    dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    arr = np.zeros(len(f), dt)
    arr['n'] = nrm; arr['v'] = np.stack([a, b, c], 1)
    with open(path, 'wb') as fh:
        fh.write(name.encode()[:80].ljust(80, b' '))
        fh.write(struct.pack('<I', len(f)))
        fh.write(arr.tobytes())


def write_3mf(path, objects, title='PhotoBuddy'):
    """objects: list of (name, v, f, transform 3x4 or None). Coordinates mm."""
    out = io.StringIO()
    out.write('<?xml version="1.0" encoding="UTF-8"?>\n')
    out.write('<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n')
    out.write(f'<metadata name="Title">{title}</metadata>\n<resources>\n')
    for k, (name, v, f, T) in enumerate(objects, 1):
        out.write(f'<object id="{k}" name="{name}" type="model"><mesh><vertices>\n')
        out.write(''.join(f'<vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>\n' for x, y, z in v))
        out.write('</vertices><triangles>\n')
        out.write(''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>\n' for a, b, c in f))
        out.write('</triangles></mesh></object>\n')
    out.write('</resources>\n<build>\n')
    for k, (name, v, f, T) in enumerate(objects, 1):
        if T is None:
            out.write(f'<item objectid="{k}"/>\n')
        else:
            T = np.asarray(T)
            m = ' '.join(f'{x:.6f}' for x in np.r_[T[:, 0], T[:, 1], T[:, 2], T[:, 3]]) if T.shape == (3, 4) else None
            # 3MF transform: m00 m01 m02 m10 m11 m12 m20 m21 m22 m30 m31 m32 (row-vector convention)
            R, t = T[:, :3], T[:, 3]
            vals = [R[0, 0], R[1, 0], R[2, 0], R[0, 1], R[1, 1], R[2, 1], R[0, 2], R[1, 2], R[2, 2], t[0], t[1], t[2]]
            out.write(f'<item objectid="{k}" transform="{" ".join(f"{x:.6f}" for x in vals)}"/>\n')
    out.write('</build>\n</model>\n')
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', ct)
        z.writestr('_rels/.rels', rels)
        z.writestr('3D/3dmodel.model', out.getvalue())
