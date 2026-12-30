"""
Convex hull of line segments and circular arcs in the XY plane.

For the support function approach, see Aurenhammer and Juettler (2012),
On Computing the Convex Hull of (Piecewise) Curved Objects.
https://doi.org/10.1007/s11786-012-0111-z
"""

from dataclasses import dataclass
from math import atan2, cos, hypot, pi, sin, sqrt, tau, ulp
from typing import Iterable, List, Tuple

from OCP.Precision import Precision
from OCP.ShapeExtend import ShapeExtend_WireData
from OCP.ShapeFix import ShapeFix_Wire

from .occ_impl.shapes import Edge, Wire


EPS = Precision.Confusion_s()


@dataclass(frozen=True)
class Point:

    x: float
    y: float

    def offset(self, r: float, angle: float) -> "Point":

        if not r:
            return self
        return Point(self.x + r * cos(angle), self.y + r * sin(angle))


@dataclass
class Arc:

    c: Point
    r: float
    a1: float
    a2: float

    @property
    def s(self) -> Point:
        return self.c.offset(self.r, self.a1)

    @property
    def e(self) -> Point:
        return self.c.offset(self.r, self.a2)


def convert_and_validate(edges: Iterable[Edge]) -> Tuple[List[Arc], List[Point]]:

    arcs = []
    points = set()

    for e in edges:
        gt = e.geomType()

        if gt == "LINE":
            for v in (e.startPoint(), e.endPoint()):
                points.add(Point(v.x, v.y))

        elif gt == "CIRCLE":
            curve = e._geomAdaptor()
            circle = curve.Circle()
            c = circle.Location()
            first, last = curve.FirstParameter(), curve.LastParameter()
            # A short arc can also have coincident vertices in OCCT.
            if last - first >= tau:
                a1, a2 = 0.0, tau
            else:
                # Express the CCW span in world angles, independent of the local axes.
                axis = circle.Position()
                x = axis.XDirection()
                a1 = atan2(x.Y(), x.X()) + (
                    first if axis.Direction().Z() > 0 else -last
                )
                a2 = a1 + (last - first)
            arcs.append(Arc(Point(c.X(), c.Y()), circle.Radius(), a1, a2))

        else:
            raise ValueError(f"Unsupported geometry {gt}")

    return arcs, list(points)


# For outward unit normal n the support is c.n + r. A point has radius zero.
# Store each interval by its upper angle. The first starts at 0, the last ends at tau.
Support = Tuple[Point, float]
Envelope = List[Tuple[float, Support]]


def arc_envelope(a: Arc) -> Envelope:

    if a.a2 - a.a1 >= tau:
        return [(tau, (a.c, a.r))]

    # Outside the arc, support switches endpoints halfway across the gap.
    mid = (a.a1 + a.a2) / 2 + pi
    spans = [
        (a.a1 % tau, (a.s, 0.0)),
        (a.a2 % tau, (a.c, a.r)),
        (mid % tau, (a.e, 0.0)),
    ]
    spans.sort(key=lambda s: s[0])
    spans.append((tau, spans[0][1]))

    return [(end, s) for end, s in spans if end > 0]


def cut(t: float, lo: float, hi: float, tol: float) -> float:
    """Clip a crossing to the interval, rounding to nearby endpoints."""

    if t >= hi:
        return hi
    if t - lo <= tol:
        return lo
    return hi if hi - t <= tol else t


