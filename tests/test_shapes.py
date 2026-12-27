from cadquery.occ_impl.shapes import (
    Compound,
    Edge,
    Wire,
    Face,
    Shell,
    Vector,
    Shape,
    Solid,
    Vertex,
    wire,
    segment,
    polyline,
    box,
    compound,
    circle,
    plane,
    torus,
    cylinder,
    ellipse,
    spline,
    sweep,
    polygon,
    wireOn,
    vertex,
    fuse,
)

from cadquery.selectors import NearestToPointSelector

from pytest import approx, raises, fixture

from math import pi


@fixture
def simple_box():

    return box(1, 1, 1)


def test_edge_paramAt():

    # paramAt for a segment
    e = segment((0, 0), (0, 1))

    p1 = e.paramAt(Vector(0, 0))
    p2 = e.paramAt(Vector(-1, 0))
    p3 = e.paramAt(Vector(0, 1))

    assert p1 == approx(p2)
    assert p1 == approx(0)
    assert p3 == approx(e.paramAt(1))

    # paramAt for a simple wire
    w1 = wire(e)

    p4 = w1.paramAt(Vector(0, 0))
    p5 = w1.paramAt(Vector(0, 1))

    assert p4 == approx(p1)
    assert p5 == approx(p3)

    # paramAt for a complex wire
    w2 = polyline((0, 0), (0, 1), (1, 1))

    p6 = w2.paramAt(Vector(0, 0))
    p7 = w2.paramAt(Vector(0, 1))
    p8 = w2.paramAt(Vector(0.1, 0.1))

    assert p6 == approx(w2.paramAt(0))
    assert p7 == approx(w2.paramAt(0.5))
    assert p8 == approx(w2.paramAt(0.1 / 2))


def test_located_edge_paramAt():
    """Check that point inversion for a located edge works as expected."""
    edge = segment((0, 0), (10, 0))
    for shape in (edge, wire(edge)):
        located = shape.moved((100, 20, 0))
        points = [located.positionAt(fraction) for fraction in (0.25, 0.75)]

        assert located.paramAt(points[0]) == approx(2.5)
        assert located.params(points) == approx([2.5, 7.5])


def test_face_paramAt():

    f = plane(1, 1)

    u, v = f.paramAt((0.5, 0))

    assert u == approx(0.5)
    assert v == approx(0.0)


def test_face_params():

    f = plane(1, 1)

    us, vs = f.params([(0.49, 0.0), (0.5, 0)])

    u1, u2 = us
    v1, v2 = vs

    assert u1 == approx(0.49)
    assert v1 == approx(0.0)

    assert u2 == approx(0.5)
    assert v2 == approx(0.0)


def test_face_positionAt():

    f = plane(1, 1)

    p = f.positionAt(0.5, 0.5)

    assert p.x == approx(0.5)
    assert p.y == approx(0.5)
    assert p.z == approx(0)


def test_face_positions():

    f = plane(1, 1)

    ps = f.positions([(0, 0), (0.5, 0.5)])

    p1, p2 = ps

    assert p1.x == approx(0)
    assert p1.y == approx(0)
    assert p1.z == approx(0)

    assert p2.x == approx(0.5)
    assert p2.y == approx(0.5)
    assert p2.z == approx(0)


def test_edge_params():

    e = spline([(0, 0), (1, 0), (1, 1), (2, 0), (2, -1)], periodic=True)
    N = 5

    pts_orig = e.sample(N)[0]
    pts = [pt + Vector(0, 0, 1e-1) for pt in pts_orig]

    ps = e.params(pts)

    for i in range(N):
        assert (e.positionAt(ps[i], mode="parameter") - pts_orig[i]).Length == approx(0)


def test_edge_tangents():

    e = circle(1)

    tgts = e.tangents([0, 1], mode="length")

    assert (tgts[0] - Vector(0, 1, 0)).Length == approx(0)
    assert (tgts[0] - tgts[1]).Length == approx(0)

    tgts = e.tangents([0, pi], mode="parameter")

    assert (tgts[1] - Vector(0, -1, 0)).Length == approx(0)
    assert (tgts[0] - tgts[1]).Length == approx(2)


