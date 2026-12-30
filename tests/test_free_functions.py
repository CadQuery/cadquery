from cadquery.func import (
    vertex,
    segment,
    polyline,
    polygon,
    rect,
    circle,
    ellipse,
    arc,
    bezier,
    helix,
    plane,
    box,
    cylinder,
    sphere,
    torus,
    cone,
    spline,
    text,
    clean,
    fill,
    cap,
    extrude,
    fillet,
    chamfer,
    revolve,
    offset,
    loft,
    sweep,
    cut,
    fuse,
    intersect,
    wire,
    face,
    shell,
    solid,
    compound,
    Location,
    Shape,
    Compound,
    Edge,
    Face,
    Shell,
    check,
    Vector,
    closest,
    imprint,
    setThreads,
    project,
    edgeOn,
    faceOn,
    offset2D,
    prism,
    hollow,
    chamfer2D,
    fillet2D,
    draft,
    isSubshape,
    Solid,
    hlr,
)

from cadquery.occ_impl.shapes import (
    History,
    _get_one_wire,
    _get_wires,
    _get,
    _get_one,
    _get_edges,
    _adaptor_curve_to_edge,
    _shape_to_faces_shells,
    _get_faces,
    _combine_hist_dict,
    enclose,
    split,
    _compound,
)

from OCP.BOPAlgo import BOPAlgo_CheckStatus

import pytest
from pytest import approx, raises, fixture
from contextlib import chdir
from math import pi, sqrt


@pytest.fixture(scope="function")
def tmpdir(tmp_path_factory):
    return tmp_path_factory.mktemp("free_functions")


@pytest.fixture
def box_shape():

    return box(1, 1, 1)


# %% test utils


def assert_all_valid(*objs: Shape):

    for o in objs:
        assert o.isValid()


def vector_equal(v1, v2):

    return v1.toTuple() == approx(v2.toTuple())


# %% utils


def test_utils():

    r1 = _get_one_wire(rect(1, 1))

    assert r1.ShapeType() == "Wire"

    r2 = list(_get_wires(compound(r1, r1.moved(Location(0, 0, 1)))))

    assert len(r2) == 2
    assert all(el.ShapeType() == "Wire" for el in r2)

    with raises(ValueError):
        list(_get_wires(box(1, 1, 1)))

    r3 = list(_get(box(1, 1, 1).moved(Location(), Location(2, 0, 0)), Solid))

    assert (len(r3)) == 2
    assert all(el.ShapeType() == "Solid" for el in r3)

    with raises(ValueError):
        list(_get(box(1, 1, 1), Shell))

    with raises(ValueError):
        list(_get(compound(box(1, 1, 1)), Shell))

    r4 = _get_one(compound(box(1, 1, 1), box(2, 2, 2)), Solid)

    assert r4.ShapeType() == "Solid"

    with raises(ValueError):
        _get_one(rect(1, 1), (Solid, Shell))

    with raises(ValueError):
        _get_one(compound(rect(1, 1)), (Solid, Shell))

    with raises(ValueError):
        list(_get_edges(fill(circle(1))))

    r5 = _get_faces(plane(1, 1), rect(1, 1), circle(1.0), compound(circle(1.0)))

    assert len(list(r5)) == 4

    with raises(ValueError):
        list(_get_faces(vertex(0, 0, 0)))


def test_adaptor_curve_to_edge():

    from OCP.gp import gp_Hypr, gp_Parab, gp_Ax2
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
    from OCP.TopoDS import TopoDS_Edge

    # make some dummy edges with different geometries
    lin = segment(Vector(), Vector(0, 1))
    bez = Edge.makeBezier([Vector(), Vector(0, 0, 1)])
    spl = spline([Vector(), Vector(0, 0, 1)])
    circ = circle(1)
    el = ellipse(2, 1)
    off = wire(el).offset2D(-0.1, kind="tangent")[0].Edges()[0]
    hypr = Edge(BRepBuilderAPI_MakeEdge(gp_Hypr(gp_Ax2(), 2, 1)).Edge())
    parab = Edge(BRepBuilderAPI_MakeEdge(gp_Parab()).Edge())

    # smoke test
    for s in (lin, bez, spl, circ, el, off, hypr, parab):
        e = _adaptor_curve_to_edge(s._geomAdaptor().Curve(), 0, 1)

        assert isinstance(e, TopoDS_Edge)


def test__shape_to_faces_shells():

    # bad weather tests
    with raises(ValueError):
        _shape_to_faces_shells(compound(vertex(1, 0, 0), vertex(0, 0, 0)).wrapped)

    with raises(ValueError):
        _shape_to_faces_shells(vertex(0, 0, 0).wrapped)


def test__compound(box_shape):

    res1 = _compound(box_shape.wrapped)
    assert isinstance(res1, Compound)

    res2 = _compound([box_shape.wrapped])
    assert isinstance(res2, Compound)


# %% constructors


def test_constructors():

    # wire
    e1 = segment((0, 0), (0, 1))
    e2 = segment((0, 1), (1, 1))
    e3 = segment((1, 1), (1, 0))
    e4 = segment((1, 0), (0, 0))

    w1 = wire(e1, e2, e3, e4)
    w2 = wire((e1, e2, e3, e4))

    assert w1.Length() == approx(4)
    assert w2.Length() == approx(4)

    # face
    f1 = face(w1, circle(0.1).moved(Location(0.5, 0.5, 0)))
    f2 = face((w1,))

    assert f1.Area() < 1
    assert len(f1.Wires()) == 2
    assert f2.Area() == approx(1)
    assert len(f2.Wires()) == 1

    with raises(ValueError):
        face(e1)

    # shell
    b = box(1, 1, 1)

    sh1 = shell(b.Faces())
    sh2 = shell(*b.Faces())
    sh3 = shell(torus(1, 0.1).Faces())  # check for issues when sewing single face

    assert sh1.Area() == approx(6)
    assert sh2.Area() == approx(6)
    assert sh3.isValid()

    # compound
    c1 = compound(b.Faces())
    c2 = compound(*b.Faces())

    assert len(list(c1)) == 6
    assert len(list(c2)) == 6

    for f in list(c1) + list(c2):
        assert f.ShapeType() == "Face"


