from io import BytesIO

from pytest import approx, raises

from cadquery import Assembly, Color, Location, Shape, Workplane
from cadquery.func import box, sphere

from OCP.TopoDS import TopoDS_Shape


def test_shape_default_format():

    b = box(1, 2, 3)
    rv = b.__cad_interface__()

    assert rv["version"] == 1
    assert rv["type"] == "shape"
    assert rv["format"] == "ocp"
    assert isinstance(rv["data"], TopoDS_Shape)
    assert rv["data"].IsEqual(b.wrapped)
    assert "brep_version" not in rv


def test_shape_brep_binary():

    rv = box(1, 2, 3).__cad_interface__(accept=["brep_binary"])

    assert rv["format"] == "brep_binary"
    assert rv["brep_version"] == 1
    assert Shape.importBin(BytesIO(rv["data"])).Volume() == approx(6)


def test_shape_brep_text_no_triangulation():

    s = sphere(2)
    s.mesh(0.1)  # a shape that has been displayed carries a mesh

    rv = s.__cad_interface__(accept=["brep_text"])

    assert rv["format"] == "brep_text"
    assert rv["brep_version"] == 1
    assert b"Triangulations 0" in rv["data"]
    assert Shape.importBrep(BytesIO(rv["data"])).Volume() == approx(s.Volume())


def test_shape_step():

    rv = box(1, 1, 1).__cad_interface__(accept=["unknown", "step", "brep_text"])

    assert rv["format"] == "step"
    assert rv["data"].startswith(b"ISO-10303-21")
    assert "brep_version" not in rv


def test_accept_errors():

    b = box(1, 1, 1)

    with raises(TypeError):
        b.__cad_interface__(accept="step")

    with raises(ValueError):
        b.__cad_interface__(accept=["unknown"])

    with raises(ValueError):
        b.__cad_interface__(accept=[])

    with raises(ValueError):
        Assembly(b).__cad_interface__(accept=["unknown"])


def test_assembly():

    knob = box(1, 1, 2)
    plate = box(10, 10, 1)

    knobs = (
        Assembly(name="knobs", loc=Location(0, 0, 5))
        .add(knob, name="left", loc=Location(-3, 0, 1), color=Color("red"))
        .add(knob, name="right", loc=Location(3, 0, 1))
    )
    assy = Assembly(name="panel").add(plate, name="plate").add(knobs)

    rv = assy.__cad_interface__(accept=["brep_text"])

    assert rv["version"] == 1
    assert rv["type"] == "assembly"
    # the two knobs share their geometry, which is sent once
    assert len(rv["shapes"]) == 2
    assert all(s["format"] == "brep_text" for s in rv["shapes"])

    root = rv["root"]
    assert root["name"] == "panel"
    assert root["shape"] is None
    assert root["color"] is None
    assert root["location"] == [
        [1, 0, 0, 0],
        [0, 1, 0, 0],
        [0, 0, 1, 0],
        [0, 0, 0, 1],
    ]

    plate_node, knobs_node = root["children"]
    assert plate_node["name"] == "plate"
    assert plate_node["children"] == []
    assert knobs_node["name"] == "knobs"
    assert knobs_node["shape"] is None
    assert knobs_node["location"][2][3] == approx(5)

    left, right = knobs_node["children"]
    assert left["shape"] == right["shape"] != plate_node["shape"]
    assert left["color"] == approx(Color("red").toTuple())
    assert right["color"] is None
    # locations are relative to the parent
    assert left["location"][0][3] == approx(-3)
    assert right["location"][0][3] == approx(3)

    k = Shape.importBrep(BytesIO(rv["shapes"][left["shape"]]["data"]))
    assert k.Volume() == approx(2)


def test_assembly_objects():

    wp = Workplane().box(1, 1, 1).faces(">Z").workplane().circle(0.2).extrude(1)
    multi = Workplane().pushPoints([(0, 0), (5, 0)]).box(1, 1, 1)

    assy = (
        Assembly()  # unnamed: generated names are not passed on
        .add(wp, loc=Location(1, 0, 0))
        .add(wp, loc=Location(2, 0, 0))
        .add(multi, name="multi")
        .add(Workplane(), name="empty")
    )

    rv = assy.__cad_interface__()
    root = rv["root"]
    a, b, m, e = root["children"]

    assert root["name"] is None
    assert a["name"] is None
    assert a["shape"] == b["shape"]
    assert m["name"] == "multi"
    assert e["shape"] is None
    assert len(rv["shapes"]) == 2
    assert all(s["format"] == "ocp" for s in rv["shapes"])

    shape_m = Shape.cast(rv["shapes"][m["shape"]]["data"])
    assert len(shape_m.Solids()) == 2


def test_export_step_stream():

    buffer = BytesIO()
    box(1, 1, 1).exportStep(buffer)

    assert buffer.getvalue().startswith(b"ISO-10303-21")
