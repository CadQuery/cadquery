from typing import Dict, List, Tuple, Union, Iterable, Optional, Set
from bisect import bisect_left, bisect_right
from itertools import product
from math import pi, sin, cos, atan2, sqrt, inf, degrees, radians, floor
from numpy import argmin
from OCP.Precision import Precision

from .occ_impl.shapes import Edge, Wire, wire
from .occ_impl.geom import Vector


"""
Convex hull for line segments and circular arcs based on
Yue, Y., Murray, J. L., Corney, J. R., & Clark, D. E. R. (1999).
Convex hull of a planar set of straight and circular line segments. Engineering Computations.

"""

Arcs = List["Arc"]
Points = List["Point"]
Entity = Union["Arc", "Point"]
Hull = List[Union["Arc", "Point", "Segment"]]

# angular tolerance in radians
TOL = radians(1e-9)
EPS = Precision.Confusion_s()


class Point:

    x: float
    y: float

    def __init__(self, x: float, y: float):

        self.x = x
        self.y = y

    def __repr__(self):

        return f"( {self.x},{self.y} )"

    def __hash__(self):

        return hash((self.x, self.y))

    def __eq__(self, other):

        return type(self) == type(other) and (self.x, self.y) == (other.x, other.y)


class Segment:

    a: Point
    b: Point

    def __init__(self, a: Point, b: Point):

        self.a = a
        self.b = b


class Arc:

    c: Point
    s: Point
    e: Point
    r: float
    a1: float
    a2: float
    ac: float

    def __init__(self, c: Point, r: float, a1: float, a2: float):

        self.c = c
        self.r = r
        self.a1 = a1
        self.a2 = a2

        self.s = Point(c.x + r * cos(a1), c.y + r * sin(a1))
        self.e = Point(c.x + r * cos(a2), c.y + r * sin(a2))
        self.ac = 2 * pi - (a1 - a2)

    def is_circle(self) -> bool:

        return self.a2 - self.a1 == 2 * pi

    def covers(self, angle: float) -> bool:

        delta = (angle - self.a1) % (2 * pi)
        return delta <= self.a2 - self.a1 + TOL or delta >= 2 * pi - TOL

    def passes(self, p: Point) -> bool:

        dx, dy = p.x - self.c.x, p.y - self.c.y

        return abs(sqrt(dx ** 2 + dy ** 2) - self.r) <= EPS and self.covers(
            atan2p(dx, dy)
        )


def atan2p(x, y):

    rv = atan2(y, x)

    if rv < 0:
        rv = (2 * pi + rv) % (2 * pi)

    return rv


def arc_bounds(e: Edge, c: Point) -> Tuple[float, float]:

    if e.IsClosed():
        return 0.0, 2 * pi

    t1, tm, t2 = (
        atan2p(v.x - c.x, v.y - c.y)
        for v in (e.startPoint(), e.positionAt(0.5), e.endPoint())
    )

    if (tm - t1) % (2 * pi) > (t2 - t1) % (2 * pi):
        t1, t2 = t2, t1

    return t1, t1 + (t2 - t1) % (2 * pi)


def merge_spans(spans: List[Tuple[float, float]]) -> List[Tuple[float, float]]:

    # Split at zero so that a wrapped arc can overlap several other pieces.
    pieces = []
    for a1, a2 in spans:
        if a2 > 2 * pi:
            pieces.append((0.0, a2 - 2 * pi))
            a2 = 2 * pi
        pieces.append((a1, a2))

    pieces.sort()
    rv = [pieces[0]]

    for a1, a2 in pieces[1:]:
        b1, b2 = rv[-1]

        if a1 <= b2 + TOL:
            rv[-1] = b1, max(a2, b2)
        else:
            rv.append((a1, a2))

    if len(rv) > 1 and rv[0][0] + 2 * pi <= rv[-1][1] + TOL:
        a1, _ = rv.pop()
        rv[0] = a1, rv[0][1] + 2 * pi

    if rv[0][1] - rv[0][0] >= 2 * pi - TOL:
        return [(0.0, 2 * pi)]

    return rv


Cells = Dict[Tuple[int, ...], Tuple[float, ...]]


def match(cells: Cells, *coords: float) -> Tuple[float, ...]:

    # Nearby points or circles can fall on opposite sides of a cell boundary.
    cell = tuple(floor(x / EPS) for x in coords)
    if cell in cells:
        return cells[cell]

    for key in product(*(range(i - 1, i + 2) for i in cell)):
        other = cells.get(key)
        if other and all(abs(x - y) <= EPS for x, y in zip(coords, other)):
            return other

    cells[cell] = coords
    return coords