def test_sewing():

    b = box(1, 1, 1)
    ftop = b.faces(">Z")
    sh = b.remove(ftop)

    # regular local sewing
    history1 = History()
    res1 = shell(sh.faces("not <Z"), ftop, ctx=(sh, ftop), history=history1)

    assert res1.isValid()
    assert res1.Area() == approx(6)
    assert ftop in history1[-1]._images

    # regular local sewing - with Shape context
    history2 = History()
    res2 = shell(sh.faces("not <Z"), ftop, ctx=compound(sh, ftop), history=history2)

    assert res2.isValid()
    assert res2.Area() == approx(6)
    assert ftop in history2[-1]._images

    # non-manifold sewing
    res3 = shell(sh.faces(), ftop, ftop.moved(x=1), manifold=False)

    assert res3.isValid()
    assert not solid(res3).isValid()
    assert isinstance(res3, Shell)

    # manifold sewing (default) - results in a compound
    res3 = shell(sh.faces(), ftop, ftop.moved(x=1), manifold=True)

    assert res3.isValid()
    assert isinstance(res3, Compound)


def test_solid():

    b = box(1, 1, 1)
    b_large = box(10, 10, 1)
    b_small = box(0.1, 0.1, 0.1).moved(b_large)
    sphere1 = sphere(0.1).moved(b_large)
    sphere2 = sphere1.moved(x=2)

    # solid
    s1 = solid(b.Faces())
    s2 = solid(*b.Faces())

    assert s1.Volume() == approx(1)
    assert s2.Volume() == approx(1)

    # solid with voids
    b1 = box(0.1, 0.1, 0.1)

    s3 = solid(b.Faces(), b1.moved([(0.2, 0, 0.5), (-0.2, 0, 0.5)]).Faces())

    assert s3.Volume() == approx(1 - 2 * 0.1 ** 3)

    # solid from shells
    s4 = solid(b.shells())

    assert s4.Volume() == approx(1)

    # check history handling
    hist = History()
    s4 = solid(
        b.Faces(), b1.moved([(0.2, 0, 0.5), (-0.2, 0, 0.5)]).Faces(), history=hist
    )

    final_faces = s4.Faces()
    final_faces_history = hist[-1]._images
    for f in final_faces:
        assert f in final_faces_history

    # solid with multiple periodic voids
    s5 = solid(b_large.Faces(), inner=sphere1.Faces() + sphere2.Faces())

    assert s5.isValid()
    assert s5.Volume() == approx(b_large.Volume() - 2 * sphere1.Volume())

    # solid with multiple simple voids
    s6 = solid(b_large.Faces(), inner=b_small.Faces() + b_small.moved(x=1).Faces())

    assert s6.isValid()
    assert s6.Volume() == approx(b_large.Volume() - 2 * b_small.Volume())


def test_edgeOn():

    # make a base face
    f = torus(10, 4).faces()

    # construct an edge with points
    e1 = edgeOn(f, [(0, 0), (0, 1), (1, 1), (1, 0)], periodic=True)

    assert e1.isValid()
    assert e1.hasPCurve(f)

    # use it to make a face
    f1 = f.trim(wire(e1))

    assert f1.isValid()

    # construct in uv space directly
    e2 = edgeOn(f, circle(0.3))

    assert e2.isValid()
    assert e2.hasPCurve(f)

    # use it to make a face
    f2 = f.trim(wire(e2))

    assert f2.isValid()


def test_faceOn():

    # make a base face
    f = sphere(4).faces()

    # single face
    f1 = faceOn(f, text("d", 1))

    assert f1.isValid()
    assert isinstance(f1, Face)
    assert all(w.IsClosed() for w in f1)

    # multiple faces
    f2 = faceOn(f, text("CQ", 1))

    assert f2.isValid()
    assert len(f2.Faces()) == 2


# %% primitives


def test_vertex():

    v = vertex((1, 2,))

    assert v.isValid()
    assert v.Center().toTuple() == approx((1, 2, 0))

    v = vertex(1, 2, 3)

    assert v.isValid()
    assert v.Center().toTuple() == approx((1, 2, 3))


def test_segment():

    s = segment((0, 0, 0), (0, 0, 1))

    assert s.isValid()
    assert s.Length() == approx(1)


def test_polyline():

    s = polyline((0, 0), (0, 1), (1, 1))

    assert s.isValid()
    assert s.Length() == approx(2)


def test_polygon():

    s = polygon((0, 0), (0, 1), (1, 1), (1, 0))

    assert s.isValid()
    assert s.IsClosed()
    assert s.Length() == approx(4)


def test_rect():

    s = rect(2, 1)

    assert s.isValid()
    assert s.IsClosed()
    assert s.Length() == approx(6)


def test_circle():

    s = circle(1)

    assert s.isValid()
    assert s.IsClosed()
    assert s.Length() == approx(2 * pi)


def test_ellipse():

    s = ellipse(3, 2)

    assert s.isValid()
    assert s.IsClosed()
    assert face(s).Area() == approx(6 * pi)


def test_arc():

    # three points
    s1 = arc((1, 0), (0, 1), (-1, 0))

    assert s1.isValid()
    assert s1.radius() == approx(1)
    assert s1.Length() == approx(pi)
    assert s1.positionAt(0.5).toTuple() == approx((0, 1, 0))

    # start, end and start tangent
    s2 = arc((1, 0), (-1, 0), tangent=(0, 1))

    assert s2.isValid()
    assert s2.radius() == approx(1)
    assert s2.Length() == approx(pi)
    assert s2.tangentAt(0).toTuple() == approx((0, 1, 0))

    # keywords work
    s3 = arc(p1=(1, 0), p2=(0, 1), p3=(-1, 0))

    assert s3.Length() == approx(pi)

    # combine with other free functions
    f = face(wire(arc((1, 0), (0, 1), (-1, 0)), segment((-1, 0), (1, 0))))

    assert f.isValid()
    assert f.Area() == approx(pi / 2)


@pytest.mark.parametrize(
    "args, kwargs, err, msg",
    [
        (((0, 0), (1, 0)), {}, TypeError, "either a third point"),
        (((0, 0), (1, 0), (1, 1)), {"tangent": (0, 1)}, TypeError, "not both"),
        (((0, 0), (0, 0), (1, 1)), {}, ValueError, "distinct"),
        (((0, 0), (1, 1), (0, 0)), {}, ValueError, "distinct"),
        (((0, 0), (1, 0), (2, 0)), {}, ValueError, "collinear"),
        (((0, 0), (1, 0)), {"tangent": (0, 0)}, ValueError, "non-zero"),
        (((0, 0), (1, 0)), {"tangent": (1, 0)}, ValueError, "parallel"),
        (((0, 0), (1, 0)), {"tangent": (-1, 0)}, ValueError, "parallel"),
    ],
)
def test_arc_invalid(args, kwargs, err, msg):

    with raises(err, match=msg):
        arc(*args, **kwargs)