def test_isSolid():

    s = box(1, 1, 1)

    assert Solid.isSolid(s)
    assert Solid.isSolid(compound(s))
    assert not Solid.isSolid(s.faces())


def test_shells():

    s = box(2, 2, 2) - box(1, 1, 1).moved(z=0.5)

    assert s.outerShell().Area() == approx(6 * 4)
    assert len(s.innerShells()) == 1
    assert s.innerShells()[0].Area() == approx(6 * 1)


def test_curvature():

    r = 10

    c = circle(r)
    w = polyline((0, 0), (1, 0), (1, 1))

    assert c.curvatureAt(0) == approx(1 / r)

    curvatures = c.curvatures([0, 0.5])

    assert approx(curvatures[0]) == curvatures[1]

    assert w.curvatureAt(0) == approx(w.curvatureAt(0.5))


def test_normals():

    r1 = 10
    r2 = 1

    t = torus(2 * r1, 2 * r2).faces()

    n1 = t.normalAt((r1, 0, r2))
    n2 = t.normalAt((r1 + r2, 0))

    assert n1.toTuple() == approx((0, 0, 1))
    assert n2.toTuple() == approx((1, 0, 0))

    n3, p3 = t.normalAt(0, 0)

    assert n3.toTuple() == approx((1, 0, 0))
    assert p3.toTuple() == approx((r1 + r2, 0, 0))

    (n4, n5), _ = t.normals((0, 0), (0, pi / 2))

    assert n4.toTuple() == approx((1, 0, 0))
    assert n5.toTuple() == approx((0, 0, 1))


def test_trimming():

    e = segment((0, 0), (0, 1))
    f = plane(1, 1)

    # edge trim
    assert e.trim(0, 0.5).Length() == approx(e.Length() / 2)

    # face trim
    assert f.trim(0, 0.5, -0.5, 0.5).Area() == approx(f.Area() / 2)

    # face trim using wires
    assert f.trim(
        wireOn(f, polygon((0, -0.5), (0.5, -0.5), (0.5, 0.5), (0, 0.5)))
    ).Area() == approx(f.Area() / 2)

    # face trim using wires - single edge case
    assert f.trim(wireOn(f, circle(1))).isValid()

    # face trim using points
    assert f.trim((0, -0.5), (0.5, -0.5), (0.5, 0.5), (0, 0.5)).Area() == approx(
        f.Area() / 2
    )


def test_bin_import_export():

    b = box(1, 1, 1)

    from io import BytesIO

    bio = BytesIO()

    b.exportBin(bio)
    bio.seek(0)

    r = Shape.importBin(bio)

    assert r.isValid()
    assert r.Volume() == approx(1)

    with raises(Exception):
        Shape.importBin(BytesIO())


def test_step_import_export(tmp_path):

    b = box(1, 1, 1)

    fileName = str(tmp_path / "box.step")

    b.exportStep(fileName)

    r = Shape.importStep(fileName)

    assert r.isValid()
    assert r.ShapeType() == "Solid"
    assert r.Volume() == approx(1)

    with raises(Exception):
        Shape.importStep(str(tmp_path / "does_not_exist.step"))


def test_step_import_no_shape(tmp_path):

    # a syntactically valid STEP file that has no shape data in it
    fileName = str(tmp_path / "no_shape.step")

    with open(fileName, "w") as f:
        f.write(
            "ISO-10303-21;\n"
            "HEADER;\n"
            "FILE_DESCRIPTION((''),'2;1');\n"
            "FILE_NAME('empty','2024-01-01T00:00:00',(''),(''),'','','');\n"
            "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 3 1 1 }'));\n"
            "ENDSEC;\n"
            "DATA;\n"
            "ENDSEC;\n"
            "END-ISO-10303-21;\n"
        )

    with raises(ValueError):
        Shape.importStep(fileName)