def convert_and_validate(edges: Iterable[Edge]) -> Tuple[List[Arc], List[Point]]:

    cells: Cells = {}
    circles: Dict[Tuple[Point, float], List[Tuple[float, float]]] = {}
    vertices: Set[Point] = set()

    for e in edges:
        gt = e.geomType()

        if gt == "LINE":
            for v in (e.startPoint(), e.endPoint()):
                vertices.add(Point(v.x, v.y))

        elif gt == "CIRCLE":
            c = e.arcCenter()
            x, y, r = match(cells, c.x, c.y, e.radius())
            p = Point(x, y)
            circles.setdefault((p, r), []).append(arc_bounds(e, p))

        else:
            raise ValueError("Unsupported geometry {gt}")

    if not circles:
        return [], list(vertices)

    arcs = [
        Arc(c, r, a1, a2)
        for (c, r), spans in circles.items()
        for a1, a2 in merge_spans(spans)
    ]

    # The ends of an arc are entities of their own, shared with adjoining edges.
    points: Dict[Tuple[float, ...], Point] = {}

    def endpoint(p: Point) -> Point:
        return points.setdefault(match(cells, p.x, p.y), p)

    for p in vertices:
        endpoint(p)
    for a in arcs:
        if not a.is_circle():
            a.s = endpoint(a.s)
            a.e = endpoint(a.e)

    # A point on the body of an arc adds nothing to the hull.
    ordered = sorted(points.values(), key=lambda p: p.x)
    xs = [p.x for p in ordered]
    covered: Set[Point] = set()
    for a in arcs:
        lo = bisect_left(xs, a.c.x - a.r - EPS)
        hi = bisect_right(xs, a.c.x + a.r + EPS)
        for p in ordered[lo:hi]:
            if p is not a.s and p is not a.e and a.passes(p):
                covered.add(p)

    return arcs, [p for p in points.values() if p not in covered]


def select_lowest_point(points: Points) -> Tuple[Point, int]:

    ix = min(range(len(points)), key=lambda i: (points[i].y, points[i].x))

    return points[ix], ix


def select_lowest_arc(arcs: Arcs) -> Optional[Tuple[Point, Arc]]:

    arcs = [a for a in arcs if a.covers(1.5 * pi)]

    if not arcs:
        return None

    # At internal tangency the larger circle is on the outside.
    a = min(arcs, key=lambda a: (a.c.y - a.r, a.c.x, -a.r))

    return Point(a.c.x, a.c.y - a.r), a


def select_lowest(arcs: Arcs, points: Points) -> Entity:

    rv: Entity

    p_lowest = select_lowest_point(points) if points else None
    a_lowest = select_lowest_arc(arcs) if arcs else None

    if p_lowest is None and a_lowest:
        rv = a_lowest[1]
    elif p_lowest is not None and a_lowest is None:
        rv = p_lowest[0]
    elif p_lowest and a_lowest:
        _, ix = select_lowest_point([p_lowest[0], a_lowest[0]])
        rv = p_lowest[0] if ix == 0 else a_lowest[1]
    else:
        raise ValueError("No entities specified")

    return rv


def pt_pt(p1: Point, p2: Point) -> Tuple[float, Segment]:

    angle = 0

    dx, dy = p2.x - p1.x, p2.y - p1.y

    if (dx, dy) != (0, 0):
        angle = atan2p(dx, dy)

    return angle, Segment(p1, p2)


class NoTangent(Exception):
    pass


def _pt_arc(p: Point, a: Arc) -> Tuple[float, float, float, float]:

    x, y = p.x, p.y

    r = a.r
    xc, yc = a.c.x, a.c.y
    dx, dy = x - xc, y - yc
    l = sqrt(dx ** 2 + dy ** 2)

    if l <= r + EPS:
        raise NoTangent

    x1 = r ** 2 / l ** 2 * dx - r / l ** 2 * sqrt(l ** 2 - r ** 2) * dy + xc
    y1 = r ** 2 / l ** 2 * dy + r / l ** 2 * sqrt(l ** 2 - r ** 2) * dx + yc
    x2 = r ** 2 / l ** 2 * dx + r / l ** 2 * sqrt(l ** 2 - r ** 2) * dy + xc
    y2 = r ** 2 / l ** 2 * dy - r / l ** 2 * sqrt(l ** 2 - r ** 2) * dx + yc

    return x1, y1, x2, y2


def pt_arc(p: Point, a: Arc) -> Tuple[float, Segment]:

    if p is a.s:
        return (a.a1 + pi / 2) % (2 * pi), Segment(p, p)

    x, y = p.x, p.y
    x1, y1, _, _ = _pt_arc(p, a)

    if not a.covers(atan2p(x1 - a.c.x, y1 - a.c.y)):
        raise NoTangent

    return atan2p(x1 - x, y1 - y), Segment(p, Point(x1, y1))


def arc_pt(a: Arc, p: Point) -> Tuple[float, Segment]:

    if p is a.e:
        return (a.a2 + pi / 2) % (2 * pi), Segment(p, p)

    x, y = p.x, p.y
    _, _, x2, y2 = _pt_arc(p, a)

    if not a.covers(atan2p(x2 - a.c.x, y2 - a.c.y)):
        raise NoTangent

    return atan2p(x - x2, y - y2), Segment(Point(x2, y2), p)


