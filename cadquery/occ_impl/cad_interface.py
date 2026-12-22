"""
Producer side of the ``__cad_interface__`` protocol, by which other Python CAD
tools (meshers, viewers, CAD libraries) read CadQuery shapes and assemblies
without depending on CadQuery.

Spec: https://github.com/DavidMStraub/cad-interface/blob/main/SPEC.md
"""

from __future__ import annotations

from collections.abc import Sequence
from io import BytesIO
from typing import TYPE_CHECKING, Any
from uuid import UUID

from OCP.BinTools import BinTools, BinTools_FormatVersion
from OCP.BRepTools import BRepTools
from OCP.Message import Message_ProgressRange
from OCP.TopTools import TopTools_FormatVersion

from .geom import Location
from .shapes import Shape, compound

if TYPE_CHECKING:
    from ..assembly import Assembly

VERSION = 1

# Supported formats, cheapest and least lossy first
FORMATS = ("ocp", "brep_binary", "brep_text", "step")


def _format(accept: Sequence[str] | None) -> str:

    if isinstance(accept, str):
        raise TypeError(
            f"accept must be a sequence of formats, not a str: [{accept!r}]"
        )

    candidates = FORMATS if accept is None else accept
    fmt = next((f for f in candidates if f in FORMATS), None)

    if fmt is None:
        raise ValueError(f"None of the formats {list(candidates)} is supported")

    return fmt


def _encode(shape: Shape, fmt: str) -> dict[str, Any]:

    rv: dict[str, Any] = {"version": VERSION, "type": "shape", "format": fmt}

    if fmt == "ocp":
        rv["data"] = shape.wrapped
    elif fmt == "step":
        buffer = BytesIO()
        shape.exportStep(buffer)
        rv["data"] = buffer.getvalue()
    else:
        # version 1 without triangulation is readable by every OCCT version
        buffer = BytesIO()
        if fmt == "brep_binary":
            BinTools.Write_s(
                shape.wrapped,
                buffer,
                False,
                False,
                BinTools_FormatVersion.BinTools_FormatVersion_VERSION_1,
                Message_ProgressRange(),
            )
        else:
            BRepTools.Write_s(
                shape.wrapped,
                buffer,
                False,
                False,
                TopTools_FormatVersion.TopTools_FormatVersion_VERSION_1,
                Message_ProgressRange(),
            )
        rv["data"] = buffer.getvalue()
        rv["brep_version"] = 1

    return rv


def shapeToDict(shape: Shape, accept: Sequence[str] | None = None) -> dict[str, Any]:
    """
    The body of ``Shape.__cad_interface__``.
    """

    return _encode(shape, _format(accept))


def _matrix(loc: Location) -> list[list[float]]:

    T = loc.wrapped.Transformation()

    return [[T.Value(i, j) for j in range(1, 5)] for i in range(1, 4)] + [
        [0.0, 0.0, 0.0, 1.0]
    ]


def _name(name: str) -> str | None:
    """
    None for the UUIDs generated for unnamed assembly nodes.
    """

    try:
        generated = str(UUID(name)) == name
    except ValueError:
        generated = False

    return None if generated else name


def assemblyToDict(
    assy: Assembly, accept: Sequence[str] | None = None
) -> dict[str, Any]:
    """
    The body of ``Assembly.__cad_interface__``.
    """

    fmt = _format(accept)

    shapes: list[dict[str, Any]] = []
    # each geometry once
    index: dict[tuple[Shape, Any], int] = {}
    workplanes: dict[int, int | None] = {}

    def add(obj: Any) -> int | None:

        if obj is None:
            return None

        if not isinstance(obj, Shape):  # a Workplane, possibly used by several nodes
            if id(obj) not in workplanes:
                vals = [v for v in obj.vals() if isinstance(v, Shape)]
                workplanes[id(obj)] = (
                    add(vals[0] if len(vals) == 1 else compound(vals)) if vals else None
                )
            return workplanes[id(obj)]

        # Shape equality ignores orientation
        key = (obj, obj.wrapped.Orientation())
        if key not in index:
            index[key] = len(shapes)
            shapes.append(_encode(obj, fmt))

        return index[key]

    def node(a: Assembly) -> dict[str, Any]:

        return {
            "name": _name(a.name),
            "location": _matrix(a.loc),
            "color": a.color.toTuple() if a.color else None,
            "shape": add(a.obj),
            "children": [node(ch) for ch in a.children],
        }

    root = node(assy)

    return {"version": VERSION, "type": "assembly", "shapes": shapes, "root": root}
