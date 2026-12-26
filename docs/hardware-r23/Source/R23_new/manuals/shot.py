import sys, pickle, numpy as np
sys.path.insert(0, '/tmp/r23/work')
from zr2 import render
from geom import zcyl, box, Manifold
from PIL import Image, ImageDraw, ImageFont
P = pickle.load(open('/tmp/r23/data/scene.pkl', 'rb'))
GRAY = (0.84, 0.84, 0.84); ORANGE = (0.97, 0.56, 0.16); BLUE = (0.22, 0.47, 0.85); GOLD = (0.93, 0.72, 0.05); PANEL = (0.62, 0.78, 0.95)
FONT = ImageFont.truetype('/tmp/r23/fonts/NanumGothic-Bold.ttf', 22)
def vf(m):
    mm = m.to_mesh(); return np.asarray(mm.vert_properties)[:, :3].astype(float), np.asarray(mm.tri_verts).astype(np.int64)
def bolt(x, y, z0, z1, d=4.0, head='top'):
    r = d / 2; hr = {3: 2.75, 4: 3.5, 5: 4.25, 8: 6.5}.get(int(d), d * 0.85); hh = d * 0.9
    m = zcyl(r, x, y, z0, z1, 16)
    m = m + (zcyl(hr, x, y, z1, z1 + hh, 16) if head == 'top' else zcyl(hr, x, y, z0 - hh, z0, 16))
    return vf(m)
def match(names):
    out = []
    for n in names:
        if n in P: out.append(n)
        else:
            hit = [k for k in P if k.startswith(n)]
            if not hit: print('  no part', n)
            out += hit
    return out
def shot(now_print=(), now_buy=(), prev=(), ghost=(), now_panel=(), bolts=(), elev=25, azim=-55, W=1000, H=900, labels=(), focus=None, clip=None, pad=0.05):
    ms = []; oid = 0
    def addp(names, col, alpha=1.0):
        nonlocal oid
        for n in match(names):
            V, F = P[n]
            if clip is not None:
                lo, hi = clip
                c = V.mean(0)
                if np.any(V.max(0) < lo) or np.any(V.min(0) > hi): continue
            oid += 1; ms.append(dict(V=V, F=F, col=col, alpha=alpha, oid=oid))
    addp(prev, GRAY); addp(now_print, ORANGE); addp(now_buy, BLUE); addp(now_panel, PANEL); addp(ghost, PANEL, 0.18)
    for b in bolts:
        V, F = bolt(*b) if len(b) <= 6 else bolt(*b[:6])
        oid += 1; ms.append(dict(V=V, F=F, col=GOLD, oid=oid))
    if focus is None:
        foc = [m['V'] for m in ms if m.get('alpha', 1) >= 1]
        bp = np.vstack(foc) if foc else None
    else:
        lo, hi = np.array(focus[0], float), np.array(focus[1], float)
        bp = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    img, v = render(ms, elev, azim, W, H, bounds_pts=bp, pad=pad, return_view=True)
    im = Image.fromarray((img * 255).astype('uint8'))
    d = ImageDraw.Draw(im)
    for text, p3, (dx, dy) in labels:
        q = v.proj(np.array([p3]))[0]
        tx, ty = q[0] + dx, q[1] + dy
        d.line([(q[0], q[1]), (tx, ty)], fill=(60, 60, 60), width=2)
        d.ellipse([q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4], fill=(60, 60, 60))
        bb = d.textbbox((0, 0), text, font=FONT); tw, th = bb[2] - bb[0], bb[3] - bb[1]
        bx = tx - tw / 2; by = ty - th - 6 if dy < 0 else ty + 2
        d.rounded_rectangle([bx - 6, by - 4, bx + tw + 6, by + th + 8], 6, fill=(255, 255, 255), outline=(90, 90, 90), width=2)
        d.text((bx, by), text, font=FONT, fill=(20, 20, 20))
    return im