def test_step_import_multiple_roots(tmp_path):

    b1 = box(1, 1, 1)
    b2 = box(1, 1, 1).moved(3, 0, 0)

    fileName = str(tmp_path / "boxes.step")

    compound(b1, b2).exportStep(fileName)

    r = Shape.importStep(fileName)

    assert r.isValid()
    assert r.ShapeType() == "Compound"
    assert r.Volume() == approx(2)
    assert len(list(r)) == 2


def test_sample():

    e = ellipse(10, 1)
    s = segment((0, 0), (1, 0))

    pts1, params1 = e.sample(10)  # equidistant
    pts2, params2 = e.sample(0.1)  # deflection based
    pts3, params3 = s.sample(10)  # equidistant, open

    assert len(pts1) == len(params1)
    assert len(pts1) == 10  # e is closed

    assert len(pts2) == len(params2)
    assert len(pts2) == 16

    assert len(pts3) == len(params3)
    assert len(pts3) == 10  # s is open


def test_isolines():

    c = cylinder(1, 2).faces("%CYLINDER")

    isos_v = c.isolines([0, 1])
    isos_u = c.isolines([0, 1], "u")

    assert len(isos_u) == 2
    assert len(isos_v) == 2

    assert isos_u[0].Length() == approx(2)
    assert isos_v[0].Length() == approx(pi)


def test_extend():

    f = sweep(spline((0, 0), (0, 1), (2, 0)), spline((0, 0, 0), (0, 1, 1), (0, 1, 5)))
    f_ext = f.extend(1)

    assert f_ext.Area() > f.Area()


def test_remove():

    b = box(2, 2, 2) - box(1, 1, 1).moved(z=0.5)

    assert len(b.Faces()) == 12

    br = b.remove(*b.innerShells())

    assert len(br.Faces()) == 6
    assert br.isValid()


def test_addCavity():

    b1 = box(2, 2, 2)
    b2 = box(1, 1, 1).moved(z=0.5)

    br = b1.addCavity(b2)

    assert len(br.Faces()) == 12
    assert len(br.Shells()) == 2
    assert br.isValid()


def test_replace():

    b = box(1, 1, 1)
    f_top = b.faces(">Z")
    f_top_split = f_top / plane(0.5, 0.5).moved(f_top.Center())

    br1 = b.replace(f_top, f_top_split)

    assert len(br1.Faces()) == len(b.Faces()) + 1
    assert br1.isValid()

    br2 = b.replace(f_top, *f_top_split)  # invoke with individual faces

    assert len(br2.Faces()) == len(b.Faces()) + 1
    assert br2.isValid()


def test_addHole():

    f = plane(1, 1)
    c = circle(0.1)

    f1 = f.addHole(c)

    assert len(f1.innerWires()) == 1
    assert f1.isValid()

    f2 = f.addHole(wire(c))

    assert len(f2.innerWires()) == 1
    assert f2.isValid()

    f3 = f.addHole(*c.moved((-0.3, 0), (0.3, 0)))

    assert len(f3.innerWires()) == 2
    assert f3.isValid()


def test_single_ent_selector():

    bs = box(1, 1, 1).moved((0, 0, 0), (2, 0, 0))

    f = bs.face(">X")

    assert isinstance(f, Face)

    fs = bs.faces(">Z")

    assert isinstance(fs, Compound)
    assert isinstance(fs.face(), Face)

    # check all options
    assert isinstance(f.edge(">Z"), Edge)
    assert isinstance(f.vertex(), Vertex)
    assert isinstance(f.wire(">Z"), Wire)
    assert isinstance(bs.shell(">X"), Shell)
    assert isinstance(bs.solid(">X"), Solid)
    assert isinstance(bs.face(NearestToPointSelector((0, 0, 1))), Face)

    with raises(ValueError):
        bs.face("%CYLINDER")


def test_special():

    c = compound(box(1, 1, 1), box(2, 2, 2), box(3, 3, 3))

    assert isinstance(c[0], Solid)
    assert isinstance(c[-1], Solid)
    assert isinstance(c[:2], Compound)

    cf = c.filter(lambda x: x.Volume() <= 1)
    assert len(cf.Solids()) == 1

    cs = c.sort(lambda x: -x.Volume())
    assert cs[0].Volume() == approx(3 ** 3)