def test_circle_arc():

    s1 = circle(2, 90, 180)

    assert s1.isValid()
    assert not s1.IsClosed()
    assert s1.radius() == approx(2)
    assert s1.arcCenter().toTuple() == approx((0, 0, 0))
    assert s1.Length() == approx(pi)
    assert s1.startPoint().toTuple() == approx((0, 2, 0))
    assert s1.endPoint().toTuple() == approx((-2, 0, 0))

    # crossing the X axis
    s2 = circle(1, start=-90, end=90)

    assert s2.startPoint().toTuple() == approx((0, -1, 0))
    assert s2.endPoint().toTuple() == approx((0, 1, 0))
    assert s2.positionAt(0.5).toTuple() == approx((1, 0, 0))

    # a full turn starting at an arbitrary angle is closed
    s3 = circle(1, 45, 405)

    assert s3.IsClosed()
    assert s3.Length() == approx(2 * pi)


@pytest.mark.parametrize(
    "args, msg",
    [
        ((0,), "radius"),
        ((-1,), "radius"),
        ((1, 90, 90), "angles"),
        ((1, 90, 0), "angles"),
        ((1, 0, 450), "angles"),
    ],
)
def test_circle_invalid(args, msg):

    with raises(ValueError, match=msg):
        circle(*args)


def test_bezier():

    s = bezier((0, 0), (1, 1), (2, 0))

    assert s.isValid()
    assert s.geomType() == "BEZIER"
    assert s.startPoint().toTuple() == approx((0, 0, 0))
    assert s.endPoint().toTuple() == approx((2, 0, 0))
    assert s.positionAt(0.5, mode="parameter").toTuple() == approx((1, 0.5, 0))
    assert s.tangentAt(0).toTuple() == approx(Vector(1, 1, 0).normalized().toTuple())

    with raises(ValueError, match="at least 2 points"):
        bezier((0, 0))


def test_helix():

    s = helix(1, 3, 2)

    assert s.isValid()
    assert s.startPoint().toTuple() == approx((2, 0, 0))
    assert s.endPoint().toTuple() == approx((2, 0, 3), abs=1e-6)
    assert s.Length() == approx(3 * sqrt((4 * pi) ** 2 + 1), rel=1e-4)

    bb = s.BoundingBox()

    assert bb.zmin == approx(0, abs=1e-6)
    assert bb.zmax == approx(3, abs=1e-6)
    assert bb.xlen == approx(4, rel=1e-3)

    # handedness
    s_right = helix(1, 0.25, 1)
    s_left = helix(1, 0.25, 1, lefthand=True)

    assert s_right.endPoint().y > 0
    assert s_left.endPoint().y < 0

    # keywords
    s_kw = helix(pitch=1, height=3, radius=2)

    assert s_kw.Length() == approx(s.Length())


@pytest.mark.parametrize(
    "args, msg",
    [
        ((0, 1, 1), "pitch"),
        ((-1, 1, 1), "pitch"),
        ((1, 0, 1), "height"),
        ((1, -1, 1), "height"),
        ((1, 1, 0), "radius"),
    ],
)
def test_helix_invalid(args, msg):

    with raises(ValueError, match=msg):
        helix(*args)


def test_plane():

    s = plane(1, 2)

    assert s.isValid()
    assert s.Area() == approx(2)


def test_box():

    s = box(1, 1, 1)

    assert s.isValid()
    assert s.Volume() == approx(1)


def test_cylinder():

    s = cylinder(2, 1)

    assert s.isValid()
    assert s.Volume() == approx(pi)


def test_sphere():

    s = sphere(2)

    assert s.isValid()
    assert s.Volume() == approx(4 / 3 * pi)


def test_torus():

    s = torus(10, 2)

    assert s.isValid()
    assert s.Volume() == approx(2 * pi ** 2 * 5)


def test_cone():

    s = cone(2, 1)

    assert s.isValid()
    assert s.Volume() == approx(1 / 3 * pi)

    s = cone(2, 1, 1)

    assert s.isValid()
    assert s.Volume() == approx(1 / 3 * pi * (1 + 0.25 + 0.5))


def test_spline():

    s1 = spline((0, 0), (0, 1))
    s2 = spline([(0, 0), (0, 1)])
    s3 = spline([(0, 0), (0, 1)], [(1, 0), (-1, 0)])

    assert s1.Length() == approx(1)
    assert s2.Length() == approx(1)
    assert s3.Length() > 0
    assert s3.tangentAt(0).toTuple() == approx((1, 0, 0))
    assert s3.tangentAt(1).toTuple() == approx((-1, 0, 0))


def test_spline_params():

    s1 = spline([(0, 0), (0, 1), (1, 1)], params=[0, 1, 2])
    p1 = s1.positionAt(1, mode="parameter")

    assert p1.toTuple() == approx((0, 1, 0))


def test_text_missing_font():

    # a font that cannot be resolved should raise instead of silently
    # falling back to a default font
    with raises(ValueError):
        text("CQ", 10, font="NonexistentFontXYZ123")


def test_text():

    r1 = text("CQ", 10)

    assert len(r1.Faces()) == 2
    assert len(r1.Wires()) == 3
    assert r1.Area() > 0.0

    # test alignment
    r2 = text("CQ", 10, halign="left")
    r3 = text("CQ", 10, halign="right")
    r4 = text("CQ", 10, valign="bottom")
    r5 = text("CQ", 10, valign="top")

    assert r2.faces("<X").Center().x > r1.faces("<X").Center().x
    assert r1.faces("<X").Center().x > r3.faces("<X").Center().x
    assert r4.faces("<X").Center().y > r1.faces("<X").Center().y
    assert r1.faces("<X").Center().y > r5.faces("<X").Center().x

    # test single letter
    r6 = text("C", 1)

    assert isinstance(r6, Face)
    assert len(r6.Faces()) == 1
    assert len(r6.Wires()) == 1

    # test text on path
    c = cylinder(10, 10).moved(rz=180)
    cf = c.faces("%CYLINDER")
    spine = c.edges("<Z")

    r7 = text("CQ", 1, spine)  # normal
    r8 = text("CQ", 1, spine, planar=True)  # planar
    r9 = text("CQ", 1, spine, cf)  # projected
    r10 = text("C", 1, spine, planar=True)  # single letter, planar
    r11 = text("C", 1, spine, cf)  # single letter, projected

    assert r7.faces(">>Z").Center().z > 0
    assert r7.faces("<<X").normalAt().dot(Vector(0, 0, 1)) == approx(0)
    assert r7.faces("<<X").geomType() == "PLANE"

    assert r8.faces(">>Z").Center().z == approx(0)
    assert (r8.faces("<<X").normalAt() - Vector(0, 0, 1)).Length == approx(0)
    assert r8.faces("<<X").geomType() == "PLANE"

    assert r9.faces(">>Z").Center().z > 0
    assert r9.faces("<<X").normalAt().dot(Vector(0, 0, 1)) == approx(0)
    assert r9.faces("<<X").geomType() == "CYLINDER"

    assert isinstance(r10, Face)
    assert len(r10.Faces()) == 1
    assert len(r10.Wires()) == 1

    assert isinstance(r11, Face)
    assert len(r11.Faces()) == 1
    assert len(r11.Wires()) == 1


