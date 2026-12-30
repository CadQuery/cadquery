from itertools import permutations
from math import acos, pi, sqrt

import pytest

import cadquery as cq
from cadquery import hull
from cadquery.func import face


def area(edges):
    w = hull.find_hull(edges)
    assert w.IsClosed() and w.isValid()
    f = cq.Face.makeFromWires(w)
    assert f.isValid()
    return f.Area()


def test_hull():

    c1 = cq.Edge.makeCircle(0.5, (-1.5, 0.5, 0))
    c2 = cq.Edge.makeCircle(0.5, (1.9, 0.0, 0))
    c3 = cq.Edge.makeCircle(0.2, (0.3, 1.5, 0))
    c4 = cq.Edge.makeCircle(0.2, (1.0, 1.5, 0))
    c5 = cq.Edge.makeCircle(0.1, (0.0, 0.0, 0.0))
    e1 = cq.Edge.makeLine(cq.Vector(0, -0.5), cq.Vector(-0.5, 1.5))
    e2 = cq.Edge.makeLine(cq.Vector(2.1, 1.5), cq.Vector(2.6, 1.5))

    edges = [c1, c2, c3, c4, c5, e1, e2]

    h = hull.find_hull(edges)

    assert len(h.Vertices()) == 11
    assert h.IsClosed()
    assert h.isValid()


def test_validation():

    with pytest.raises(ValueError):

        e1 = cq.Edge.makeEllipse(2, 1)
        c1 = cq.Edge.makeCircle(0.5, (-1.5, 0.5, 0))
        hull.find_hull([c1, e1])


def test_collinear():

    r = 2.5
    spacing = 8.0

    # collinear centres let an inner circle enter the hull as a zero span arc;
    # only some traversal orders reach it, so permute the input
    for n in (3, 4, 5):

        expected = spacing * (n - 1) * 2 * r + pi * r ** 2

        for order in permutations(range(n)):

            edges = [cq.Edge.makeCircle(r, (i * spacing, 0, 0)) for i in order]

            h = hull.find_hull(edges)

            assert h.IsClosed()
            assert h.isValid()
            assert cq.Face.makeFromWires(h).Area() == pytest.approx(expected)


def test_short_arc():
    # The middle circle contributes a tiny arc, not an extra turn.
    r = 50000
    edges = [cq.Edge.makeCircle(r)] + [
        cq.Edge.makeCircle(r, (x, 2.5e-5, 0)) for x in (-2 * r, 2 * r)
    ]
    w = hull.find_hull(edges)
    assert w.IsClosed()
    assert w.Length() == pytest.approx((8 + 2 * pi) * r)


def test_short_arc_with_coincident_vertices():
    # OCCT can give a short arc the same vertex at both ends.
    arc = cq.Edge.makeCircle(1, (2, 0, 0), angle1=0, angle2=0.000003)
    assert area([arc, cq.Edge.makeLine((0, 1), (0, -1))]) == pytest.approx(3)


def test_unresolvable_arc():
    # A single arc shorter than the vertex tolerance cannot enclose a face.
    with pytest.raises(ValueError):
        hull.find_hull([cq.Edge.makeCircle(1, angle1=0, angle2=0.000003)])


@pytest.mark.parametrize("x, y", [(-1.0000001e-6, 4000), (-1e-6, 1e6)])
def test_short_arc_after_translation(x, y):
    # Rounding can put the two ends of the middle arc on the same vertex.
    edges = [
        cq.Edge.makeCircle(1, (0, y)),
        cq.Edge.makeCircle(1, (0, y - 10)),
        cq.Edge.makeCircle(1, (x, y + 10)),
    ]
    w = hull.find_hull(edges)
    assert w.IsClosed() and not any(e.IsClosed() for e in w.Edges())


def test_close_circles():
    # The common tangents are exactly one vertex tolerance long.
    assert area(
        [cq.Edge.makeCircle(1), cq.Edge.makeCircle(1, (0, 1e-7))]
    ) == pytest.approx(pi + 2e-7, abs=1e-7)