def arc_arc(a1: Arc, a2: Arc) -> Tuple[float, Segment]:

    dx, dy = a2.c.x - a1.c.x, a2.c.y - a1.c.y
    dr = a1.r - a2.r
    d2 = dx * dx + dy * dy

    if d2 <= (abs(dr) + EPS) ** 2:
        # At internal tangency the hull can switch only at an end of the outer arc.
        if dr > EPS and not a1.is_circle() and a2.passes(a1.e):
            return arc_pt(a1, a1.e)
        if dr < -EPS and not a2.is_circle() and a1.passes(a2.s):
            return pt_arc(a2.s, a2)
        raise NoTangent

    # Choose the common tangent that keeps both centres on the left.
    length = sqrt(d2 - dr * dr)
    nx = (dr * dx + length * dy) / d2
    ny = (dr * dy - length * dx) / d2
    angle = atan2p(nx, ny)

    if not (a1.covers(angle) and a2.covers(angle)):
        raise NoTangent

    p1 = Point(a1.c.x + nx * a1.r, a1.c.y + ny * a1.r)
    p2 = Point(a2.c.x + nx * a2.r, a2.c.y + ny * a2.r)

    return pt_pt(p1, p2)


NO_TANGENT = inf, Segment(Point(inf, inf), Point(inf, inf))


def get_angle(current: Entity, e: Entity) -> Tuple[float, Segment]:

    if current is e:
        return NO_TANGENT

    try:
        if isinstance(current, Point):
            if isinstance(e, Point):
                return pt_pt(current, e)
            else:
                return pt_arc(current, e)
        else:
            if isinstance(e, Point):
                return arc_pt(current, e)
            else:
                return arc_arc(current, e)
    except NoTangent:
        return NO_TANGENT


def update_hull(
    current_e: Entity,
    ix: int,
    entities: List[Entity],
    angles: List[float],
    segments: List[Segment],
    hull: Hull,
) -> Tuple[Entity, float]:

    next_e = entities[ix]
    connecting_seg = segments[ix]

    if isinstance(next_e, Point):
        entities.pop(ix)

    hull.extend((connecting_seg, next_e))

    return next_e, angles[ix]


def finalize_hull(hull: Hull) -> Wire:

    rv = []

    for el_p, el, el_n in zip(hull, hull[1:], hull[2:]):

        if isinstance(el, Segment):
            if el.a is not el.b:
                rv.append(Edge.makeLine(Vector(el.a.x, el.a.y), Vector(el.b.x, el.b.y)))
        elif (
            isinstance(el, Arc)
            and isinstance(el_p, Segment)
            and isinstance(el_n, Segment)
        ):
            a1 = degrees(atan2p(el_p.b.x - el.c.x, el_p.b.y - el.c.y))
            a2 = degrees(atan2p(el_n.a.x - el.c.x, el_n.a.y - el.c.y))

            if abs(a2 - a1) > degrees(TOL):
                rv.append(
                    Edge.makeCircle(el.r, Vector(el.c.x, el.c.y), angle1=a1, angle2=a2)
                )

    el1 = hull[1]
    if isinstance(el, Segment) and isinstance(el_n, Arc) and isinstance(el1, Segment):
        a1 = degrees(atan2p(el.b.x - el_n.c.x, el.b.y - el_n.c.y))
        a2 = degrees(atan2p(el1.a.x - el_n.c.x, el1.a.y - el_n.c.y))

        rv.append(
            Edge.makeCircle(el_n.r, Vector(el_n.c.x, el_n.c.y), angle1=a1, angle2=a2)
        )

    return wire(*rv)


def find_hull(edges: Iterable[Edge]) -> Wire:

    # initialize the hull
    rv: Hull = []

    # split into arcs and points
    arcs, points = convert_and_validate(edges)

    # select the starting element
    start = select_lowest(arcs, points)
    rv.append(start)

    # initialize
    entities: List[Entity] = []
    entities.extend(arcs)
    entities.extend(points)

    current_e = start
    current_angle = 0.0

    # march around
    while True:

        angles = []
        segments = []

        for e in entities:
            angle, segment = get_angle(current_e, e)
            # The closing tangent at the bottom completes a turn.
            if e is start and angle < current_angle and angle <= TOL:
                angle += 2 * pi
            angles.append(angle if angle >= current_angle else inf)
            segments.append(segment)

        # nothing left to reach: closed if back at the start, stuck otherwise
        if min(angles, default=inf) == inf:
            # With no outgoing tangent, only a full circle can be the hull.
            if len(rv) == 1 and isinstance(start, Arc) and start.is_circle():
                return Wire.assembleEdges(
                    [Edge.makeCircle(start.r, Vector(start.c.x, start.c.y))]
                )
            if current_e is not start or len(rv) == 1:
                raise ValueError("Hull could not be closed")
            break

        next_ix = int(argmin(angles))
        current_e, current_angle = update_hull(
            current_e, next_ix, entities, angles, segments, rv
        )

    # convert back to Edges and return
    return finalize_hull(rv)