# %% bool ops
def test_operators():

    b1 = box(1, 1, 1).moved(Location(-0.5, -0.5, -0.5))  # small box
    b2 = box(2, 2, 2).moved(Location(-1, -1, -1))  # large box
    b3 = b1.moved(Location(0, 0, 1e-4))  # almost b1
    f = plane(3, 3)  # face
    e = segment((-2, 0), (2, 0))  # edge

    assert (b2 - b1).Volume() == approx(8 - 1)

    assert (b2 * b1).Volume() == approx(1)
    assert (b1 * f).Area() == approx(1)
    assert (b1 * e).Length() == approx(1)
    assert (f * e).Length() == approx(3)

    assert (b2 + b1).Volume() == approx(8)

    assert len((b1 / f).Solids()) == 2

    # test fuzzy ops
    assert len((b1 + b3).Faces()) == 14
    assert (b1 - b3).Volume() > 0
    assert (b1 * b3).Volume() < 1

    assert len(fuse(b1, b3, tol=1e-3).Faces()) == 6
    assert len(cut(b1, b3, tol=1e-3).Faces()) == 0
    assert len(intersect(b1, b3, tol=1e-3).Faces()) == 6


def test_split():

    c = cylinder(2, 10)
    p = plane(2, 2).moved(z=1)

    res = split(c, p)

    assert res.isValid()
    assert res.solids().size() == 2


def test_enclose():

    c = cylinder(2, 10).face("%CYLINDER")
    p1 = plane(3, 3)
    p2 = plane(2, 2).moved(z=1)
    p3 = plane(0.1, 0.1).moved(z=1.5)  # internal face to be ignored

    res = enclose(c, p1, p2, p3)

    assert res.isValid()
    assert res.ShapeType() == "Solid"
    assert res.Volume() == approx(pi)

    res = enclose(c, p1)

    assert isinstance(res, Compound)
    assert res.size() == 0


def test_imprint():

    b1 = box(1, 1, 1)
    b2 = b1.moved(x=1)
    b3 = box(0.5, 0.5, 0.5).moved(x=0.75)

    res = imprint(b1, b2)

    assert len(res.Faces()) == len(compound(b1, b2).Faces()) - 1

    res_glue_full = imprint(b1, b2, glue="full")

    assert len(res_glue_full.Faces()) == len(compound(b1, b2).Faces()) - 1

    # imprint with history
    history = History()
    res_glue_partial = imprint(b1, b3, glue="partial", history=history)

    b1_imp = history[0].images(b1.faces())
    b3_imp = history[0].images(b3.faces())

    assert len(b1_imp.Faces()) == len(b1.Faces()) + 1
    assert len(res_glue_partial.Faces()) == len(b1_imp.Faces() + b3_imp.Faces()) - 1

    # imprint of one shape raises
    with raises(ValueError):
        imprint(b1)


@fixture
def patch_find(monkeypatch):
    """
    Fixture for throwing exception during imprinting.
    """

    from OCP.collections import (
        DataMap_TopoDS_Shape_List_TopoDS_Shape_TopTools_ShapeMapHasher as TopTools_DataMapOfShapeListOfShape,
    )
    from OCP.Standard import Standard_NoSuchObject
    from OCP.BOPAlgo import BOPAlgo_Builder

    def dummy(x):

        raise ValueError("A")
        raise Standard_NoSuchObject

    class DummyMap(TopTools_DataMapOfShapeListOfShape):
        def Find(self, x):
            raise Standard_NoSuchObject

    monkeypatch.setattr(BOPAlgo_Builder, "Images", lambda x: DummyMap())


def test_imprint_error(patch_find):

    b1 = box(1, 1, 1)
    b2 = b1.moved(x=1)

    history = History()

    _ = imprint(b1, b2, history=history)


def test_setThreads():

    # smoke test for now
    setThreads(5)


def test_fuse_multi():

    b = box(1, 1, 1)
    res = fuse(b, b.moved(x=0.1), b.moved(x=0.2))

    assert len(res.Solids()) == 1


# %% moved
def test_moved():

    b = box(1, 1, 1)
    s = sphere(0.1)
    l1 = Location((-1, 0, 0))
    l2 = Location((1, 0, 0))
    l3 = Location((0, 1, 0), (45, 0, 0))
    l4 = Location((0, -1, 0), (-45, 0, 0))

    bs1 = b.moved(l1, l2)
    bs2 = b.moved((l1, l2))

    assert bs1.Volume() == approx(2)
    assert len(bs1.Solids()) == 2

    assert bs2.Volume() == approx(2)
    assert len(bs2.Solids()) == 2

    # nested move
    bs3 = bs1.moved(l3, l4)

    assert bs3.Volume() == approx(4)
    assert len(bs3.Solids()) == 4

    # move with VectorLike
    bs4 = b.moved((0, 0, 1), (0, 0, -1))
    bs5 = bs4.moved((1, 0, 0)).move((-1, 0, 0))

    assert bs4.Volume() == approx(2)
    assert vector_equal(bs5.Center(), bs4.Center())

    # move with direct params
    bs6 = b.moved((0, 0, 1)).moved(0, 0, -1)
    bs7 = b.moved((0, 0, 1)).moved(z=-1)
    bs8 = b.moved(Location((0, 0, 0), (-45, 0, 0))).moved(rx=45)
    bs9 = b.moved().move(Location((0, 0, 0), (-45, 0, 0))).move(rx=45)

    assert vector_equal(bs6.Center(), b.Center())
    assert vector_equal(bs7.Center(), b.Center())
    assert vector_equal(bs8.edges(">Z").Center(), b.edges(">Z").Center())
    assert vector_equal(bs9.edges(">Z").Center(), b.edges(">Z").Center())

    # moved to shape
    s1 = s.moved(b.faces())
    s2 = s.moved(b.edges("|Z"))
    s3 = s.moved(b.vertices())
    s4 = s.moved(b)

    assert len(s1.Solids()) == 6  # 6 faces

    assert len(s2.Solids()) == 4
    assert s2.Center().z == approx(
        0.5
    )  # spheres should be placed in the middle of the edges

    assert len(s3.Solids()) == 8  # 8 vertices

    assert len(s4.Solids()) == 1
    assert s4.Center().z == approx(
        0.5
    )  # spheres should be placed in the middle of the edges

    # move to shape, i.e. update location in place
    assert s.Center().z == approx(0)
    s.move(b.faces(">Z"))
    assert s.Center().z == approx(1)


