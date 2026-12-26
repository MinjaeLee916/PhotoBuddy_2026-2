import numpy as np
def view_matrix(elev, azim):
    e, a = np.radians(elev), np.radians(azim)
    # camera looks from direction d toward origin; z up
    d = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    right = np.cross([0, 0, 1], d); right /= np.linalg.norm(right)
    up = np.cross(d, right)
    return np.stack([right, up, d])   # rows: screen x, screen y, depth (toward viewer)

def render(meshes, elev=25, azim=-60, W=700, H=520, light=(0.35, -0.6, 0.75), bg=1.0, pad=0.06, bounds_from=None):
    """meshes: list of (vertices, faces, rgb, alpha). Orthographic z-buffer. alpha<1 = see-through overlay."""
    R = view_matrix(elev, azim)
    L = np.array(light, float); L /= np.linalg.norm(L)
    allv = np.vstack([m[0] for m in (bounds_from or meshes)]) @ R.T
    lo, hi = allv[:, :2].min(0), allv[:, :2].max(0)
    span = hi - lo; s = min(W * (1 - 2 * pad) / span[0], H * (1 - 2 * pad) / span[1])
    off = np.array([W, H]) / 2 - s * (lo + hi) / 2
    img = np.full((H, W, 3), bg); zbuf = np.full((H, W), -np.inf); idb = np.full((H, W), -1)
    over = []
    fid = 0
    for k, (V, F, col, alpha) in enumerate(meshes):
        P = V @ R.T
        xy = P[:, :2] * s + off; z = P[:, 2]
        n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        nn = np.linalg.norm(n, axis=1); ok = nn > 1e-12; n[ok] /= nn[ok, None]
        sh = 0.35 + 0.65 * np.abs(n @ L)
        target = (img, zbuf) if alpha >= 1 else None
        if alpha < 1:
            oimg = np.zeros((H, W, 3)); oz = np.full((H, W), -np.inf)
        for t in range(len(F)):
            if not ok[t]: continue
            a, b, c = xy[F[t]]; za, zb, zc = z[F[t]]
            x0 = max(int(np.floor(min(a[0], b[0], c[0]))), 0); x1 = min(int(np.ceil(max(a[0], b[0], c[0]))), W - 1)
            y0 = max(int(np.floor(min(a[1], b[1], c[1]))), 0); y1 = min(int(np.ceil(max(a[1], b[1], c[1]))), H - 1)
            if x1 < x0 or y1 < y0: continue
            den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(den) < 1e-9: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            w1 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / den
            w2 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / den
            w3 = 1 - w1 - w2
            m = (w1 >= -1e-6) & (w2 >= -1e-6) & (w3 >= -1e-6)
            if not m.any(): continue
            zz = w1 * za + w2 * zb + w3 * zc
            if alpha >= 1:
                sub = zbuf[y0:y1 + 1, x0:x1 + 1]
                upd = m & (zz > sub)
                sub[upd] = zz[upd]
                img[y0:y1 + 1, x0:x1 + 1][upd] = np.array(col) * sh[t]
                idb[y0:y1 + 1, x0:x1 + 1][upd] = fid + t
            else:
                sub = oz[y0:y1 + 1, x0:x1 + 1]
                upd = m & (zz > sub)
                sub[upd] = zz[upd]
                oimg[y0:y1 + 1, x0:x1 + 1][upd] = np.array(col) * (0.85 + 0.15 * sh[t])
        fid += len(F)
        if alpha < 1: over.append((oimg, oz, alpha))
    # outlines where depth jumps or object changes
    zf = np.where(np.isfinite(zbuf), zbuf, -1e9)
    edge = np.zeros((H, W), bool)
    dz = 2.0 / s * 4
    edge[:, 1:] |= np.abs(np.diff(zf, axis=1)) > dz
    edge[1:, :] |= np.abs(np.diff(zf, axis=0)) > dz
    img[edge] *= 0.35
    for oimg, oz, alpha in over:
        vis = np.isfinite(oz) & (oz > zbuf)
        img[vis] = (1 - alpha) * img[vis] + alpha * oimg[vis]
        behind = np.isfinite(oz) & ~vis
        img[behind] = (1 - alpha * 0.35) * img[behind] + alpha * 0.35 * oimg[behind]
    return img[::-1]
