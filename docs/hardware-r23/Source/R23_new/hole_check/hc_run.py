import sys, numpy as np, trimesh, json
sys.path.insert(0, '/tmp/r23/work')
from holes import find_holes, is_through
H = '/mnt/project-files/hw_r22/'
files = sys.argv[1:]
for f in files:
    m = trimesh.load(f)
    gs = find_holes(m)
    print('==', f.split('/')[-1], 'ext', np.round(m.extents, 1))
    for g in sorted(gs, key=lambda g: (g['ax'], g['kind'], round(g['size'], 1), *np.round(g['c'], 1))):
        if g['n'] < 2: continue
        thr = is_through(m, g, min(g['size']/2*0.85, g['size']/2 - 0.3)) if g['kind'] == 'round' else ''
        print(f"  ax={'xyz'[g['ax']]} {g['kind']:5s} size={g['size']:5.2f} c={np.round(g['c'],1)} span={g['h0']:.1f}..{g['h1']+0.5:.1f} len={g['len']:.1f} through={thr}")