# %% ops


def test_hollow(box_shape):

    res1 = hollow(box_shape, -0.1)
    res2 = hollow(box_shape, 0.1)

    assert res1.isValid()
    assert res1.faces().size() == 2 * box_shape.faces().size()

    assert res2.isValid()
    assert res2.faces().size() == 2 * box_shape.faces().size()


def test_hollow_open(box_shape):

    # offset inwards
    res1 = hollow(box_shape, box_shape.faces(">Z"), -0.1)

    # offset outwards
    res2 = hollow(box_shape, box_shape.faces(">Z"), 0.1)

    assert res1.isValid()
    assert res1.faces().size() == 6 + 5

    assert res2.isValid()
    assert res2.faces().size() == 6 + 5


def test_prism(box_shape):

    ftop = box_shape.faces(">Z")
    c = circle(0.2).moved(ftop)

    # additive prism
    res1 = prism(box_shape, ftop, c, 0.1, (0, 0, 1))

    assert res1.isValid()
    assert res1.Volume() > box_shape.Volume()
    assert res1.faces().size() == 6 + 2

    # subtractive prism
    res2 = prism(box_shape, ftop, c, -0.1, (0, 0, 1), False)

    assert res2.isValid()
    assert res2.Volume() < box_shape.Volume()
    assert res2.faces().size() == 6 + 2

    # subtractive prism with tilt
    res3 = prism(box_shape, None, c, box_shape.face("<Z"), (0, 0.1, 1), False)

    assert res3.isValid()
    assert res3.Volume() < box_shape.Volume()
    assert res3.faces().size() == 6 + 1

    # subtractive prism without base through all
    res4 = prism(box_shape, None, c, None, (0, 0, 1), False)

    assert res4.isValid()
    assert res4.Volume() < box_shape.Volume()
    assert res4.faces().size() == 6 + 1
    assert len(res4.face(">Z").innerWires()) == 1
    assert len(res4.face("<Z").innerWires()) == 1

    # additive prism from/to face
    tri = face(
        polygon(
            ftop.edge("<<X").Center(),
            ftop.edge(">>X").Center(),
            ftop.Center() + Vector(0, 0, 1),
        )
    )

    res5 = prism(
        box_shape,
        None,
        tri,
        (box_shape.face("<Y").extend(10), box_shape.face(">Y").extend(10)),
    )

    assert res5.isValid()
    assert res5.faces("|Z").size() == 1

    # additive prism from/to face using different overload
    res6 = prism(
        box_shape,
        None,
        tri,
        (box_shape.face("<Y").extend(10), box_shape.face(">Y").extend(10)),
        (0, 1, 0),
    )

    assert res6.isValid()
    assert res6.faces("|Z").size() == 1


def test_prism_taper(box_shape):

    ftop = box_shape.faces(">Z")
    c = circle(0.2).moved(ftop)

    # additive prism
    res1 = prism(box_shape, ftop, c, 0.1)

    assert res1.isValid()
    assert res1.Volume() > box_shape.Volume()
    assert res1.faces().size() == 6 + 2

    # additive prism with a taper
    res2 = prism(box_shape, ftop, c, 0.1, 15)

    assert res2.isValid()
    assert res2.faces().size() == 6 + 4  # NB: side face is split into 3
    assert res2.wire(">Z").Length() < c.Length()

    # subtractive prism
    res3 = prism(box_shape / c, ftop, c, box_shape.face("<Z"), additive=False)

    assert res3.isValid()
    assert res3.Volume() < box_shape.Volume()
    assert res3.faces().size() == 6 + 1

    # subtractive prism
    res4 = prism(box_shape, ftop, c, None, additive=False)

    assert res4.isValid()
    assert res4.faces().size() == 6 + 1
    assert res4.wires("<Z").edge("%CIRCLE").Length() == approx(c.Length())

    # subtractive prism from to
    res5 = prism(
        box_shape,
        None,
        circle(0.2).moved(z=0.5),
        (box_shape.face("<Z"), box_shape.face(">Z")),
        5,
        False,
    )

    assert res5.isValid()
    assert res5.faces().size() == 6 + 2 * 3


def test_draft(box_shape):

    fbot = box_shape.face("<Z")
    fside = box_shape.face("|X or |Y")

    # direction inferred from the normal of the base face
    res1 = draft(box_shape, fbot, fside, 5)
    assert res1.face(">Z").Area() > fbot.Area()

    # direction specified explicitly
    res2 = draft(box_shape, fbot, fside, (0, 0, 1), 5)
    assert res2.face(">Z").Area() < fbot.Area()

    # raise on unsupported face type
    s = extrude(face(ellipse(2, 1)), (0, 0, 1))

    with raises(ValueError):
        draft(s, s.face("<Z"), s.face(">>Z[-2]"), 5)

    with raises(ValueError):
        draft(s, s.face("<Z"), s.face(">>Z[-2]"), (0, 0, 1), 5)


def test_clean():

    b1 = box(1, 1, 1)
    b2 = b1.moved(Location(1, 0, 0))

    fused = b1 + b2
    assert len(fused.Faces()) == 10
    result = clean(fused)
    assert result.isValid()
    assert len(result.Faces()) == 6


def test_fill():

    w1 = rect(1, 1)
    w2 = rect(0.5, 0.5).moved(Location(0, 0, 1))

    f1 = fill(w1)
    f2 = fill(w1, [(0, 0, 1)])
    f3 = fill(w1, [w2])

    assert f1.isValid()
    assert f1.Area() == approx(1)

    assert f2.isValid()
    assert f2.Area() > 1

    assert f3.isValid()
    assert f3.Area() > 1
    assert len(f3.Edges()) == 4
    assert len(f3.Wires()) == 1


def test_cap():

    s = extrude(circle(1), (0, 0, 1))

    f1 = cap(s.edges(">Z"), s, [(0, 0, 1.5)])
    f2 = cap(s.edges(">Z"), s, [circle(0.5).moved(Location(0, 0, 2))])

    assert_all_valid(f1, f2)
    assert f1.Area() > pi
    assert f2.Area() > pi


def test_fillet():

    b = box(1, 1, 1)

    r = fillet(b, b.edges(">Z"), 0.1)

    assert r.isValid()
    assert len(r.Edges()) == 20
    assert r.faces(">Z").Area() < 1


def test_chamfer():

    b = box(1, 1, 1)

    r = chamfer(b, b.edges(">Z"), 0.1)

    assert r.isValid()
    assert len(r.Edges()) == 20
    assert r.faces(">Z").Area() < 1


