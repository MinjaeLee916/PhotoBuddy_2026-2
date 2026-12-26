"""Scanline voxelizer (vertical rays, parity fill) on a shared global grid."""
import numpy as np


def voxelize(tri, origin, h, shape):
    """Return bool array shape (nx,ny,nz); voxel centers origin + (i+0.5)*h."""
    nx, ny, nz = shape
    xs = origin[0] + (np.arange(nx) + 0.5) * h
    ys = origin[1] + (np.arange(ny) + 0.5) * h
    hits = {}  # (i,j) -> list of z
    A, B, C = tri[:, 0], tri[:, 1], tri[:, 2]
    lo = np.minimum(np.minimum(A, B), C)
    hi = np.maximum(np.maximum(A, B), C)
    i0 = np.ceil((lo[:, 0] - origin[0]) / h - 0.5).astype(int)
    i1 = np.floor((hi[:, 0] - origin[0]) / h - 0.5).astype(int)
    j0 = np.ceil((lo[:, 1] - origin[1]) / h - 0.5).astype(int)
    j1 = np.floor((hi[:, 1] - origin[1]) / h - 0.5).astype(int)
    cols_i, cols_j, cols_z = [], [], []
    for t in range(len(tri)):
        a0, a1 = max(i0[t], 0), min(i1[t], nx - 1)
        b0, b1 = max(j0[t], 0), min(j1[t], ny - 1)
        if a0 > a1 or b0 > b1:
            continue
        gx, gy = np.meshgrid(xs[a0:a1 + 1], ys[b0:b1 + 1], indexing='ij')
        px, py = gx.ravel() + 1.234e-7, gy.ravel() + 2.345e-7
        (x1, y1, z1), (x2, y2, z2), (x3, y3, z3) = A[t], B[t], C[t]
        d = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
        if abs(d) < 1e-14:
            continue
        l1 = ((y2 - y3) * (px - x3) + (x3 - x2) * (py - y3)) / d
        l2 = ((y3 - y1) * (px - x3) + (x1 - x3) * (py - y3)) / d
        l3 = 1 - l1 - l2
        m = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        if not m.any():
            continue
        z = l1[m] * z1 + l2[m] * z2 + l3[m] * z3
        ii, jj = np.meshgrid(np.arange(a0, a1 + 1), np.arange(b0, b1 + 1), indexing='ij')
        cols_i.append(ii.ravel()[m]); cols_j.append(jj.ravel()[m]); cols_z.append(z)
    vox = np.zeros(shape, dtype=bool)
    if not cols_i:
        return vox
    ci, cj, cz = np.concatenate(cols_i), np.concatenate(cols_j), np.concatenate(cols_z)
    key = ci * ny + cj
    order = np.lexsort((cz, key))
    key, cz = key[order], cz[order]
    zc = origin[2] + (np.arange(nz) + 0.5) * h
    starts = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    ends = np.r_[starts[1:], len(key)]
    for s, e in zip(starts, ends):
        zz = cz[s:e]
        if len(zz) % 2:
            zz = zz[:-1]  # degenerate grazing; drop last
        i, j = divmod(key[s], ny)
        for k in range(0, len(zz), 2):
            vox[i, j, (zc > zz[k]) & (zc < zz[k + 1])] = True
    return vox