def test_center():

    v = vertex(1, 1, 1)

    for obj in (v, Shape(v.wrapped)):
        c = obj.Center()
        assert c.x == approx(1)
        assert c.y == approx(1)
        assert c.z == approx(1)


def test_closed_ellipse_center():
    """A complete ellipse has its center of mass at its axis origin."""
    edge = Edge.makeEllipse(1, 10)
    for shape in (edge, wire(edge), compound(wire(edge))):
        obj = shape.moved((1, 2, 3))
        assert obj.Center().toTuple() == approx((1, 2, 3))
        assert Shape(obj.wrapped).Center().toTuple() == approx((1, 2, 3))


def test_ellipse_arc_center_of_mass():
    """Adding a chord moves the arc's centroid towards the chord."""
    arc = Edge.makeEllipse(4, 2, angle1=0, angle2=180)
    outline = wire(arc, segment(arc.endPoint(), arc.startPoint()))
    assert 0 < outline.Center().y < arc.Center().y


def test_short_ellipse_arc_center():
    """The endpoints of a short arc can coincide within the kernel tolerance."""
    arc = Edge.makeEllipse(4, 2, angle1=0, angle2=1e-6)
    assert arc.Center().x == approx(4)


def test_reverse(simple_box):

    simple_box = box(1, 1, 1)

    assert simple_box.Volume() > 0

    br = simple_box.reverse()

    # reversed solid will have a negative volume
    assert br.Volume() < 0

    # normals will be pointing in opposite direction
    delta = simple_box.face().normalAt() + br.face().normalAt()
    assert delta.Length == approx(0)


def test_siblings(simple_box):

    f = simple_box.face("<Z")

    siblings_1 = f.siblings(simple_box, "Edge", 1)
    assert siblings_1.size() == 4

    siblings_12 = f.siblings(simple_box, "Edge", (1, 2))
    assert siblings_12.size() == 5

    siblings_2 = f.siblings(simple_box, "Edge", (2,))
    assert siblings_2.size() == 1
    assert (siblings_2.Center() - simple_box.faces(">Z").Center()).Length == approx(0)

    siblings_cmp_12 = simple_box.faces(">Z").siblings(simple_box, "Edge", (1, 2))
    assert siblings_cmp_12.size() == 5

    siblings_cmp_2 = simple_box.faces(">Z").siblings(simple_box, "Edge", (2,))
    assert siblings_cmp_2.size() == 1

    siblings_cmp_edges_12 = simple_box.edges(">Z").siblings(
        simple_box, "Vertex", (1, 2)
    )
    assert siblings_cmp_edges_12.size() == 8

    # more complex shape
    stacked_box = fuse(
        simple_box, simple_box.moved(x=1), simple_box.moved(x=2), simple_box.moved(x=3),
    )

    f = stacked_box.face("<X")

    level_1 = f.siblings(stacked_box, "Vertex", 1)
    level_2 = f.siblings(stacked_box, "Vertex", 2)
    level_3 = f.siblings(stacked_box, "Vertex", 3)
    level_123 = f.siblings(stacked_box, "Vertex", (1, 2, 3))

    assert level_1.size() + level_2.size() + level_3.size() == level_123.size()
    assert set(level_1) | set(level_2) | set(level_3) == set(level_123)


def test_set_ops(simple_box):

    assert (simple_box.faces(">Z") | simple_box.faces("<Z")).size() == 2
    assert (simple_box.faces(">Z") & simple_box.faces("<Z")).size() == 0
    assert (simple_box.faces("|Z") % simple_box.faces("<Z")).size() == 1


def test_start_end():

    seg = segment((0, 0), (1, 0))
    seg_r = seg.reverse()

    assert (seg.startPoint() - seg_r.endPoint()).Length == approx(0)
    assert (seg.endPoint() - seg_r.startPoint()).Length == approx(0)