@pytest.mark.parametrize("op", [fillet, chamfer])
def test_fillet_chamfer_raises(box_shape, op):

    # too large to fit, the op must raise instead of crashing
    with raises(ValueError):
        op(box_shape, box_shape.edges(), 0.5)


@pytest.mark.parametrize("sel, n", [("|Z", 4), (">X and >Y", 1)])
def test_fillet_chamfer_methods_shape_arg(sel, n):

    b = box(1, 1, 1)
    edges = b.edges(sel)

    r1 = b.fillet(0.1, edges)
    r2 = b.chamfer(0.1, None, edges)

    assert r1.isValid()
    assert r2.isValid()
    assert len(r1.Edges()) == len(r2.Edges()) == 12 + 3 * n


def test_extrude():

    v = vertex(0, 0, 0)
    e = segment((0, 0), (0, 1))
    w = rect(1, 1)
    f = fill(w)

    d = (0, 0, 1)

    r1 = extrude(v, d)
    r2 = extrude(e, d)
    r3 = extrude(w, d)
    r4 = extrude(f, d)
    r5 = extrude(f, d, both=True)

    assert r1.Length() == approx(1)
    assert r2.Area() == approx(1)
    assert r3.Area() == approx(4)
    assert r4.Volume() == approx(1)
    assert r5.Volume() == approx(2)


def test_revolve():

    w = rect(1, 1)

    r = revolve(w, (0.5, 0, 0), (0, 1, 0))

    assert r.Volume() == approx(4 * pi)


def test_offset():

    f = plane(1, 1)
    s = box(1, 1, 1).shells()

    r1 = offset(f, 1)
    r2 = offset(s, -0.25)
    r3 = offset(f, 1, both=True)
    r4 = offset(f.moved((0, 0), (5, 5)), 1, both=True)

    assert r1.Volume() == approx(1)
    assert r2.Volume() == approx(1 - 0.5 ** 3)
    assert r3.Volume() == approx(2)
    assert r4.Volume() == approx(4)


def test_offset2D():

    c = circle(1)
    seg = segment((0, 0), (1, 1))
    ctx = plane()

    # simple offset
    r1 = offset2D(c, 0.1)

    # offset with a context
    r2 = offset2D(seg, 0.2, ctx)

    # offset that is not closed
    r3 = offset2D(seg, -0.3, ctx, closed=False)

    assert r1.isValid()
    assert len(clean(r1).Edges()) == 1
    assert face(r1).isValid()

    assert r2.isValid()
    assert len(clean(r2).Edges()) == 4
    assert face(r2).isValid()

    assert r3.isValid()
    assert len(clean(r3).Edges()) == 1
    assert r3.edge().Length() == approx(seg.Length())


def test_fillet2D():

    f = plane(1, 1)

    res = fillet2D(f, f.vertices(), 0.1)

    assert res.isValid()
    assert res.edges().size() == 8
    assert res.edges("%CIRCLE").size() == 4


def test_chamfer2D():

    f = plane(1, 1)

    res = chamfer2D(f, f.vertices(), 0.1)

    assert res.isValid()
    assert res.edges().size() == 8


def test_sweep():

    w1 = rect(1, 1)
    w2 = w1.moved(Location(0, 0, 1))

    f1 = face(rect(1, 1), circle(0.25))
    f2 = face(rect(2, 1), ellipse(0.9, 0.45)).moved(x=2, z=2, ry=90)
    f3 = face(rect(1, 1))

    p1 = segment((0, 0, 0), (0, 0, 1))
    p2 = spline((w1.Center(), w2.Center()), ((-0.5, 0, 1), (0.5, 0, 1)))
    p3 = spline((f1.Center(), f2.Center()), ((0, 0, 1), (1, 0, 0)))

    r1 = sweep(w1, p1)  # simple sweep
    r2 = sweep((w1, w2), p1)  # multi-section sweep
    r3 = sweep(w1, p1, cap=True)  # simple with cap
    r4 = sweep((w1, w2), p1, cap=True)  # multi-section with cap
    r5 = sweep((w1, w2), p2, cap=True)  # see above
    r6 = sweep(f1, p3)  # simple face sweep
    r7 = sweep((f1, f2), p3)  # multi-section face sweep
    r8 = sweep(f3, p3)  # simplest face sweep (no inner wires)

    assert_all_valid(r1, r2, r3, r4, r5, r6, r7, r8)

    assert r1.Area() == approx(4)
    assert r2.Area() == approx(4)
    assert r3.Volume() == approx(1)
    assert r4.Volume() == approx(1)
    assert r5.Volume() > 0
    assert len(r5.Faces()) == 6
    assert len(r6.Faces()) == 7
    assert len(r7.Faces()) == 7
    assert len(r8.Faces()) == 6


def test_sweep_aux():

    p = plane(1, 1)
    spine = spline((0, 0, 0), (0, 0, 1))
    aux = spline([(1, 0, 0), (1, 0, 1)], tgts=((0, 1, 0), (0, -1, 0)))

    r1 = sweep(p, spine, aux)
    r2 = sweep([p], spine, aux)

    assert r1.isValid()
    assert len(r1.faces("%PLANE").Faces()) == 2  # only two planar faces are expected
    assert r2.isValid()
    assert len(r1.faces("%PLANE").Faces()) == 2  # only two planar faces are expected


def test_loft():

    w1 = circle(1)
    w2 = ellipse(1.5, 1).move(0, y=1)
    w3 = circle(1).moved(z=4, rx=15)

    w4 = segment((0, 0), (1, 0))
    w5 = w4.moved(0, 0, 1)

    f1 = face(rect(2, 1), rect(0.5, 0.2).moved(x=0.5), rect(0.5, 0.2).moved(x=-0.5))
    f2 = face(rect(3, 2), circle(0.5).moved(x=0.7), circle(0.5).moved(x=-0.7)).moved(
        z=1
    )

    r1 = loft(w1, w2, w3)  # loft
    r2 = loft(w1, w2, w3, ruled=True)  # ruled loft
    r3 = loft([w1, w2, w3])  # overload
    r4 = loft(w1, w2, w3, cap=True)  # capped loft
    r5 = loft(w4, w5)  # loft with open edges
    r6 = loft(f1, f2)  # loft with faces
    r7 = loft(compound(), compound())  # returns an empty compound

    assert_all_valid(r1, r2, r3, r4, r5, r6)

    assert len(r1.Faces()) == 1
    assert len(r2.Faces()) == 2
    assert len((r1 - r3).Faces()) == 0
    assert r4.Volume() > 0
    assert r5.Area() == approx(1)
    assert len(r6.Faces()) == 16
    assert len(r6.Faces()) == 16
    assert not bool(r7) and isinstance(r7, Compound)


