"""Signed-distance-field solid modeler (numpy/scipy).

A Part owns a dense float32 grid. Primitives are combined in order with
add/sub/inter (like an OpenSCAD script). Each primitive is evaluated only in
its own bounding box (+band), which keeps the sign exact everywhere and the
distance exact near the surface, which is all marching cubes needs.
Units: mm. Negative = inside material.
"""
import numpy as np
from scipy import ndimage
from matplotlib.path import Path

BIG = 1e3


# ----------------------------------------------------------------- transforms
def Rx(a):
    a = np.radians(a); c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def Ry(a):
    a = np.radians(a); c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def Rz(a):
    a = np.radians(a); c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


AXIS_R = {'z': np.eye(3), 'x': Ry(90), 'y': Rx(-90)}  # maps local +z to world axis


class Prim:
    """Base: local primitive placed by rotation R (local->world) and translation t."""

    def __init__(self, R=None, t=(0, 0, 0)):
        self.R = np.eye(3) if R is None else np.asarray(R, float)
        self.t = np.asarray(t, float)

    def at(self, t=None, R=None):
        if R is not None:
            self.R = np.asarray(R, float) @ self.R
            self.t = np.asarray(R, float) @ self.t
        if t is not None:
            self.t = self.t + np.asarray(t, float)
        return self

    def local_bbox(self):
        raise NotImplementedError

    def bbox(self):
        lo, hi = self.local_bbox()
        c = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        w = c @ self.R.T + self.t
        return w.min(0), w.max(0)

    def eval_world(self, X, Y, Z):
        # local = R^T (p - t)
        R = self.R
        dx, dy, dz = X - self.t[0], Y - self.t[1], Z - self.t[2]
        lx = R[0, 0] * dx + R[1, 0] * dy + R[2, 0] * dz
        ly = R[0, 1] * dx + R[1, 1] * dy + R[2, 1] * dz
        lz = R[0, 2] * dx + R[1, 2] * dy + R[2, 2] * dz
        return self.f(lx, ly, lz)


class Box(Prim):
    """Box given by min/max corners in local frame, optional edge radius r."""

    def __init__(self, lo, hi, r=0.0, **kw):
        super().__init__(**kw)
        self.lo, self.hi, self.r = np.asarray(lo, float), np.asarray(hi, float), float(r)

    def local_bbox(self):
        return self.lo, self.hi

    def f(self, x, y, z):
        c = (self.lo + self.hi) / 2
        hs = (self.hi - self.lo) / 2 - self.r
        qx = np.abs(x - c[0]) - hs[0]
        qy = np.abs(y - c[1]) - hs[1]
        qz = np.abs(z - c[2]) - hs[2]
        out = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2)
        return out + np.minimum(np.maximum(np.maximum(qx, qy), qz), 0) - self.r


class RBox2(Prim):
    """Box with vertical (local z) edges rounded by r (like linear_extrude(offset(r) square))."""

    def __init__(self, lo, hi, r=0.0, **kw):
        super().__init__(**kw)
        self.lo, self.hi, self.r = np.asarray(lo, float), np.asarray(hi, float), float(r)

    def local_bbox(self):
        return self.lo, self.hi

    def f(self, x, y, z):
        c = (self.lo + self.hi) / 2
        hs = (self.hi - self.lo) / 2
        r = self.r
        qx = np.abs(x - c[0]) - (hs[0] - r)
        qy = np.abs(y - c[1]) - (hs[1] - r)
        d2 = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - r
        dz = np.abs(z - c[2]) - hs[2]
        return np.sqrt(np.maximum(d2, 0) ** 2 + np.maximum(dz, 0) ** 2) + np.minimum(np.maximum(d2, dz), 0)


