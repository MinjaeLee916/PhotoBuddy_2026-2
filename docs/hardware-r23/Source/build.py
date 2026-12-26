"""Build parts -> mesh -> decimate -> check -> cache (npz)."""
import sys, time, json, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesh import mesh_part, decimate, check

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out') + ''
os.makedirs(OUT + '/cache', exist_ok=True)


def build(parts, tol=0.01, report=None, force=False):
    rep = {} if report is None else report
    for part in parts:
        t = time.time()
        fn = f'{OUT}/cache/{part.name}.npz'
        v, f = mesh_part(part)
        n0 = len(f)
        v, f = decimate(v, f, tol=tol, max_iter=150)
        c = check(v, f)
        c['sdf_volume_cm3'] = round(part.solid_volume() / 1000, 3)
        c['raw_tris'] = n0
        c['secs'] = round(time.time() - t, 1)
        np.savez_compressed(fn, v=v, f=f)
        rep[part.name] = c
        print(f"{part.name:42s} tris {n0:>8d}->{c['tris']:>7d} b={c['boundary']} nm={c['nonmanifold']} or={c['bad_orient']} "
              f"shells={c['shells']} V={c['volume_cm3']}cm3 (sdf {c['sdf_volume_cm3']}) {c['secs']}s", flush=True)
    return rep


if __name__ == '__main__':
    which = sys.argv[1]
    mod = __import__(which)
    names = sys.argv[2:] if len(sys.argv) > 2 else None
    rp = f'{OUT}/report_{which}.json'
    rep = json.load(open(rp)) if os.path.exists(rp) else {}
    for key, fac in mod.factories():
        if names and not any(n in key for n in names):
            continue
        build(fac(), report=rep)
        json.dump(rep, open(rp, 'w'), indent=1)