def test_tangent_after_translation():
    edges = [
        cq.Edge.makeCircle(2, (x, 0, 0), angle1=a, angle2=a + 180)
        .rotate((0, 0, 0), (0, 0, 1), 37)
        .translate((10000, -10000, 0))
        for x, a in [(-1, 90), (1, 270)]
    ]
    w = hull.find_hull(edges)
    assert w.IsClosed()
    assert w.Length() == pytest.approx(4 + 4 * pi)


def test_eq():

    p = hull.Point(0.0, 0.0)

    assert p == hull.Point(0.0, 0.0)
    assert hash(p) == hash(hull.Point(0.0, 0.0))

    assert p != hull.Point(1.0, 0.0)
    assert p != hull.Arc(p, 1.0, 0.0, 2 * pi)
    assert p != None


@pytest.mark.parametrize("y", [0, -5e-8])
def test_lines_only(y):
    edges = [
        cq.Edge.makeLine(cq.Vector(0, 0), cq.Vector(4, y)),
        cq.Edge.makeLine(cq.Vector(4, y), cq.Vector(0, 3)),
        cq.Edge.makeLine(cq.Vector(0, 3), cq.Vector(0, 0)),
    ]

    assert area(edges) == pytest.approx(6.0)


def test_short_segments():
    # Successive gaps fit the vertex tolerance, their sum does not.
    edges = [
        cq.Edge.makeLine((-1, sign), p)
        for sign in (-1, 1)
        for p in [(1, sign * 1.2e-7), (1 + 2e-8, sign * 4e-8)]
    ]
    assert area(edges) == pytest.approx(2.0)


def test_empty():
    with pytest.raises(ValueError):
        hull.find_hull([])


@pytest.mark.parametrize(
    "outer, arc",
    [
        (
            [cq.Edge.makeCircle(20), cq.Edge.makeCircle(20, (60, 0, 0))],
            cq.Edge.makeCircle(5, (30, 0, 0), angle1=0, angle2=180),
        ),
        # Scaling the circle by half about (4, -2) preserves both tangents.
        (
            [cq.Edge.makeCircle(2), cq.Edge.makeLine((-1, 4), (4, -2))],
            cq.Edge.makeCircle(1, (2, -1, 0)),
        ),
        (
            [cq.Edge.makeCircle(1, (0, 1, 0)), cq.Edge.makeCircle(2, (4, 2, 0))],
            cq.Edge.makeCircle(1, (4, 1, 0)),
        ),
        # The middle disk is a 1:7 blend of the outer two.
        (
            [cq.Edge.makeCircle(3, (0.3, 0)), cq.Edge.makeCircle(1, (2.3002, 0))],
            cq.Edge.makeCircle(1.25, (2.050175, 0)),
        ),
    ],
    ids=["interior", "shared tangents", "same contact", "short common tangent"],
)
def test_arc_inside_hull(outer, arc):
    expected = area(outer)
    for a, b in permutations(outer):
        assert area([a, arc, b]) == pytest.approx(expected)


def test_single_circle():
    assert area([cq.Edge.makeCircle(5.0, (0, 0, 0))]) == pytest.approx(25 * pi)


def test_short_tangents():
    # Each tangent is shorter than the vertex tolerance, but together they span it.
    edge = cq.Edge.makeLine((0, 0), (1 + 2 ** -49, 0))
    assert area([cq.Edge.makeCircle(1), edge]) == pytest.approx(pi)


def test_march_closes():
    edges = [
        cq.Edge.makeCircle(6.0, (0, 12, 0)),
        cq.Edge.makeLine(cq.Vector(-2, 5), cq.Vector(9, 10)),
    ]

    h = cq.Face.makeFromWires(hull.find_hull(edges))

    for v in edges[1].Vertices():
        assert h.distance(v) == pytest.approx(0.0)


def test_arc_endpoints():
    a = hull.Arc(hull.Point(10.0, 20.0), 1.0, 0.0, pi)

    assert (a.s.x, a.s.y) == pytest.approx((11.0, 20.0))
    assert (a.e.x, a.e.y) == pytest.approx((9.0, 20.0))


@pytest.mark.parametrize(
    "inner",
    [
        cq.Edge.makeCircle(5.0, (2, 0, 0)),
        cq.Edge.makeLine(cq.Vector(-3, 0), cq.Vector(3, 0)),
        cq.Edge.makeLine(cq.Vector(0, 20), cq.Vector(0, 10)),
    ],
    ids=["circle", "line", "line from the circle"],
)
def test_geometry_inside_circle(inner):
    outer = [cq.Edge.makeCircle(20.0, (0, 0, 0)), cq.Edge.makeCircle(20.0, (60, 5, 0))]

    assert area(outer + [inner]) == pytest.approx(area(outer))