def test_loft_vertex():

    r1 = loft(vertex(0, 0, 1), rect(1, 1))
    r2 = loft(plane(1, 1), vertex(0, 0, 1))
    r3 = loft(vertex(0, 0, -1), plane(1, 1), vertex(0, 0, 1))
    r4 = loft(vertex(0, 0, -1), plane(1, 1) - plane(0.5, 0.5), vertex(0, 0, 1))
    r5 = loft(vertex(0, 0, -1), rect(1, 1), vertex(0, 0, 1))

    assert len(r1.Faces()) == 4
    assert len(r2.Faces()) == 5
    assert len(r3.Faces()) == 4
    assert len(r3.Solids()) == 1
    assert len(r4.Faces()) == 4
    assert len(r4.Solids()) == 1
    assert r4.Volume() == approx(r3.Volume())  # inner features are ignored
    assert len(r5.Faces()) == 4


def test_loft_mixed_faces_wires():

    # mixing faces and wires must not silently degrade a section to a vertex
    with raises(ValueError):
        loft(wire(circle(1)), face(rect(2, 1)).moved(z=1))

    with raises(ValueError):
        loft(face(circle(1)), wire(rect(2, 1)).moved(z=1))

    with raises(ValueError):
        loft(face(rect(2, 1)).moved(z=-1), wire(circle(1)), face(rect(2, 1)).moved(z=1))

    # vertex ends do not hide the mixing
    with raises(ValueError):
        loft(vertex(0, 0, -1), face(circle(1)), wire(rect(2, 1)).moved(z=1))


def test_project():

    base = cylinder(1, 2).faces("%CYLINDER")
    e = circle(0.1).moved(rx=90).moved(y=0.5, z=1)

    # project single edge
    res = project(e, base)

    assert res.isValid()
    assert res.IsClosed()
    assert isinstance(res, Edge)

    # project multiple edges at once
    res = project(e.moved([(0, -0.1), (0, 0.1)]), base)
    assert isinstance(res, Compound)
    for el in res:
        assert el.isValid()
        assert el.IsClosed()

    # project using cylindrical projection
    res = project(e, base, (0, 1, 0))

    assert len(res.Edges()) == 2
    assert isinstance(res, Compound)
    for el in res:
        assert el.isValid()
        assert el.IsClosed()


# %% export
def test_export(tmpdir):

    with chdir(tmpdir):
        b1 = box(1, 1, 1)
        b1.export("box.brep")

        b2 = Shape.importBrep("box.brep")

    assert (b1 - b2).Volume() == approx(0)


# %% diagnostics
def test_check():

    # correct shape
    s1 = box(1, 1, 1)

    assert check(s1)

    s2 = sweep(rect(1, 1), segment((0, 0), (1, 1)))

    assert not check(s2, tol=1e-5)

    res = []

    assert not check(s2, res)
    assert res[0][1] == BOPAlgo_CheckStatus.BOPAlgo_SelfIntersect


# %% properties
def test_closest():

    s1 = plane(1, 1)
    s2 = plane(1, 1).moved(x=5, y=0.5)

    p1, p2 = closest(s1, s2)

    assert (p1 - p2).Length == approx(4)


# %% history
def test_history_bool():

    b1 = box(1, 1, 1)
    b2 = box(1, 0.5, 0.1)

    hist = History()
    res = cut(b1, b2, history=hist, name="cut")

    assert hist[0] == hist["cut"]
    assert b2.face("<Z") in hist["cut"].deleted()
    assert hist["cut"].modified(b1.face("<Z")).size() == 2
    assert hist["cut"].modified(b1.face("<Z").edge(">X")).size() == 2

    with pytest.raises(KeyError):
        hist["cut"].generated(b1.face(">Z"))

    res2 = imprint(res, b2, history=hist, name="imprint")

    op = hist["imprint"]

    assert isSubshape(op.images(b1.face(">Z")), res2.solid(">Z"))


def test_history_extrude():

    hist = History()
    f = plane(1, 1)
    res = extrude(f, (0, 0, 1), history=hist)

    op = hist[-1]

    sides = op.generated(f.edges())
    top = op.last()
    bot = op.first()

    assert isSubshape(top, res)
    assert isSubshape(bot, res)

    assert top == res.face(">Z")
    assert bot == res.face("<Z")

    for s in sides:
        assert isSubshape(s, res)

    assert top not in sides
    assert bot not in sides

    assert top == op.last(f)
    assert bot == op.first(f)


def test_history_sweep():

    hist = History()

    # sweep with inner shapes
    f1 = plane(1, 1) - face(circle(0.1))
    f2 = (plane(2, 2) - face(circle(0.1))).moved(z=1)
    p = segment((0, 0, 0), (0, 0, 1))

    res = sweep([f1, f2], p, history=hist)

    op = hist[-1]

    top = op.last()
    bot = op.first()
    side = op.generated(f1.outerWire().edges())
    inner = op.generated(f1.innerWires()[0].edges())

    assert isSubshape(top, res)
    assert isSubshape(bot, res)
    assert top == res.face(">Z")
    assert bot == res.face("<Z")
    assert side.faces().size() == 4
    assert inner.faces().size() == 1
    assert (top | bot | side | inner).size() == 7

    # simple sweep
    f = plane(1, 1)
    p = segment((0, 0, 0), (0, 0, 1))

    res = sweep(f, p, history=hist)

    op = hist[-1]

    top = op.last()
    bot = op.first()
    side = op.generated(f.outerWire().edges())

    assert isSubshape(top, res)
    assert isSubshape(bot, res)
    assert top == res.face(">Z")
    assert bot == res.face("<Z")
    assert side.faces().size() == 4


def test_history_loft():

    h = History()

    # loft to a vertex
    f = plane(1, 1)
    v = vertex(0, 0, 1)

    res = loft(f, v, history=h)

    op = h[-1]

    bot = op.first()
    side = op.generated(f.edges())

    assert isSubshape(bot, res)
    assert bot == res.face("<Z")

    for el in side:
        assert isSubshape(el, res)

    # loft with a hole
    f1 = plane(1, 1) - face(circle(0.1))
    f2 = (plane(2, 2) - face(circle(0.1))).moved(z=1)

    res = loft(f1, f2, history=h)

    op = h[-1]

    top = op.last()
    bot = op.first()
    side = op.generated(f1.edges())

    assert isSubshape(bot, res)
    assert bot == res.face("<Z")

    assert isSubshape(top, res)
    assert top == res.face(">Z")

    for el in side:
        assert isSubshape(el, res)


