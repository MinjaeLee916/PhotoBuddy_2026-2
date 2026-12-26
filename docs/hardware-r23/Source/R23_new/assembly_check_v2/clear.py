import pickle, numpy as np, trimesh, json
from geom import *
M = pickle.load(open("asm_meshes.pkl", "rb"))
import asm
PM = asm.build()
def gap(a, b, n=6000):
    return round(PM[a][0].min_gap(PM[b][0], 60.0), 2)
def gap_old(a, b, n=6000):
    A, B_ = M[a][0], M[b][0]
    pts = np.vstack([A.sample(n), A.vertices])
    # restrict to points near B's bbox
    lo, hi = B_.bounds[0] - 30, B_.bounds[1] + 30
    pts = pts[np.all((pts > lo) & (pts < hi), axis=1)]
    if len(pts) == 0: return None
    _, d, _ = trimesh.proximity.closest_point(B_, pts)
    return round(float(d.min()), 2)
pairs = [
 ('PB19-F rod foot R', 'LD21R front ext'), ('PB19-F rod foot R', 'side wall R'), ('PB19-F rod foot R', 'LD06 block outer R'),
 ('steel rod R', '2F floor'), ('steel rod R', '1F front column R'), ('steel rod R', 'front wall (lower)'), ('steel rod R', 'front wall (slanted)'), ('steel rod R', 'PB20-M monitor cradle'),
 ('PB19-T rod saddle R', 'monitor'), ('PB19-T rod saddle R', 'front wall (slanted)'), ('PB19-T rod saddle L', 'PB20-P printer shelf'), ('PB19-T rod saddle L', 'printer S1'),
 ('PB19-T rod saddle R', 'PB20-M monitor cradle'), ('PB20-M monitor cradle', 'PB20-P printer shelf'), ('PB20-M monitor cradle', 'printer S1'), ('PB20-M monitor cradle', 'front wall (slanted)'), ('PB20-P printer shelf', 'front wall (slanted)'), ('PB20-P printer shelf', 'monitor'), ('PB20-M monitor cradle', 'side wall R'), ('PB20-P printer shelf', 'side wall L'), ('PB20-P printer shelf', 'steel rod L'),
 ('LD17b BTS stand R', 'side wall R'), ('BTS7960 board R', 'side wall R'), ('BTS7960 board R', 'LD15 battery tray'), ('LD17b BTS stand R', 'LD11 caster base rear'),
 ('LD20B hub R', 'LD01-04 deck'), ('LD20B hub R', 'LD06 block outer R'), ('LD20A shaft R', 'LD06 block outer R'), ('LD20A shaft R', 'LD05 motor mount R'), ('LD20A shaft R', 'LD09 sleeve inner R'), ('LD20A shaft R', 'LD09 sleeve outer R'),
 ('wheel R', 'side wall R'), ('wheel R', 'LD20A shaft R'),
 ('LD13 caster wheel front', 'LD21R front ext'), ('LD11 caster base front', 'LD21R front ext'), ('LD11 caster base front', 'front wall (lower)'),
 ('monitor', 'front wall (slanted)'),
]
out = []
for a, b in pairs:
    g = gap(a, b); out.append((a, b, g)); print(f'{a:28s} | {b:24s} | {g}')
json.dump(out, open('gaps.json', 'w'), indent=1)
