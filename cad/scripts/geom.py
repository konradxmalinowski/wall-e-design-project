"""Pomocnicze funkcje geometrii Part dla KOMPAKT-7."""
import math
import FreeCAD as App
import Part

V = App.Vector


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cbox(cx, cy, cz, lx, ly, lz):
    return box(cx - lx / 2, cx + lx / 2, cy - ly / 2, cy + ly / 2, cz - lz / 2, cz + lz / 2)


def cylX(r, x0, x1, y, z):
    return Part.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))


def cylY(r, y0, y1, x, z):
    return Part.makeCylinder(r, y1 - y0, V(x, y0, z), V(0, 1, 0))


def cylZ(r, z0, z1, x, y):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0), V(0, 0, 1))


def tube(ro, ri, h, base, d):
    return Part.makeCylinder(ro, h, base, d).cut(Part.makeCylinder(ri, h, base, d))


def fuse(shapes):
    s = shapes[0]
    if len(shapes) > 1:
        s = s.fuse(shapes[1:])
    try:
        s = s.removeSplitter()
    except Exception:
        pass
    return solid_of(s)


def solid_of(s):
    if s.ShapeType == "Solid":
        return s
    if len(s.Solids) == 1:
        return s.Solids[0]
    return s


def fillet(shape, r, pred=None):
    edges = [e for e in shape.Edges if pred is None or pred(e)]
    if not edges:
        return shape
    try:
        out = shape.makeFillet(r, edges)
        if out.isValid() and out.Volume > 0:
            return solid_of(out)
    except Exception:
        pass
    return shape


def chamfer(shape, d, pred=None):
    edges = [e for e in shape.Edges if pred is None or pred(e)]
    if not edges:
        return shape
    try:
        out = shape.makeChamfer(d, edges)
        if out.isValid() and out.Volume > 0:
            return solid_of(out)
    except Exception:
        pass
    return shape


def edge_dir(e):
    p0, p1 = e.Vertexes[0].Point, e.Vertexes[-1].Point
    d = p1 - p0
    if d.Length < 1e-9:
        return None
    d.normalize()
    return d


def is_parallel(e, axis, tol=1e-6):
    if not hasattr(e.Curve, "Direction") or e.Curve.TypeId != "Part::GeomLine":
        return False
    d = edge_dir(e)
    return d is not None and abs(abs(d.dot(axis)) - 1) < tol


def place(shape, pos, normal=V(0, 0, 1), spin=0.0):
    """Kopiuje kształt zbudowany wzdłuż +Z i ustawia go w pos wzdłuż normal."""
    s = shape.copy()
    rot = App.Rotation(V(0, 0, 1), normal)
    if spin:
        rot = rot.multiply(App.Rotation(V(0, 0, 1), spin))
    s.transformShape(App.Placement(pos, rot).toMatrix())
    return s


def moved(shape, pl):
    s = shape.copy()
    s.transformShape(pl.toMatrix())
    return s


def rot_about(shape, center, axis, deg):
    pl = App.Placement(V(0, 0, 0), App.Rotation(axis, deg), center)
    return moved(shape, pl)


def hex_prism(d, h):
    pts = [V(d / 2 * math.cos(math.radians(30 + 60 * i)), d / 2 * math.sin(math.radians(30 + 60 * i)), 0) for i in range(7)]
    f = Part.Face(Part.makePolygon(pts))
    return f.extrude(V(0, 0, h))


_BOLT_CACHE = {}


def bolt_head(d=9.0, h=4.0):
    """Łeb śruby sześciokątnej z podkładką, stojący na płaszczyźnie z=0."""
    key = (d, h)
    if key not in _BOLT_CACHE:
        washer = Part.makeCylinder(d * 0.62, 1.0)
        hx = hex_prism(d, h - 1.0)
        hx.translate(V(0, 0, 1.0))
        hx = chamfer(hx, min(0.8, h * 0.2), lambda e: abs(e.Vertexes[0].Point.z - h) < 1e-6 and abs(e.Vertexes[-1].Point.z - h) < 1e-6)
        _BOLT_CACHE[key] = fuse([washer, hx])
    return _BOLT_CACHE[key]


_RIVET_CACHE = {}


def rivet(d=6.0, hgt=1.8):
    key = (d, hgt)
    if key not in _RIVET_CACHE:
        a = d / 2
        R = (a * a + hgt * hgt) / (2 * hgt)
        sph = Part.makeSphere(R, V(0, 0, hgt - R))
        _RIVET_CACHE[key] = solid_of(sph.common(Part.makeCylinder(a + 1, hgt + 1)))
    return _RIVET_CACHE[key]


def socket_screw(d=4.0, h=3.0):
    c = Part.makeCylinder(d / 2, h)
    hx = hex_prism(d * 0.45, h * 0.6)
    hx.translate(V(0, 0, h * 0.4 + 0.01))
    return solid_of(c.cut(hx))


def compound(shapes):
    return Part.makeCompound(shapes)


def sweep_circle(points, r, closed=False):
    """Przewód: krzywa BSpline przez punkty + przeciągnięcie okręgu."""
    bs = Part.BSplineCurve()
    bs.interpolate(points)
    path = Part.Wire([bs.toShape()])
    p0 = bs.value(bs.FirstParameter)
    t0 = bs.tangent(bs.FirstParameter)[0]
    circ = Part.Wire([Part.makeCircle(r, p0, t0)])
    s = path.makePipeShell([circ], True, True)
    return solid_of(s), path


def helix_spring(pitch, height, radius, wire_r, base):
    hx = Part.makeHelix(pitch, height, radius)
    p0 = hx.Edges[0].valueAt(hx.Edges[0].FirstParameter)
    t0 = hx.Edges[0].tangentAt(hx.Edges[0].FirstParameter)
    circ = Part.Wire([Part.makeCircle(wire_r, p0, t0)])
    s = Part.Wire(hx.Edges).makePipeShell([circ], True, True)
    s = solid_of(s)
    s.translate(base)
    return s


def hull2d(pts):
    pts = sorted(set(pts))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]  # CCW