def test_history_offset():

    h = History()
    f = plane(1, 1)

    offset(f, 0.1, both=True, history=h)

    op = h[-1]

    fs_offset = op.generated(f)
    sides = op.generated(f.edges())

    assert fs_offset.faces().size() == 2
    assert sides.edges().size() == 2 * 4

    offset(f, 0.1, both=False, history=h)

    op = h[-1]

    fs_offset = op.generated(f)
    sides = op.generated(f.edges())

    assert fs_offset.faces().size() == 1
    assert sides.edges().size() == 4


def test_combine_hist_dict():

    f = plane(1, 1)
    v = vertex(0, 0, 0)
    e = segment((0, 0), (0, 1))

    d1 = {f: v}
    d2 = {f: e}

    _combine_hist_dict(d1, d2)

    assert f in d1
    assert isinstance(d1[f], Compound)
    assert v in d1[f]
    assert e in d1[f]


def test_offset2D_history():

    h = History()
    r = rect(1, 1)

    offset2D(r, 0.1, history=h)

    op = h[-1]

    new_edges = op.generated(r.vertices())
    mod_edges = op.generated(r.edges())

    assert new_edges.edges().size() == 4
    assert mod_edges.edges().size() == 4


def test_fillet2D_history():

    h = History()
    r = plane(1, 1)

    fillet2D(r, r, 0.1, history=h)

    op = h[-1]

    new_edges = op.generated(r.vertices())
    mod_edges = op.modified(r.edges())

    assert new_edges.edges().size() == 4
    assert mod_edges.edges().size() == 4


def test_chamfer2D_history():

    h = History()
    r = plane(1, 1)

    chamfer2D(r, r, 0.1, history=h)

    op = h[-1]

    new_edges = op.generated(r.vertices())
    mod_edges = op.modified(r.edges())

    assert new_edges.edges().size() == 4
    assert mod_edges.edges().size() == 4


def test_wire_history():

    # private helper
    def _check(op, edges):
        for e in edges:
            assert (e.Center() - op.modified(e).Center()).Length == approx(0)
            assert (e.Center() - op.images(e).Center()).Length == approx(0)

            for v in e:
                assert (v.Center() - op.modified(v).Center()).Length == approx(0)
                assert (v.Center() - op.images(v).Center()).Length == approx(0)

    h = History()
    pts = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]

    edges = [segment(p1, p2) for p1, p2 in zip(pts, pts[1:] + pts[:1])]

    # regular case
    _ = wire(edges, history=h)

    op = h[-1]

    assert op.modified().edges().size() == 4
    assert op.modified().vertices().size() == 4

    _check(op, edges)

    # test with wrong edge order
    edges = [edges[0], edges[2].reverse(), edges[1], edges[3]]
    _ = wire(edges, history=h)

    op = h[-1]

    assert op.modified().edges().size() == 4
    assert op.modified().vertices().size() == 4

    _check(op, edges)

    # same but open wire
    edges = edges[:-1]
    _ = wire(edges, history=h)

    op = h[-1]

    assert op.modified().edges().size() == 3
    assert op.modified().vertices().size() == 4

    _check(op, edges)


@fixture
def nested_spheres() -> tuple[Solid, Solid]:

    return sphere(0.5), sphere(0.25)


@fixture
def tiny_edge_box_faces() -> list[Face]:
    """
    Faces of a box with one face manipulated to contain a tiny edge.
    """

    faces = box(1, 1, 1).Faces()

    edges = faces[0].outerWire().Edges()
    edge = edges[0]

    start, end = edge.startPoint(), edge.endPoint()
    sliver_end = start + (end - start) * 1e-6

    faces[0] = face(
        wire(segment(start, sliver_end), segment(sliver_end, end), *edges[1:])
    )

    return faces


def test_solid_history(nested_spheres, tiny_edge_box_faces):

    # helper to check if images are subshapes and have correct orientation
    def check_faces_helper(faces, op, s):

        for f in faces:
            assert isSubshape(op.images(f), s)
            assert any(f_res.isEqual(op.images(f)) for f_res in s.Faces())

    h = History()

    sphere_outer, sphere_inner = nested_spheres

    # regular case
    face_outer = sphere_outer.face()
    face_inner = sphere_inner.face()

    s1 = solid([face_outer], inner=[face_inner], history=h)

    check_faces_helper((face_outer, face_inner), h[-1], s1)

    # manipulated orientation case
    face_outer = sphere_outer.face().reverse()
    face_inner = sphere_inner.face()

    s2 = solid([face_outer], inner=[face_inner], history=h)

    check_faces_helper((face_outer, face_inner), h[-1], s2)

    # another manipulated orientation case
    s3 = solid(face_outer, history=h)

    check_faces_helper((face_outer,), h[-1], s3)

    # manipulated edges case
    s4 = solid(*tiny_edge_box_faces, history=h)

    check_faces_helper(tiny_edge_box_faces, h[-1], s4)

    # manipulated edges case
    s5 = solid(tiny_edge_box_faces, history=h)

    check_faces_helper(tiny_edge_box_faces, h[-1], s5)

    # solid from shells
    s6 = solid(sphere_outer.shell(), history=h)
    check_faces_helper(sphere_outer.Faces(), h[-1], s6)


def test_hlr():

    s1 = box(1, 1, 1)
    res1 = hlr(s1, (1, 1, 1), up=(0, 0, 1))

    assert res1.visible.Edges()
    assert res1.hidden.Edges()

    normal = Vector(1, 1, 1).normalized()
    expected_up = (Vector(0, 0, 1) - normal * normal.dot(Vector(0, 0, 1))).normalized()

    assert (res1.plane.zDir - normal).Length == approx(0)
    assert (res1.plane.yDir - expected_up).Length == approx(0)

    with raises(ValueError):
        hlr(s1, (0, 0, 0))

    with raises(ValueError):
        hlr(s1, (0, 0, 1), up=(0, 0, 0))

    with raises(ValueError):
        hlr(s1, (0, 0, 1), up=(0, 0, 2))

    s2 = segment((0, 0, 0), (0, 0, 1))
    res2 = hlr(s2, (0, -1, 0), up=(-1, 0, 0))
    assert len(res2.visible.Edges()) == 1
    assert len(res2.hidden.Edges()) == 0

    bb = res2.visible.Edges()[0].BoundingBox()
    assert (bb.xmin, bb.ymin, bb.zmin) == approx((0, 0, 0))
    assert (bb.xmax, bb.ymax, bb.zmax) == approx((1, 0, 0))

    res3 = hlr(s2, (0, -1, 0), (0, 0, -3), up=(-1, 0, 0))
    bb = res3.visible.Edges()[0].BoundingBox()
    assert (bb.xmin, bb.ymin, bb.zmin) == approx((3, 0, 0))
    assert (bb.xmax, bb.ymax, bb.zmax) == approx((4, 0, 0))