@pytest.mark.parametrize(
    "inner",
    [
        cq.Edge.makeCircle(5.0, (2, 0, 0)),
        cq.Edge.makeCircle(40.0, (0, -40, 0), angle1=80, angle2=100),
        cq.Edge.makeCircle(5.0, (0, -15, 0)),
        cq.Edge.makeCircle(5.0, (0, 15, 0)).rotate((0, 0, 0), (0, 0, 1), 180),
    ],
    ids=["circle", "larger radius arc", "internal tangency", "rotated tangency"],
)
def test_circle_with_nested_only(inner):
    for edges in permutations([cq.Edge.makeCircle(20.0), inner]):
        assert area(edges) == pytest.approx(400 * pi)


@pytest.mark.parametrize(
    "pieces",
    [
        [
            cq.Edge.makeCircle(5.0, (0, 0, 0), angle1=0, angle2=180),
            cq.Edge.makeCircle(5.0, (0, 0, 0), angle1=180, angle2=360),
        ],
        [
            cq.Edge.makeThreePointArc(
                cq.Vector(5, 0), cq.Vector(0, 5), cq.Vector(-5, 0)
            ),
            cq.Edge.makeCircle(5.0, (0, 0, 0)),
        ],
    ],
    ids=["halves", "three-point arc over a circle"],
)
def test_coincident_arcs(pieces):
    # The segment lies inside the circle regardless of how it is split.
    segment = cq.Edge.makeLine(cq.Vector(-2, -3), cq.Vector(2, -3))

    for order in permutations(pieces):
        assert area(list(order) + [segment]) == pytest.approx(25 * pi)


def test_intersecting_circles():
    # a fuse splits each circle at the seam and at the intersections
    edges = cq.Sketch().push([(-19, 0), (19, 0)]).circle(35).reset()._faces.Edges()

    assert len(edges) == 6
    assert area(edges) == pytest.approx(38 * 70 + pi * 35 ** 2)


def test_hull_contains_input():
    # the line end at (20, 0) lies on the +x axis of the circle, the 0/2pi seam
    edges = [
        cq.Edge.makeCircle(5.0, (0, 0, 0)),
        cq.Edge.makeLine(cq.Vector(20, 0), cq.Vector(20, 10)),
    ]

    h = cq.Face.makeFromWires(hull.find_hull(edges))

    assert h.distance(cq.Vertex.makeVertex(20, 0, 0)) == pytest.approx(0.0)


def test_rotation_invariance():
    def shape(dx, dy):
        return [
            cq.Edge.makeCircle(20.0, (0, 0, 0)),
            cq.Edge.makeCircle(10.0, (dx, dy, 0)),
            cq.Edge.makeCircle(10.0, (-dx, -dy, 0)),
        ]

    assert area(shape(0, 40)) == pytest.approx(area(shape(40, 0)))


def test_hull_face_normal():
    # func.face reads the edges in storage order, not traversal order.
    edges = [
        cq.Edge.makeLine(cq.Vector(0, 0), cq.Vector(4, 0)),
        cq.Edge.makeLine(cq.Vector(4, 0), cq.Vector(0, 3)),
        cq.Edge.makeLine(cq.Vector(0, 3), cq.Vector(0, 0)),
    ]

    assert face(hull.find_hull(edges)).normalAt().z == pytest.approx(1)


@pytest.mark.parametrize(
    "other",
    [
        cq.Edge.makeCircle(1, (0, 0), angle1=90, angle2=270),
        cq.Edge.makeCircle(
            sqrt(2), (1 - 5e-8, 3.5e-8), angle1=135.000002, angle2=225.0000021
        ),
    ],
    ids=["unequal sweeps", "rounded endpoints"],
)
def test_lens_face_normal(other):
    arc = cq.Edge.makeCircle(sqrt(2), (-1, 0), angle1=315, angle2=45)
    for angle in (0, 180):
        edges = [e.rotate((0, 0, 0), (0, 0, 1), angle) for e in (arc, other)]
        assert face(hull.find_hull(edges)).normalAt().z == pytest.approx(1)