class Cyl(Prim):
    """Cylinder along local z from z0 to z1, radius r (r1 for cone at z1)."""

    def __init__(self, r, z0, z1, r1=None, **kw):
        super().__init__(**kw)
        self.r0, self.r1 = float(r), float(r if r1 is None else r1)
        self.z0, self.z1 = float(z0), float(z1)

    def local_bbox(self):
        R = max(self.r0, self.r1)
        return np.array([-R, -R, self.z0]), np.array([R, R, self.z1])

    def f(self, x, y, z):
        rho = np.sqrt(x * x + y * y)
        zc, hz = (self.z0 + self.z1) / 2, (self.z1 - self.z0) / 2
        if self.r0 == self.r1:
            dr = rho - self.r0
        else:  # cone: distance to slanted line (approx, sign exact)
            t = np.clip((z - self.z0) / (self.z1 - self.z0), 0, 1)
            rr = self.r0 + (self.r1 - self.r0) * t
            k = np.cos(np.arctan2(abs(self.r1 - self.r0), self.z1 - self.z0))
            dr = (rho - rr) * k
        dz = np.abs(z - zc) - hz
        return np.sqrt(np.maximum(dr, 0) ** 2 + np.maximum(dz, 0) ** 2) + np.minimum(np.maximum(dr, dz), 0)