def merge(left: Envelope, right: Envelope) -> Envelope:
    """Take the larger support on each interval of common normals."""

    result: Envelope = []

    def add(end: float, support: Support):
        if result and result[-1][1] == support:
            result[-1] = end, support
        else:
            result.append((end, support))

    i = j = 0
    lo = 0.0
    while i < len(left) and j < len(right):
        l, a = left[i]
        r, b = right[j]
        hi = min(l, r)
        (p, r1), (q, r2) = a, b
        dx, dy, dr = q.x - p.x, q.y - p.y, r1 - r2
        d = hypot(dx, dy)

        # Rounding at an internal contact can create two spurious tangents.
        scale = max(abs(p.x), abs(p.y), abs(q.x), abs(q.y), r1, r2)
        error = min(EPS, 4 * ulp(scale))
        if d - abs(dr) <= error:
            add(hi, a if dr >= 0 else b)
        else:
            # The two common tangent normals solve dx*cos(t) + dy*sin(t) = dr.
            # b wins counterclockwise from the first normal to the second.
            length = sqrt((d - dr) * (d + dr))
            start = atan2(dr * dy - length * dx, dr * dx + length * dy) % tau
            stop = atan2(dr * dy + length * dx, dr * dx - length * dy) % tau
            if start > stop:
                start, stop, a, b = stop, start, b, a

            # At a crossing the support difference changes by length per radian.
            # Bound both the support error and the contact displacement by EPS.
            tol = min(error / length, EPS / max(d, r1, r2))
            # A full turn has no endpoints to snap to.
            if hi - lo < tau:
                start = cut(start, lo, hi, tol)
                stop = cut(stop, lo, hi, tol)
            if lo < start:
                add(start, a)
            if start < stop:
                add(stop, b)
            if stop < hi:
                add(hi, a)

        if l == hi:
            i += 1
        if r == hi:
            j += 1
        lo = hi

    return result


def finalize_hull(hull: Envelope) -> Wire:

    edges: List[Edge] = []

    def connect(p: Point, q: Point) -> Point:
        # Keep the last emitted endpoint if several short gaps accumulate.
        if hypot(q.x - p.x, q.y - p.y) <= EPS:
            return p
        edges.append(Edge.makeLine((p.x, p.y), (q.x, q.y)))
        return q

    # Join the two parts of an arc crossing the angle seam.
    lo = 0.0
    if len(hull) > 1 and hull[0][1] == hull[-1][1]:
        hull.pop()
        lo = hull[-1][0] - tau

    p, r = hull[0][1]
    first = previous = p.offset(r, lo)
    for hi, (c, r) in hull:
        start = c.offset(r, lo)
        previous = connect(previous, start)
        if r:
            # OCCT adds a full turn to very short arcs. Keep a resolvable chord.
            if hi - lo <= Precision.PConfusion_s():
                previous = connect(previous, c.offset(r, hi))
            else:
                arc = Edge.makeCircle(r, (c.x, c.y)).trim(lo, hi)
                # OCCT may have merged the endpoints of a short arc.
                if hi - lo > pi or not arc.IsClosed():
                    if not edges:
                        first = start
                    edges.append(arc)
                    previous = c.offset(r, hi)
        lo = hi
    connect(previous, first)

    data = ShapeExtend_WireData()
    for edge in edges:
        data.Add(edge.wrapped)

    # Match the parameter used by OCCT's FindEdgeTangent for func.face.
    def tangent(edge: Edge):
        start, end = edge.bounds()
        return edge.tangentAt(start + (end - start) / 11, "parameter")

    # Start at a left turn, even when two arcs meet within tolerance.
    for i, a in enumerate(edges):
        b = edges[(i + 1) % len(edges)]
        if tangent(a).cross(tangent(b)).z > Precision.Angular_s():
            data.SetLast(i)
            break

    # Join adjacent vertices without reordering the edges.
    fix = ShapeFix_Wire()
    fix.Load(data)
    fix.FixConnected(2 * EPS)
    result = Wire(fix.Wire())
    if not result.IsClosed():
        raise ValueError("Hull could not be closed")

    return result


def find_hull(edges: Iterable[Edge]) -> Wire:

    arcs, points = convert_and_validate(edges)
    hulls = [arc_envelope(a) for a in arcs]
    hulls.extend([(tau, (p, 0.0))] for p in points)
    if not hulls:
        raise ValueError("No entities specified")

    # Each merge traces one turn of the normal, even for coincident tangents.
    while len(hulls) > 1:
        pairs = [merge(hulls[i], hulls[i + 1]) for i in range(0, len(hulls) - 1, 2)]
        if len(hulls) % 2:
            pairs.append(hulls[-1])
        hulls = pairs

    return finalize_hull(hulls[0])
