"""Fast vectorized orthographic z-buffer renderer (numpy). meshes: list of dict(V,F,col,alpha,oid)."""
import numpy as np

def view_matrix(elev, azim):
    e, a = np.radians(elev), np.radians(azim)
    d = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    right = np.cross([0, 0, 1], d); right /= np.linalg.norm(right)
    up = np.cross(d, right)
    return np.stack([right, up, d])

def _raster(xy, z, W, H, chunk=4_000_000):
    """xy (N,3,2), z (N,3). returns zbuf (H*W) and tri index buffer"""
    N = len(xy)
    zbuf = np.full(H * W, -np.inf); tid = np.full(H * W, -1, np.int64)
    if N == 0: return zbuf, tid
    mn = np.floor(xy.min(1)).astype(np.int64); mx = np.ceil(xy.max(1)).astype(np.int64)
    mn = np.maximum(mn, 0); mx[:, 0] = np.minimum(mx[:, 0], W - 1); mx[:, 1] = np.minimum(mx[:, 1], H - 1)
    size = np.maximum(mx[:, 0] - mn[:, 0], mx[:, 1] - mn[:, 1]) + 1
    valid = (mx[:, 0] >= mn[:, 0]) & (mx[:, 1] >= mn[:, 1])
    a, b, c = xy[:, 0], xy[:, 1], xy[:, 2]
    den = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    valid &= np.abs(den) > 1e-12
    frags_p, frags_z, frags_t = [], [], []
    lo = 0
    for s in [1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512, 768, 1024, 1536, 2048, 4096]:
        sel = np.nonzero(valid & (size > lo) & (size <= s))[0]; lo = s
        if len(sel) == 0: continue
        oy, ox = np.mgrid[0:s, 0:s]; ox = ox.ravel(); oy = oy.ravel()
        per = max(1, chunk // (s * s))
        for k in range(0, len(sel), per):
            t = sel[k:k + per]
            gx = mn[t, 0][:, None] + ox[None]; gy = mn[t, 1][:, None] + oy[None]
            inb = (gx <= mx[t, 0][:, None]) & (gy <= mx[t, 1][:, None])
            px = gx + 0.5; py = gy + 0.5
            A, B, C, D = a[t], b[t], c[t], den[t][:, None]
            w1 = ((B[:, 1] - C[:, 1])[:, None] * (px - C[:, 0][:, None]) + (C[:, 0] - B[:, 0])[:, None] * (py - C[:, 1][:, None])) / D
            w2 = ((C[:, 1] - A[:, 1])[:, None] * (px - C[:, 0][:, None]) + (A[:, 0] - C[:, 0])[:, None] * (py - C[:, 1][:, None])) / D
            w3 = 1 - w1 - w2
            m = inb & (w1 >= -1e-6) & (w2 >= -1e-6) & (w3 >= -1e-6)
            if not m.any(): continue
            zz = w1 * z[t, 0][:, None] + w2 * z[t, 1][:, None] + w3 * z[t, 2][:, None]
            ti = np.broadcast_to(t[:, None], m.shape)
            frags_p.append((gy * W + gx)[m]); frags_z.append(zz[m]); frags_t.append(ti[m])
    if not frags_p: return zbuf, tid
    P = np.concatenate(frags_p); Z = np.concatenate(frags_z); T = np.concatenate(frags_t)
    np.maximum.at(zbuf, P, Z)
    win = Z >= zbuf[P]
    tid[P[win]] = T[win]
    return zbuf, tid

class View:
    def __init__(self, elev, azim, W, H, pts, pad=0.05, ss=2):
        self.R = view_matrix(elev, azim); self.ss = ss
        self.W, self.H = W * ss, H * ss
        p = pts @ self.R.T
        lo, hi = p[:, :2].min(0), p[:, :2].max(0); span = np.maximum(hi - lo, 1e-6)
        self.s = min(self.W * (1 - 2 * pad) / span[0], self.H * (1 - 2 * pad) / span[1])
        self.off = np.array([self.W, self.H]) / 2 - self.s * (lo + hi) / 2
    def proj(self, P):
        """world pts -> final image pixel coords (x right, y down) at output resolution"""
        q = np.asarray(P, float) @ self.R.T
        xy = q[:, :2] * self.s + self.off
        return np.stack([xy[:, 0] / self.ss, (self.H - xy[:, 1]) / self.ss], 1)

def render(meshes, elev=25, azim=-60, W=900, H=700, light=(0.35, -0.6, 0.75), bg=(1, 1, 1), pad=0.05, bounds_pts=None, ss=2, edge=True, return_view=False):
    pts = bounds_pts if bounds_pts is not None else np.vstack([m['V'] for m in meshes])
    v = View(elev, azim, W, H, pts, pad, ss)
    R, s, off, Wp, Hp = v.R, v.s, v.off, v.W, v.H
    L = np.array(light, float); L /= np.linalg.norm(L)
    def build(group):
        XY, Z, COL, OID = [], [], [], []
        for m in group:
            V = np.asarray(m['V'], float); F = np.asarray(m['F'], np.int64)
            if len(F) == 0: continue
            q = V @ R.T
            xy = q[:, :2] * s + off
            n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
            nn = np.linalg.norm(n, axis=1); n[nn > 0] /= nn[nn > 0, None]
            sh = 0.42 + 0.58 * np.abs(n @ L)
            XY.append(xy[F]); Z.append(q[:, 2][F]); COL.append(np.asarray(m['col'], float)[None] * sh[:, None]); OID.append(np.full(len(F), m.get('oid', 0)))
        if not XY: return None
        return np.concatenate(XY), np.concatenate(Z), np.concatenate(COL), np.concatenate(OID)
    img = np.ones((Hp * Wp, 3)) * np.asarray(bg, float)
    op = [m for m in meshes if m.get('alpha', 1) >= 1]
    tr = [m for m in meshes if m.get('alpha', 1) < 1]
    zb = np.full(Hp * Wp, -np.inf); oidb = np.full(Hp * Wp, -1)
    b = build(op)
    if b is not None:
        xy, z, col, oid = b
        zb, tid = _raster(xy, z, Wp, Hp)
        hit = tid >= 0
        img[hit] = col[tid[hit]]; oidb[hit] = oid[tid[hit]]
    if edge:
        zf = np.where(np.isfinite(zb), zb, -1e9).reshape(Hp, Wp); ob = oidb.reshape(Hp, Wp)
        e = np.zeros((Hp, Wp), bool); dz = max(0.8, 2.5 / s)
        zf = np.clip(zf, -1e6, 1e6)
        d2x = np.abs(zf[:, 2:] - 2 * zf[:, 1:-1] + zf[:, :-2]); d2y = np.abs(zf[2:, :] - 2 * zf[1:-1, :] + zf[:-2, :])
        e[:, 1:-1] |= d2x > dz; e[1:-1, :] |= d2y > dz
        e[:, 1:] |= (np.diff(ob, axis=1) != 0); e[1:, :] |= (np.diff(ob, axis=0) != 0)
        img.reshape(Hp, Wp, 3)[e] *= 0.25
    # translucent: each mesh separately, front-most surface blended
    for m in tr:
        bb = build([m])
        if bb is None: continue
        xy, z, col, oid = bb
        oz, ot = _raster(xy, z, Wp, Hp)
        h = ot >= 0
        a = m['alpha']
        front = h & (oz > zb); back = h & ~front
        img[front] = (1 - a) * img[front] + a * col[ot[front]]
        img[back] = (1 - a * 0.3) * img[back] + a * 0.3 * col[ot[back]]
    img = img.reshape(Hp, Wp, 3)[::-1]
    if ss > 1:
        img = img.reshape(H, ss, W, ss, 3).mean((1, 3))
    img = np.clip(img, 0, 1)
    return (img, v) if return_view else img
