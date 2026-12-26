"""Find round holes and hex pockets in an STL (local axes) by slicing."""
import numpy as np, trimesh
from shapely.geometry import Polygon

def ring_info(ring):
    P = Polygon(ring)
    A = abs(P.area); per = P.length
    c = np.array(P.centroid.coords[0])
    circ = 4*np.pi*A/per**2 if per > 0 else 0
    # corner count via simplify
    s = Polygon(ring).simplify(0.15)
    nc = len(s.exterior.coords) - 1
    return A, per, c, circ, nc

def find_holes(mesh, step=0.5, dmin=1.5, dmax=40):
    out = []
    lo, hi = mesh.bounds
    for ax in range(3):
        n = np.zeros(3); n[ax] = 1
        hs = np.arange(lo[ax] + 0.25, hi[ax] - 0.1, step)
        secs = mesh.section_multiplane(plane_origin=lo*0 + n*0, plane_normal=n, heights=hs)
        feats = []
        for h, s in zip(hs, secs):
            if s is None: continue
            T = s.metadata['to_3D']
            for poly in s.polygons_full:
                for it in poly.interiors:
                    A, per, c, circ, nc = ring_info(np.array(it.coords))
                    d = 2*np.sqrt(A/np.pi)
                    if not (dmin <= d <= dmax): continue
                    kind = None
                    if circ > 0.95: kind = 'round'
                    elif 0.85 < circ <= 0.95 and nc in (6, 7, 12): kind = 'hex'
                    elif circ > 0.6: kind = 'other'
                    else: kind = 'slot'
                    c3 = (T @ np.array([c[0], c[1], 0, 1]))[:3]
                    size = d if kind == 'round' else (np.sqrt(2*A/np.sqrt(3)) if kind == 'hex' else d)
                    # bounding dims of ring in plane
                    r = np.array(it.coords); bb = r.max(0) - r.min(0)
                    feats.append((h, kind, c3, size, bb))
        # group features: same kind, centre within 0.4 (in-plane), size within 0.3
        groups = []
        for h, kind, c3, size, bb in feats:
            cp = np.delete(c3, ax)
            for g in groups:
                if g['kind'] == kind and np.linalg.norm(g['cp'] - cp) < 0.4 and abs(g['size'] - size) < 0.35 and h - g['h1'] <= step*1.6:
                    g['h1'] = h; g['n'] += 1; g['sizes'].append(size); break
            else:
                groups.append(dict(ax=ax, kind=kind, cp=cp, size=size, h0=h, h1=h, n=1, sizes=[size], bb=bb))
        for g in groups:
            g['size'] = float(np.median(g['sizes']))
            g['len'] = g['h1'] - g['h0'] + step
            c = np.insert(g['cp'], ax, 0.0); g['c'] = c
            out.append(g)
    return out

def is_through(mesh, g, r):
    """rays along hole axis at radius r around centre: True if none hit the part."""
    ax = g['ax']; lo, hi = mesh.bounds
    d = np.zeros(3); d[ax] = 1
    o = []
    for a in np.linspace(0, 2*np.pi, 8, endpoint=False):
        off = np.zeros(3); u = [i for i in range(3) if i != ax]
        off[u[0]] = r*np.cos(a); off[u[1]] = r*np.sin(a)
        p = g['c'] + off; p[ax] = lo[ax] - 5; o.append(p)
    o = np.array(o); D = np.tile(d, (len(o), 1))
    loc, idx, _ = mesh.ray.intersects_location(o, D)
    return len(loc) == 0
