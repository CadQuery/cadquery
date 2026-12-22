from itertools import permutations
from math import acos, pi, sqrt

import pytest

import cadquery as cq
from cadquery import hull
from cadquery.func import face


def area(edges):
    return cq.Face.makeFromWires(hull.find_hull(edges)).Area()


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


def test_empty():
    with pytest.raises(ValueError):
        hull.find_hull([])


def test_arc_inside_hull():
    outer = [cq.Edge.makeCircle(20.0, (0, 0, 0)), cq.Edge.makeCircle(20.0, (60, 0, 0))]
    arc = cq.Edge.makeCircle(5.0, (30, 0, 0), angle1=0, angle2=180)

    assert area(outer + [arc]) == pytest.approx(area(outer))


def test_single_circle():
    assert area([cq.Edge.makeCircle(5.0, (0, 0, 0))]) == pytest.approx(25 * pi)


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
    ],
    ids=["circle", "larger radius arc", "internal tangency"],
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
    # the start is the circle's bottom only if the halves are read as one circle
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
    # func.face reads the edges in storage order - keep the march order
    edges = [
        cq.Edge.makeLine(cq.Vector(0, 0), cq.Vector(4, 0)),
        cq.Edge.makeLine(cq.Vector(4, 0), cq.Vector(0, 3)),
        cq.Edge.makeLine(cq.Vector(0, 3), cq.Vector(0, 0)),
    ]

    assert face(hull.find_hull(edges)).normalAt().z == pytest.approx(1)


def test_two_circles():
    edges = [
        cq.Edge.makeCircle(0.7, (-3.8, 2.9, 0)),
        cq.Edge.makeCircle(2.4, (0.8, 4.6, 0)),
    ]

    assert area(edges) == pytest.approx(25.943, abs=1e-3)


@pytest.mark.parametrize("delta", [1e-9, 1e-13])
def test_nearly_equal_radii(delta):
    # The common tangent must not depend on the distance from the origin.
    edges = [cq.Edge.makeCircle(1), cq.Edge.makeCircle(1 + delta, (4, 0, 0))]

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


def test_three_point_arc_endpoints():
    e = cq.Sketch().arc((10, 20), 5, 180, 90)._edges[0]
    (a,), _ = hull.convert_and_validate([e])

    assert (a.s.x, a.s.y) == pytest.approx((e.startPoint().x, e.startPoint().y))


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
