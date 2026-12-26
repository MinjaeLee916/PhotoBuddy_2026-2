import numpy as np, json
from geom import *
import asm
P = asm.build()
def stack(x, y, z0, z1, r_core=1.9, r_ring=4.0):
    core = zcyl(r_core, x, y, z0, z1, 24)
    ring = zcyl(r_ring, x, y, z0, z1, 24) - zcyl(2.6, x, y, z0 - 1, z1 + 1, 24)
    hits, st = [], []
    for n, (m, c, g) in P.items():
        if (m ^ core).volume() > 0.05: hits.append(n)
        rr = m ^ ring
        if rr.volume() > 0.5:
            bb = rr.bounding_box(); st.append((n, round(bb[2], 1), round(bb[5], 1)))
    st.sort(key=lambda s: -s[2])
    return hits, st
B_ = []
for s, n in ((1, 'R'), (-1, 'L')):
    for x in (XI, XO): B_.append((f'rod foot {n} x{s*x:+.1f}', s * x, -24, 40, 100, 'head on foot top, nut under LD06 flange'))
    for x in (64.0, 78.0): B_.append((f'LD05 front {n} x{s*x:+.0f}', s * x, -27, 40, 90, 'head on LD21, nut under LD05 flange'))
    for x in (98.0, 138.0): B_.append((f'LD17b {n} x{s*x:+.0f}', s * x, 205, 40, 90, 'head under deck, nut in LD17b pocket'))
    for dy in (-21, 21): B_.append((f'front caster {n} y{-180+dy}', s * 21, -180 + dy, 40, 90, 'head on LD21, nut under LD11'))
B_.append(('deck lap x0 y-28', 0, -28, 40, 90, 'head on LD21, nut under deck'))
res = []
for name, x, y, z0, z1, how in B_:
    hits, st = stack(x, y, z0, z1)
    grip = round(max(s[2] for s in st) - min(s[1] for s in st), 1) if st else 0
    res.append(dict(bolt=name, x=x, y=y, blocked_by=hits, stack=st, grip=grip, how=how))
    print(f'{name:24s} blocked={hits} grip={grip} stack={[(s[0], s[1], s[2]) for s in st]}')
json.dump(res, open('bolts.json', 'w'), indent=1, ensure_ascii=False)