def test_two_circles():
    edges = [
        cq.Edge.makeCircle(0.7, (-3.8, 2.9, 0)),
        cq.Edge.makeCircle(2.4, (0.8, 4.6, 0)),
    ]

    assert area(edges) == pytest.approx(25.943, abs=1e-3)


def test_nearly_equal_radii():
    # The common tangent must not depend on the distance from the origin.
    edges = [cq.Edge.makeCircle(1), cq.Edge.makeCircle(1 + 1e-13, (4, 0, 0))]

    for x in (0, 10000):
        assert area([e.translate((x, x, 0)) for e in edges]) == pytest.approx(8 + pi)


@pytest.mark.parametrize("start", [0, 180])
def test_arc_tangent_to_inner_circle(start):
    edges = [
        cq.Edge.makeCircle(2, angle1=start, angle2=start + 180),
        cq.Edge.makeCircle(1, (1, 0, 0)),
    ]

    # Half disc, triangle up to the tangent and sector of the inner circle.
    assert area(edges) == pytest.approx(2 * pi + sqrt(2) + acos(-1 / 3) / 2)


def test_partial_arc():
    edges = [
        cq.Edge.makeCircle(10.0, (0, 0, 0), angle1=0, angle2=180),
        cq.Edge.makeLine(cq.Vector(-30, 20), cq.Vector(30, 20)),
    ]

    h = cq.Face.makeFromWires(hull.find_hull(edges))

    # the hull of a half disc and a line above it cannot dip below y = 0
    assert h.BoundingBox().ymin == pytest.approx(0.0)


@pytest.mark.parametrize("start, sweep", [(180, 90), (270, -90)])
def test_three_point_arc_endpoints(start, sweep):
    box = cq.Sketch().arc((10, 20), 5, start, sweep).hull().val().BoundingBox()
    assert (box.xmin, box.ymin, box.xmax, box.ymax) == pytest.approx((5, 15, 10, 20))


@pytest.mark.parametrize(
    "edges, expected",
    [
        (
            [
                cq.Edge.makeLine(cq.Vector(-1, 0), cq.Vector(1, 0)),
                cq.Edge.makeCircle(1.0, (0, 0, 0), angle1=0, angle2=180),
            ],
            pi / 2,
        ),
        (
            [
                cq.Edge.makeLine(cq.Vector(2, 0), cq.Vector(0, 2)),
                cq.Edge.makeCircle(0.5, (2, 2, 0), angle1=180, angle2=270),
            ],
            1.875,
        ),
        (
            [
                cq.Edge.makeLine(cq.Vector(2, 0), cq.Vector(0, 2)),
                cq.Edge.makeCircle(0.5, (2, 2, 0), angle1=0, angle2=90),
            ],
            3 + pi / 16,
        ),
        (
            [
                cq.Edge.makeCircle(1, angle1=90, angle2=270),
                cq.Edge.makeCircle(1, (4, 0, 0), angle1=270, angle2=90),
            ],
            8 + pi,
        ),
        (
            [
                cq.Edge.makeCircle(1, angle1=315, angle2=45),
                cq.Edge.makeCircle(1, angle1=0, angle2=15),
                cq.Edge.makeCircle(1, angle1=30, angle2=135),
            ],
            pi / 2,
        ),
        (
            [
                cq.Edge.makeCircle(1, angle1=0, angle2=90).reverse(),
                cq.Edge.makeCircle(1, angle1=180, angle2=270),
            ],
            1 + pi / 2,
        ),
    ],
    ids=["half disc", "concave arc", "convex arc", "capsule", "overlap", "gaps"],
)
def test_arc_as_entity(edges, expected):
    assert area(edges) == pytest.approx(expected)


@pytest.mark.parametrize("r, expected", [(2, 8 + 2 * pi), (1, 2 * pi)])
def test_circle_tangent_to_diameter(r, expected):
    arc = cq.Edge.makeCircle(2, angle1=0, angle2=180)
    circle = cq.Edge.makeCircle(r, (0, r, 0))

    for edges in permutations([arc, circle]):
        assert area(edges) == pytest.approx(expected)