def cyl(r, p0, p1, r1=None):
    """Cylinder between two points along a principal axis (x/y/z)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    ax = int(np.argmax(np.abs(d)))
    L = abs(d[ax])
    name = 'xyz'[ax]
    R = AXIS_R[name]
    sign = np.sign(d[ax])
    base = p0 if sign > 0 else p1
    rr0, rr1 = (r, r1) if sign > 0 else ((r if r1 is None else r1), r)
    return Cyl(rr0, 0, L, r1=rr1, R=R, t=base)


class Hex(Prim):
    """Hexagonal prism along local z, across-flats af, flats normal to local x."""

    def __init__(self, af, z0, z1, rot=0.0, **kw):
        super().__init__(**kw)
        self.af, self.z0, self.z1, self.rot = float(af), float(z0), float(z1), np.radians(rot)

    def local_bbox(self):
        R = self.af / np.sqrt(3)
        return np.array([-R, -R, self.z0]), np.array([R, R, self.z1])

    def f(self, x, y, z):
        d = None
        for k in range(3):
            a = self.rot + k * np.pi / 3
            v = np.abs(x * np.cos(a) + y * np.sin(a)) - self.af / 2
            d = v if d is None else np.maximum(d, v)
        zc, hz = (self.z0 + self.z1) / 2, (self.z1 - self.z0) / 2
        dz = np.abs(z - zc) - hz
        return np.sqrt(np.maximum(d, 0) ** 2 + np.maximum(dz, 0) ** 2) + np.minimum(np.maximum(d, dz), 0)


class Field2D:
    """2D signed distance raster from polygons (even-odd), sampled bilinearly."""

    def __init__(self, polys, res=0.04, pad=3.0):
        if isinstance(polys, np.ndarray):
            polys = [polys]
        allp = np.vstack(polys)
        self.lo = allp.min(0) - pad
        hi = allp.max(0) + pad
        self.res = res
        nx = int(np.ceil((hi[0] - self.lo[0]) / res)) + 1
        ny = int(np.ceil((hi[1] - self.lo[1]) / res)) + 1
        xs = self.lo[0] + np.arange(nx) * res
        ys = self.lo[1] + np.arange(ny) * res
        GX, GY = np.meshgrid(xs, ys, indexing='ij')
        pts = np.column_stack([GX.ravel(), GY.ravel()])
        inside = np.zeros(len(pts), bool)
        for p in polys:
            inside ^= Path(p).contains_points(pts)
        m = inside.reshape(nx, ny)
        dout = ndimage.distance_transform_edt(~m) * res
        din = ndimage.distance_transform_edt(m) * res
        self.d = (np.where(m, -(din - res / 2), dout - res / 2)).astype(np.float32)
        self.hi = self.lo + (np.array(self.d.shape) - 1) * res

    def sample(self, u, v):
        iu = (u - self.lo[0]) / self.res
        iv = (v - self.lo[1]) / self.res
        shp = np.broadcast(iu, iv).shape
        iu = np.broadcast_to(iu, shp).ravel(); iv = np.broadcast_to(iv, shp).ravel()
        out = ndimage.map_coordinates(self.d, [iu, iv], order=1, mode='nearest')
        return out.reshape(shp)


class Extrude(Prim):
    """Extrude a Field2D along local z from z0 to z1."""

    def __init__(self, field, z0, z1, **kw):
        super().__init__(**kw)
        self.F, self.z0, self.z1 = field, float(z0), float(z1)

    def local_bbox(self):
        return np.r_[self.F.lo + 2, self.z0], np.r_[self.F.hi - 2, self.z1]

    def f(self, x, y, z):
        x, y, z = np.broadcast_arrays(x, y, z)
        d2 = self.F.sample(x, y)
        zc, hz = (self.z0 + self.z1) / 2, (self.z1 - self.z0) / 2
        dz = np.abs(z - zc) - hz
        return np.sqrt(np.maximum(d2, 0) ** 2 + np.maximum(dz, 0) ** 2) + np.minimum(np.maximum(d2, dz), 0)


class Revolve(Prim):
    """Revolve a Field2D given in (r, z) about local z."""

    def __init__(self, field, **kw):
        super().__init__(**kw)
        self.F = field

    def local_bbox(self):
        R = self.F.hi[0] - 2
        return np.array([-R, -R, self.F.lo[1] + 2]), np.array([R, R, self.F.hi[1] - 2])

    def f(self, x, y, z):
        x, y, z = np.broadcast_arrays(x, y, z)
        return self.F.sample(np.sqrt(x * x + y * y), z)


# ---------------------------------------------------------------------- part
class Part:
    COARSE = None

    def __init__(self, name, lo, hi, h=0.2):
        if Part.COARSE:
            h = max(h, Part.COARSE)
        self.name, self.h = name, float(h)
        pad = 3 * h
        self.lo = np.asarray(lo, float) - pad - 0.371 * h  # offset so aligned faces never sit on grid nodes
        hi = np.asarray(hi, float) + pad
        self.n = np.ceil((hi - self.lo) / h).astype(int) + 1
        self.x = (self.lo[0] + np.arange(self.n[0]) * h).astype(np.float64)
        self.y = (self.lo[1] + np.arange(self.n[1]) * h).astype(np.float64)
        self.z = (self.lo[2] + np.arange(self.n[2]) * h).astype(np.float64)
        self.F = np.full(tuple(self.n), BIG, np.float32)
        self.ops = []

    def _block(self, p):
        lo, hi = p.bbox()
        band = 3 * self.h
        i0 = np.clip(np.floor((lo - band - self.lo) / self.h).astype(int), 0, self.n)
        i1 = np.clip(np.ceil((hi + band - self.lo) / self.h).astype(int) + 1, 0, self.n)
        if (i1 <= i0).any():
            return None, None
        sl = tuple(slice(a, b) for a, b in zip(i0, i1))
        X = self.x[sl[0]][:, None, None]
        Y = self.y[sl[1]][None, :, None]
        Z = self.z[sl[2]][None, None, :]
        return sl, p.eval_world(X, Y, Z).astype(np.float32)

    def add(self, *ps):
        for p in ps:
            sl, d = self._block(p)
            if sl is not None:
                np.minimum(self.F[sl], d, out=self.F[sl])
            self.ops.append(('add', p))
        return self

    def sub(self, *ps):
        for p in ps:
            sl, d = self._block(p)
            if sl is not None:
                np.maximum(self.F[sl], -d, out=self.F[sl])
            self.ops.append(('sub', p))
        return self

    def inter(self, p):
        sl, d = self._block(p)
        G = np.full_like(self.F, BIG)
        if sl is not None:
            G[sl] = d
        np.maximum(self.F, G, out=self.F)
        self.ops.append(('inter', p))
        return self

    def solid_volume(self):
        return float((self.F < 0).sum()) * self.h ** 3
