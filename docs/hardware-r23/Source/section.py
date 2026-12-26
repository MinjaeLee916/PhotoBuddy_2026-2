"""Plane sections of cached parts (for fit checks)."""
import sys, os, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdf import Rz

def load(n):
    d = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'cache', f'{n}.npz')); return d['v'][d['f']]

def section(T, axis, c):
    d = T[:, :, axis] - c
    segs = []
    for tri, dd in zip(T, d):
        s = np.sign(dd)
        if s.min() > 0 or s.max() < 0: continue
        pts = []
        for i in range(3):
            j = (i + 1) % 3
            if dd[i] == 0: pts.append(tri[i])
            elif dd[i] * dd[j] < 0:
                t = dd[i] / (dd[i] - dd[j]); pts.append(tri[i] + t * (tri[j] - tri[i]))
        if len(pts) >= 2: segs.append(pts[:2])
    return np.array(segs)

def plot(items, axis, c, keep, fn, xlim, ylim, title):
    fig, ax = plt.subplots(figsize=(12, 6), dpi=110)
    cols = plt.cm.tab10.colors
    for k, (lab, T) in enumerate(items):
        S = section(T, axis, c)
        if len(S) == 0: continue
        S = S[:, :, keep]
        ax.add_collection(LineCollection(S, colors=[cols[k % 10]], linewidths=1.0, label=lab))
    ax.set_xlim(*xlim); ax.set_ylim(*ylim); ax.set_aspect('equal'); ax.grid(alpha=.3)
    ax.legend(fontsize=7, loc='upper right'); ax.set_title(title)
    fig.savefig(fn, bbox_inches='tight')
