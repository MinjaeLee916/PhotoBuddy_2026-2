"""Point-splat z-buffer renderer (numpy) for solid-looking assembly images."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def hexrgb(h):
    h = h.lstrip('#')
    if len(h) == 3:
        h = ''.join(ch * 2 for ch in h)
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float) / 255


def view_matrix(elev, azim):
    e, a = np.radians(elev), np.radians(azim)
    # camera looks from direction d toward origin
    d = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    up = np.array([0, 0, 1.0])
    r = np.cross(up, d); r /= np.linalg.norm(r)
    u = np.cross(d, r)
    return np.stack([r, u, d])   # rows: screen x, screen y, depth (toward viewer)


def render(items, elev=20, azim=-60, size=(1100, 900), px=None, light=(0.4, -0.5, 0.8), bg=(255, 255, 255), labels=None,
           title=None, font=None):
    M = view_matrix(elev, azim)
    allv = np.vstack([T.reshape(-1, 3) for _, T, _ in items])
    pv = allv @ M.T
    lo, hi = pv.min(0), pv.max(0)
    W, H = size
    if px is None:
        px = max((hi[0] - lo[0]) / (W * 0.9), (hi[1] - lo[1]) / (H * 0.85))
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    zbuf = np.full(W * H, -np.inf)
    img = np.zeros((W * H, 3)) + np.array(bg) / 255
    L = np.array(light, float); L /= np.linalg.norm(L)
    Lv = M @ L
    rng = np.random.default_rng(0)
    for name, T, col in items:
        c = hexrgb(col)
        a, b, cc = T[:, 0], T[:, 1], T[:, 2]
        n = np.cross(b - a, cc - a)
        area = np.linalg.norm(n, axis=1) / 2
        nn = n / np.maximum(2 * area, 1e-12)[:, None]
        k = np.maximum(1, np.ceil(area / (0.45 * px) ** 2).astype(int))
        k = np.minimum(k, 4000)
        idx = np.repeat(np.arange(len(T)), k)
        for s0 in range(0, len(idx), 3_000_000):
            ii = idx[s0:s0 + 3_000_000]
            r1, r2 = rng.random(len(ii)), rng.random(len(ii))
            m = r1 + r2 > 1
            r1[m], r2[m] = 1 - r1[m], 1 - r2[m]
            P = a[ii] + r1[:, None] * (b[ii] - a[ii]) + r2[:, None] * (cc[ii] - a[ii])
            Q = P @ M.T
            X = ((Q[:, 0] - cx) / px + W / 2).astype(int)
            Y = (H / 2 - (Q[:, 1] - cy) / px).astype(int)
            ok = (X >= 0) & (X < W) & (Y >= 0) & (Y < H)
            X, Y, Z = X[ok], Y[ok], Q[ok, 2]
            nv = nn[ii][ok] @ M.T
            nv[nv[:, 2] < 0] *= -1                     # two-sided
            sh = 0.35 + 0.65 * np.clip(nv @ Lv, 0, 1)
            pix = Y * W + X
            order = np.argsort(Z)
            pix, Z, sh = pix[order], Z[order], sh[order]
            # last write wins (largest Z = nearest)
            upd = Z > zbuf[pix]
            pix, Z, sh = pix[upd], Z[upd], sh[upd]
            zbuf[pix] = Z
            img[pix] = c[None, :] * sh[:, None]
    im = Image.fromarray((img.reshape(H, W, 3) * 255).astype(np.uint8))
    if title or labels:
        d = ImageDraw.Draw(im)
        f = ImageFont.truetype(font, 22) if font else None
        fs = ImageFont.truetype(font, 16) if font else None
        if title:
            d.text((20, 15), title, fill=(20, 20, 20), font=f)
        if labels:
            for lab, p3 in labels:
                q = np.asarray(p3) @ M.T
                X = (q[0] - cx) / px + W / 2; Y = H / 2 - (q[1] - cy) / px
                d.text((X, Y), lab, fill=(0, 0, 0), font=fs, stroke_width=3, stroke_fill=(255, 255, 255))
    return im
