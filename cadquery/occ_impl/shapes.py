# from __future__ import annotations can be dropped once Python 3.14 is the
# minimum supported version (PEP 649 makes annotation evaluation lazy by default).
from __future__ import annotations

from collections.abc import Callable, Generator, Iterable, Iterator, Sequence
from dataclasses import dataclass
from typing import (
    Any,
    Literal,
    Protocol,
    Self,
    TypeAlias,
    TypeVar,
    TYPE_CHECKING,
    cast as tcast,
    overload,
    Type,
)

from io import BytesIO, RawIOBase
from os import PathLike, fspath

from warnings import warn

from OCP.ShapeBuild import ShapeBuild_ReShape

from .geom import Vector, VectorLike, BoundBox, Plane, Location, Matrix
from .shape_protocols import geom_LUT_FACE, geom_LUT_EDGE, Shapes, Geoms

from ..selectors import (
    Selector,
    StringSyntaxSelector,
)

from ..utils import multimethod, multidispatch, mypyclassmethod
from ..types import ExportTarget, UnitLiterals

if TYPE_CHECKING:
    from OCP.STEPCAFControl import STEPCAFControl_Writer
    from vtkmodules.vtkCommonDataModel import vtkPolyData

# change default OCCT logging level
from OCP.Message import Message, Message_Gravity

for printer in Message.DefaultMessenger_s().Printers():
    printer.SetTraceLevel(Message_Gravity.Message_Fail)

import OCP.TopAbs as ta  # Topology type enum
import OCP.GeomAbs as ga  # Geometry type enum

from OCP.Precision import Precision

from OCP.gp import (
    gp_Vec,
    gp_Pnt,
    gp_Ax1,
    gp_Ax2,
    gp_Ax3,
    gp_Dir,
    gp_Circ,
    gp_Trsf,
    gp_Pln,
    gp_Pnt2d,
    gp_Dir2d,
    gp_Elips,
)

# Array of points (used for B-spline construction):
from OCP.collections import (
    HArray1_gp_Pnt as TColgp_HArray1OfPnt,
    HArray2_gp_Pnt as TColgp_HArray2OfPnt,
    Array1_gp_Pnt as TColgp_Array1OfPnt,
    HArray1_gp_Pnt2d as TColgp_HArray1OfPnt2d,
)

# Array of vectors (used for B-spline interpolation):
from OCP.collections import Array1_gp_Vec as TColgp_Array1OfVec

# Array of booleans (used for B-spline interpolation):
from OCP.collections import HArray1_bool as TColStd_HArray1OfBoolean

# Array of floats (used for B-spline interpolation):
from OCP.collections import HArray1_double as TColStd_HArray1OfReal

from OCP.BRepAdaptor import (
    BRepAdaptor_Curve,
    BRepAdaptor_CompCurve,
    BRepAdaptor_Surface,
)

from OCP.BRepBuilderAPI import (
    BRepBuilderAPI_Command,
    BRepBuilderAPI_MakeShape,
    BRepBuilderAPI_MakeVertex,
    BRepBuilderAPI_MakeEdge,
    BRepBuilderAPI_MakeFace,
    BRepBuilderAPI_MakePolygon,
    BRepBuilderAPI_MakeWire,
    BRepBuilderAPI_WireError,
    BRepBuilderAPI_Sewing,
    BRepBuilderAPI_Copy,
    BRepBuilderAPI_GTransform,
    BRepBuilderAPI_Transform,
    BRepBuilderAPI_Transformed,
    BRepBuilderAPI_RightCorner,
    BRepBuilderAPI_RoundCorner,
    BRepBuilderAPI_MakeSolid,
    BRepBuilderAPI_NurbsConvert,
)

# properties used to store mass calculation result
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp_Face, BRepGProp  # used for mass calculation

from OCP.BRepPrimAPI import (
    BRepPrimAPI_MakeBox,
    BRepPrimAPI_MakeCone,
    BRepPrimAPI_MakeCylinder,
    BRepPrimAPI_MakeTorus,
    BRepPrimAPI_MakeWedge,
    BRepPrimAPI_MakePrism,
    BRepPrimAPI_MakeRevol,
    BRepPrimAPI_MakeSphere,
)
from OCP.BRepIntCurveSurface import BRepIntCurveSurface_Inter

from OCP.TopExp import TopExp  # Topology explorer

# used for getting underlying geometry -- is this equivalent to brep adaptor?
from OCP.BRep import BRep_Tool, BRep_Builder

from OCP.TopoDS import (
    TopoDS,
    TopoDS_Shape,
    TopoDS_Builder,
    TopoDS_Compound,
    TopoDS_Iterator,
    TopoDS_Wire,
    TopoDS_Face,
    TopoDS_Edge,
    TopoDS_Vertex,
    TopoDS_Solid,
    TopoDS_Shell,
    TopoDS_CompSolid,
)

from OCP.GC import GC_MakeArcOfCircle, GC_MakeArcOfEllipse, GC_MakeSegment2d
from OCP.gce import gce_MakeLin, gce_MakeDir
from OCP.GeomAPI import (
    GeomAPI_Interpolate,
    GeomAPI_ProjectPointOnSurf,
    GeomAPI_ProjectPointOnCurve,
    GeomAPI_PointsToBSpline,
    GeomAPI_PointsToBSplineSurface,
)

from OCP.BRepFill import BRepFill

from OCP.BRepAlgoAPI import (
    BRepAlgoAPI_Common,
    BRepAlgoAPI_Fuse,
    BRepAlgoAPI_Cut,
    BRepAlgoAPI_BooleanOperation,
    BRepAlgoAPI_Splitter,
    BRepAlgoAPI_Check,
)

from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape

from OCP.Geom import (
    Geom_BezierCurve,
    Geom_ConicalSurface,
    Geom_CylindricalSurface,
    Geom_Surface,
    Geom_Plane,
    Geom_BSplineCurve,
    Geom_Curve,
)
from OCP.Geom2d import Geom2d_Line

from OCP.Geom2dAPI import Geom2dAPI_Interpolate

from OCP.BRepLib import BRepLib, BRepLib_FindSurface

from OCP.BRepOffsetAPI import (
    BRepOffsetAPI_DraftAngle,
    BRepOffsetAPI_ThruSections,
    BRepOffsetAPI_MakePipeShell,
    BRepOffsetAPI_MakeThickSolid,
    BRepOffsetAPI_MakeOffset,
)

from OCP.BRepFilletAPI import (
    BRepFilletAPI_MakeChamfer,
    BRepFilletAPI_MakeFillet,
    BRepFilletAPI_MakeFillet2d,
)

from OCP.collections import (
    IndexedDataMap_TopoDS_Shape_List_TopoDS_Shape_TopTools_ShapeMapHasher as TopTools_IndexedDataMapOfShapeListOfShape,
    List_TopoDS_Shape as TopTools_ListOfShape,
    IndexedMap_TopoDS_Shape_TopTools_ShapeMapHasher as TopTools_IndexedMapOfShape,
)


from OCP.ShapeFix import ShapeFix_Shape, ShapeFix_Solid, ShapeFix_Face

from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs

from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.StlAPI import StlAPI_Writer

from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain

from OCP.BRepTools import (
    BRepTools,
    BRepTools_History,
    BRepTools_WireExplorer,
    BRepTools_ReShape,
)

from OCP.LocOpe import LocOpe_DPrism

from OCP.BRepCheck import BRepCheck_Analyzer

from OCP.Font import (
    Font_FontMgr,
    Font_FA_Regular,
    Font_FA_Italic,
    Font_FA_Bold,
    Font_SystemFont,
    Font_StrictLevel_Aliases,
)

from OCP.StdPrs import StdPrs_BRepFont, StdPrs_BRepTextBuilder as Font_BRepTextBuilder
from OCP.Graphic3d import (
    Graphic3d_HTA_LEFT,
    Graphic3d_HTA_CENTER,
    Graphic3d_HTA_RIGHT,
    Graphic3d_VTA_BOTTOM,
    Graphic3d_VTA_CENTER,
    Graphic3d_VTA_TOP,
)

from OCP.NCollection import NCollection_String as NCollection_Utf8String

from OCP.BRepFeat import BRepFeat_MakeDPrism, BRepFeat_MakePrism

from OCP.BRepClass3d import BRepClass3d_SolidClassifier, BRepClass3d

from OCP.TCollection import TCollection_AsciiString

from OCP.TopLoc import TopLoc_Location

from OCP.GeomAbs import (
    GeomAbs_Shape,
    GeomAbs_C0,
    GeomAbs_G2,
    GeomAbs_C2,
    GeomAbs_Intersection,
    GeomAbs_JoinType,
    GeomAbs_IsoType,
    GeomAbs_CurveType,
)
from OCP.BRepOffsetAPI import BRepOffsetAPI_MakeFilling
from OCP.BRepOffset import BRepOffset_MakeOffset, BRepOffset_Mode

from OCP.BOPAlgo import (
    BOPAlgo_GlueEnum,
    BOPAlgo_Builder,
    BOPAlgo_BOP,
    BOPAlgo_FUSE,
    BOPAlgo_CUT,
    BOPAlgo_COMMON,
    BOPAlgo_MakerVolume,
    BOPAlgo_Splitter,
)

from OCP.IFSelect import IFSelect_ReturnStatus

from OCP.TopAbs import TopAbs_ShapeEnum, TopAbs_Orientation

from OCP.ShapeAnalysis import (
    ShapeAnalysis_FreeBounds,
    ShapeAnalysis_Edge,
    ShapeAnalysis_Wire,
    ShapeAnalysis_Surface,
    ShapeAnalysis,
    ShapeAnalysis_WireOrder,
)
from OCP.collections import HSequence_TopoDS_Shape as TopTools_HSequenceOfShape

from OCP.GCPnts import (
    GCPnts_AbscissaPoint,
    GCPnts_QuasiUniformAbscissa,
    GCPnts_QuasiUniformDeflection,
)

from OCP.GeomFill import (
    GeomFill_Frenet,
    GeomFill_CorrectedFrenet,
    GeomFill_TrihedronLaw,
)

from OCP.BRepProj import BRepProj_Projection
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

from OCP.IVtkOCC import IVtkOCC_Shape, IVtkOCC_ShapeMesher
from OCP.IVtkVTK import IVtkVTK_ShapeData

# for catching exceptions
from OCP.Standard import Standard_NoSuchObject, Standard_Failure, Standard_TypeMismatch

from OCP.Prs3d import Prs3d_IsoAspect
from OCP.Quantity import Quantity_Color
from OCP.Aspect import Aspect_TOL_SOLID

from OCP.Interface import Interface_Static

from OCP.ShapeCustom import ShapeCustom, ShapeCustom_RestrictionParameters

from OCP.BRepAlgo import BRepAlgo, BRepAlgo_NormalProjection

from OCP.ChFi2d import ChFi2d_FilletAPI  # For Wire.Fillet()

from OCP.GeomConvert import GeomConvert_ApproxCurve

from OCP.Approx import Approx_ParametrizationType

from OCP.LProp import LProp_CLProps3d

from OCP.BinTools import BinTools

from OCP.Adaptor3d import Adaptor3d_IsoCurve, Adaptor3d_Curve

from OCP.GeomAdaptor import GeomAdaptor_Surface

from OCP.OSD import OSD_ThreadPool

from OCP.ShapeExtend import ShapeExtend_Explorer

from math import pi, sqrt, inf, radians, cos

import warnings

from ..utils import deprecate

Real = float | int
GlueLiteral = Literal["partial", "full", None]

TOLERANCE = 1e-6

shape_LUT = {
    ta.TopAbs_VERTEX: "Vertex",
    ta.TopAbs_EDGE: "Edge",
    ta.TopAbs_WIRE: "Wire",
    ta.TopAbs_FACE: "Face",
    ta.TopAbs_SHELL: "Shell",
    ta.TopAbs_SOLID: "Solid",
    ta.TopAbs_COMPSOLID: "CompSolid",
    ta.TopAbs_COMPOUND: "Compound",
}

shape_properties_LUT = {
    ta.TopAbs_VERTEX: None,
    ta.TopAbs_EDGE: BRepGProp.LinearProperties_s,
    ta.TopAbs_WIRE: BRepGProp.LinearProperties_s,
    ta.TopAbs_FACE: BRepGProp.SurfaceProperties_s,
    ta.TopAbs_SHELL: BRepGProp.SurfaceProperties_s,
    ta.TopAbs_SOLID: BRepGProp.VolumeProperties_s,
    ta.TopAbs_COMPOUND: BRepGProp.VolumeProperties_s,
}

inverse_shape_LUT: dict[str, Any] = {v: k for k, v in shape_LUT.items()}

downcast_LUT = {
    ta.TopAbs_VERTEX: TopoDS.Vertex,
    ta.TopAbs_EDGE: TopoDS.Edge,
    ta.TopAbs_WIRE: TopoDS.Wire,
    ta.TopAbs_FACE: TopoDS.Face,
    ta.TopAbs_SHELL: TopoDS.Shell,
    ta.TopAbs_SOLID: TopoDS.Solid,
    ta.TopAbs_COMPSOLID: TopoDS.CompSolid,
    ta.TopAbs_COMPOUND: TopoDS.Compound,
}

geom_LUT = {
    ta.TopAbs_VERTEX: "Vertex",
    ta.TopAbs_EDGE: BRepAdaptor_Curve,
    ta.TopAbs_WIRE: "Wire",
    ta.TopAbs_FACE: BRepAdaptor_Surface,
    ta.TopAbs_SHELL: "Shell",
    ta.TopAbs_SOLID: "Solid",
    ta.TopAbs_SOLID: "CompSolid",
    ta.TopAbs_COMPOUND: "Compound",
}

ancestors_LUT = {
    "Vertex": ta.TopAbs_EDGE,
    "Edge": ta.TopAbs_WIRE,
    "Wire": ta.TopAbs_FACE,
    "Face": ta.TopAbs_SHELL,
    "Shell": ta.TopAbs_SOLID,
}

T = TypeVar("T", bound="Shape")


def shapetype(obj: TopoDS_Shape) -> TopAbs_ShapeEnum:

    if obj.IsNull():
        raise ValueError("Null TopoDS_Shape object")

    return obj.ShapeType()


def downcast(obj: TopoDS_Shape) -> TopoDS_Shape:
    """
    Downcasts a TopoDS object to suitable specialized type
    """

    f_downcast: Any = downcast_LUT[shapetype(obj)]
    rv = f_downcast(obj)

    return rv


def fix(obj: TopoDS_Shape) -> TopoDS_Shape:
    """
    Fix a TopoDS object to suitable specialized type
    """

    sf = ShapeFix_Shape(obj)
    sf.Perform()

    return downcast(sf.Shape())


def _write_step(
    writer: STEPControl_Writer | STEPCAFControl_Writer, target: ExportTarget
) -> IFSelect_ReturnStatus:
    if isinstance(target, (str, PathLike)):
        return writer.Write(fspath(target))

    # OCP can abort Python if write() raises. Only pass a checked, native BytesIO.
    if type(target) is BytesIO:
        target.write(b"")  # Reject closed buffers and outstanding memory views.
        return writer.WriteStream(target)

    buffer = BytesIO()
    status = writer.WriteStream(buffer)
    if status == IFSelect_ReturnStatus.IFSelect_RetDone:
        data = buffer.getvalue()
        written = target.write(data)
        # Some file-like objects return None on success, but for a raw stream None
        # means that nothing was written.
        if written is None and not isinstance(target, RawIOBase):
            return status
        if written != len(data):
            raise OSError("Incomplete STEP write")
    return status


class Shape(object):
    """
    Represents a shape in the system. Wraps TopoDS_Shape.
    """

    wrapped: TopoDS_Shape
    forConstruction: bool

    def __init__(self, obj: TopoDS_Shape) -> None:
        self.wrapped = downcast(obj)

        self.forConstruction = False
        # Helps identify this solid through the use of an ID
        self.label = ""

    def clean(self: T) -> T:
        """Experimental clean using ShapeUpgrade"""

        upgrader = ShapeUpgrade_UnifySameDomain(self.wrapped, True, True, True)
        upgrader.AllowInternalEdges(False)
        upgrader.Build()

        return self.__class__(upgrader.Shape())

    def fix(self: T) -> T:
        """Try to fix shape if not valid"""
        if not self.isValid():
            fixed = fix(self.wrapped)

            return self.__class__(fixed)

        return self

    @classmethod
    def cast(cls, obj: TopoDS_Shape, forConstruction: bool = False) -> Shape:
        "Returns the right type of wrapper, given a OCCT object"

        tr = None

        # define the shape lookup table for casting
        constructor_LUT = {
            ta.TopAbs_VERTEX: Vertex,
            ta.TopAbs_EDGE: Edge,
            ta.TopAbs_WIRE: Wire,
            ta.TopAbs_FACE: Face,
            ta.TopAbs_SHELL: Shell,
            ta.TopAbs_SOLID: Solid,
            ta.TopAbs_COMPSOLID: CompSolid,
            ta.TopAbs_COMPOUND: Compound,
        }

        t = shapetype(obj)
        # NB downcast is needed to handle TopoDS_Shape types
        tr = constructor_LUT[t](downcast(obj))
        tr.forConstruction = forConstruction

        return tr

    def exportStl(
        self,
        fileName: str,
        tolerance: float = 1e-3,
        angularTolerance: float = 0.1,
        ascii: bool = False,
        relative: bool = True,
        parallel: bool = True,
    ) -> bool:
        """
        Exports a shape to a specified STL file.

        :param fileName: The path and file name to write the STL output to.
        :param tolerance: A linear deflection setting which limits the distance between a curve and its tessellation.
            Setting this value too low will result in large meshes that can consume computing resources.
            Setting the value too high can result in meshes with a level of detail that is too low.
            Default is 1e-3, which is a good starting point for a range of cases.
        :param angularTolerance: Angular deflection setting which limits the angle between subsequent segments in a polyline. Default is 0.1.
        :param ascii: Export the file as ASCII (True) or binary (False) STL format.  Default is binary.
        :param relative: If True, tolerance will be scaled by the size of the edge being meshed. Default is True.
            Setting this value to True may cause large features to become faceted, or small features dense.
        :param parallel: If True, OCCT will use parallel processing to mesh the shape. Default is True.
        """
        # The constructor used here automatically calls mesh.Perform(). https://dev.opencascade.org/doc/refman/html/class_b_rep_mesh___incremental_mesh.html#a3a383b3afe164161a3aa59a492180ac6
        BRepMesh_IncrementalMesh(
            self.wrapped, tolerance, relative, angularTolerance, parallel
        )

        writer = StlAPI_Writer()
        writer.ASCIIMode = ascii

        return writer.Write(self.wrapped, fileName)

    def exportStep(
        self,
        fileName: ExportTarget,
        unit: UnitLiterals = "MM",
        outputUnit: UnitLiterals | None = None,
        **kwargs: Any,
    ) -> IFSelect_ReturnStatus:
        """
        Export this shape to a STEP file or binary stream.
        kwargs is used to provide additional optional keyword arguments to configure the exporter.

        :param fileName: File path or writable binary stream.
        :param unit: The internal unit of the model's geometry values. Default "MM".
        :type unit: UnitLiterals
        :param outputUnit: The unit to use in the STEP file header. If None, defaults to the value of ``unit``.
            Use this when you want the output file to declare a different unit than the model's internal unit,
            for example to export a MM model as a STEP file declaring meters.
        :type outputUnit: UnitLiterals or None
        :param write_pcurves: Enable or disable writing parametric curves to the STEP file. Default True.
            If False, writes STEP file without pcurves. This decreases the size of the resulting STEP file.
        :type write_pcurves: bool
        :param precision_mode: Controls the uncertainty value for STEP entities. Specify -1, 0, or 1. Default 0.
            See OCCT documentation.
        :type precision_mode: int
        """

        # Handle the extra settings for the STEP export
        pcurves = 1
        if "write_pcurves" in kwargs and not kwargs["write_pcurves"]:
            pcurves = 0
        precision_mode = kwargs["precision_mode"] if "precision_mode" in kwargs else 0

        writer = STEPControl_Writer()
        Interface_Static.SetIVal_s("write.surfacecurve.mode", pcurves)
        Interface_Static.SetIVal_s("write.precision.mode", precision_mode)
        Interface_Static.SetCVal_s("xstep.cascade.unit", unit.upper())
        Interface_Static.SetCVal_s(
            "write.step.unit", outputUnit if outputUnit is not None else unit.upper()
        )
        writer.Transfer(self.wrapped, STEPControl_AsIs)

        return _write_step(writer, fileName)

    def exportBrep(self, f: str | BytesIO) -> bool:
        """
        Export this shape to a BREP file
        """

        rv = BRepTools.Write_s(self.wrapped, f)

        return True if rv is None else rv

    @classmethod
    def importBrep(cls, f: str | BytesIO) -> Shape:
        """
        Import shape from a BREP file
        """
        s = TopoDS_Shape()
        builder = BRep_Builder()

        BRepTools.Read_s(s, f, builder)

        if s.IsNull():
            raise ValueError(f"Could not import {f}")

        return cls.cast(s)

    def exportBin(self, f: str | BytesIO) -> bool:
        """
        Export this shape to a binary BREP file.
        """

        rv = BinTools.Write_s(self.wrapped, f)

        return True if rv is None else rv

    @classmethod
    def importBin(cls, f: str | BytesIO) -> Shape:
        """
        Import shape from a binary BREP file.
        """
        s = TopoDS_Shape()

        BinTools.Read_s(s, f)

        return cls.cast(s)

    @classmethod
    def importStep(cls, fileName: str, unit: UnitLiterals = "MM") -> Shape:
        """
        Import shape from a STEP file.

        :param fileName: Path to the STEP file to import.
        :param unit: Sets the target OpenCASCADE unit - OCCT scales from the file's
            declared unit to this unit. Default "MM".
        :type unit: UnitLiterals
        """

        from .importers import _importStep

        shapes = _importStep(fileName, unit)

        if not shapes:
            raise ValueError(f"No shape found in {fileName}")

        return shapes[0] if len(shapes) == 1 else Compound.makeCompound(shapes)

    def geomType(self) -> Geoms:
        """
        Gets the underlying geometry type.

        Implementations can return any values desired, but the values the user
        uses in type filters should correspond to these.

        As an example, if a user does::

            CQ(object).faces("%mytype")

        The expectation is that the geomType attribute will return 'mytype'

        The return values depend on the type of the shape:

        | Vertex:  always 'Vertex'
        | Edge:   LINE, CIRCLE, ELLIPSE, HYPERBOLA, PARABOLA, BEZIER,
        |         BSPLINE, OFFSET, OTHER
        | Face:   PLANE, CYLINDER, CONE, SPHERE, TORUS, BEZIER, BSPLINE,
        |         REVOLUTION, EXTRUSION, OFFSET, OTHER
        | Solid:  'Solid'
        | Shell:  'Shell'
        | Compound: 'Compound'
        | Wire:   'Wire'

        :returns: A string according to the geometry type
        """

        tr: Any = geom_LUT[shapetype(self.wrapped)]

        if isinstance(tr, str):
            rv = tr
        elif tr is BRepAdaptor_Curve:
            rv = geom_LUT_EDGE[tr(tcast(TopoDS_Edge, self.wrapped)).GetType()]
        else:
            rv = geom_LUT_FACE[tr(self.wrapped).GetType()]

        return tcast(Geoms, rv)

    def hashCode(self) -> int:
        """
        Returns a hashed value denoting this shape. It is computed from the
        TShape and the Location. The Orientation is not used.
        """
        return hash(self.wrapped)

    def isNull(self) -> bool:
        """
        Returns true if this shape is null. In other words, it references no
        underlying shape with the potential to be given a location and an
        orientation.
        """
        return self.wrapped.IsNull()

    def isSame(self, other: Shape) -> bool:
        """
        Returns True if other and this shape are same, i.e. if they share the
        same TShape with the same Locations. Orientations may differ. Also see
        :py:meth:`isEqual`
        """
        return self.wrapped.IsSame(other.wrapped)

    def isEqual(self, other: Shape) -> bool:
        """
        Returns True if two shapes are equal, i.e. if they share the same
        TShape with the same Locations and Orientations. Also see
        :py:meth:`isSame`.
        """
        return self.wrapped.IsEqual(other.wrapped)

    def isValid(self) -> bool:
        """
        Returns True if no defect is detected on the shape S or any of its
        subshapes. See the OCCT docs on BRepCheck_Analyzer::IsValid for a full
        description of what is checked.
        """
        return BRepCheck_Analyzer(self.wrapped).IsValid()

    def BoundingBox(
        self, tolerance: float | None = None
    ) -> BoundBox:  # need to implement that in GEOM
        """
        Create a bounding box for this Shape.

        :param tolerance: Tolerance value passed to :class:`BoundBox`
        :returns: A :class:`BoundBox` object for this Shape
        """
        return BoundBox._fromTopoDS(self.wrapped, tol=tolerance)

    def mirror(
        self,
        mirrorPlane: Literal["XY", "YX", "XZ", "ZX", "YZ", "ZY"] | VectorLike = "XY",
        basePointVector: VectorLike = (0, 0, 0),
    ) -> Shape:
        """
        Applies a mirror transform to this Shape. Does not duplicate objects
        about the plane.

        :param mirrorPlane: The direction of the plane to mirror about - one of
            'XY', 'XZ' or 'YZ'
        :param basePointVector: The origin of the plane to mirror about
        :returns: The mirrored shape
        """
        if isinstance(mirrorPlane, str):
            if mirrorPlane == "XY" or mirrorPlane == "YX":
                mirrorPlaneNormalVector = gp_Dir(0, 0, 1)
            elif mirrorPlane == "XZ" or mirrorPlane == "ZX":
                mirrorPlaneNormalVector = gp_Dir(0, 1, 0)
            elif mirrorPlane == "YZ" or mirrorPlane == "ZY":
                mirrorPlaneNormalVector = gp_Dir(1, 0, 0)
        else:
            if isinstance(mirrorPlane, tuple):
                mirrorPlaneNormalVector = gp_Dir(*mirrorPlane)
            elif isinstance(mirrorPlane, Vector):
                mirrorPlaneNormalVector = mirrorPlane.toDir()

        if isinstance(basePointVector, tuple):
            basePointVector = Vector(basePointVector)

        T = gp_Trsf()
        T.SetMirror(gp_Ax2(gp_Pnt(*basePointVector.toTuple()), mirrorPlaneNormalVector))

        return self._apply_transform(T)

    @staticmethod
    def _center_of_mass(shape: Shape) -> Vector:

        Properties = GProp_GProps()
        BRepGProp.VolumeProperties_s(shape.wrapped, Properties)

        return Vector(Properties.CentreOfMass())

    @staticmethod
    def matrixOfInertia(obj: Shape) -> list[list[float]]:
        """
        Calculates the matrix of inertia of an object.
        Since the part's density is unknown, this result is inertia/density with units of [1/length].
        :param obj: Compute the matrix of inertia of this object
        """
        Properties = GProp_GProps()
        calc_function = shape_properties_LUT[shapetype(obj.wrapped)]

        if calc_function:
            calc_function(obj.wrapped, Properties)
            moi = Properties.MatrixOfInertia()
            return [[moi.Value(i, j) for j in range(1, 4)] for i in range(1, 4)]

        raise NotImplementedError

    def Center(self) -> Vector:
        """
        :returns: The point of the center of mass of this Shape
        """

        return Shape.centerOfMass(self)

    def CenterOfBoundBox(self, tolerance: float | None = None) -> Vector:
        """
        :param tolerance: Tolerance passed to the :py:meth:`BoundingBox` method
        :returns: Center of the bounding box of this shape
        """
        return self.BoundingBox(tolerance=tolerance).center

    @staticmethod
    def CombinedCenter(objects: Iterable[Shape]) -> Vector:
        """
        Calculates the center of mass of multiple objects.

        :param objects: A list of objects with mass
        """
        total_mass = sum(Shape.computeMass(o) for o in objects)
        weighted_centers = [
            Shape.centerOfMass(o).multiply(Shape.computeMass(o)) for o in objects
        ]

        sum_wc = weighted_centers[0]
        for wc in weighted_centers[1:]:
            sum_wc = sum_wc.add(wc)

        return Vector(sum_wc.multiply(1.0 / total_mass))

    @staticmethod
    def _mass_calc_function(obj: Shape) -> Any:
        """
        Helper to find the correct mass calculation function with special compound handling.
        """

        type_ = shapetype(obj.wrapped)

        # special handling of compounds - first non-compound child is assumed to define the type of the operation
        if type_ == ta.TopAbs_COMPOUND:

            # if the compound is not empty check its children
            if obj:
                # first child
                child = next(iter(obj))

                # if compound, go deeper
                while child.ShapeType() == "Compound":
                    child = next(iter(child))

                type_ = shapetype(child.wrapped)

            # if the compound is empty assume it was meant to be a solid
            else:
                type_ = ta.TopAbs_SOLID

        # get the function based on dimensionality of the object
        return shape_properties_LUT[type_]

    @staticmethod
    def computeMass(obj: Shape, tol: float | None = None) -> float:
        """
        Calculates the 'mass' of an object.

        :param obj: Compute the mass of this object
        :param tol: Numerical integration tolerance (optional).
        """
        Properties = GProp_GProps()
        calc_function = Shape._mass_calc_function(obj)

        calc_function(obj.wrapped, Properties, *((tol,) if tol else ()))

        return Properties.Mass()

    @staticmethod
    def centerOfMass(obj: Shape) -> Vector:
        """
        Calculates the center of 'mass' of an object.

        :param obj: Compute the center of mass of this object
        """

        if obj.ShapeType() == "Vertex":
            geom_point = BRep_Tool.Pnt_s(tcast(TopoDS_Vertex, downcast(obj.wrapped)))
            return Vector(geom_point.X(), geom_point.Y(), geom_point.Z())

        Properties = GProp_GProps()
        calc_function = Shape._mass_calc_function(obj)

        calc_function(obj.wrapped, Properties)

        return Vector(Properties.CentreOfMass())

    @staticmethod
    def CombinedCenterOfBoundBox(objects: list[Shape]) -> Vector:
        """
        Calculates the center of a bounding box of multiple objects.

        :param objects: A list of objects
        """
        total_mass = len(objects)

        weighted_centers = []
        for o in objects:
            weighted_centers.append(BoundBox._fromTopoDS(o.wrapped).center)

        sum_wc = weighted_centers[0]
        for wc in weighted_centers[1:]:
            sum_wc = sum_wc.add(wc)

        return Vector(sum_wc.multiply(1.0 / total_mass))

    def Closed(self) -> bool:
        """
        :returns: The closedness flag
        """
        return self.wrapped.Closed()

    def ShapeType(self) -> Shapes:
        return tcast(Shapes, shape_LUT[shapetype(self.wrapped)])

    def _entities(self, topo_type: Shapes) -> Iterable[TopoDS_Shape]:

        shape_set = TopTools_IndexedMapOfShape()
        TopExp.MapShapes_s(self.wrapped, inverse_shape_LUT[topo_type], shape_set)

        return tcast(Iterable[TopoDS_Shape], shape_set)

    def _entitiesFrom(
        self, child_type: Shapes, parent_type: Shapes
    ) -> dict[Shape, list[Shape]]:

        res = TopTools_IndexedDataMapOfShapeListOfShape()

        TopExp.MapShapesAndAncestors_s(
            self.wrapped,
            inverse_shape_LUT[child_type],
            inverse_shape_LUT[parent_type],
            res,
        )

        out: dict[Shape, list[Shape]] = {}
        for i in range(1, res.Extent() + 1):
            out[Shape.cast(res.FindKey(i))] = [
                Shape.cast(el) for el in res.FindFromIndex(i)
            ]

        return out

    def Vertices(self) -> list[Vertex]:
        """
        :returns: All the vertices in this Shape
        """

        return [Vertex(i) for i in self._entities("Vertex")]

    def Edges(self) -> list[Edge]:
        """
        :returns: All the edges in this Shape
        """

        return [
            Edge(i)
            for i in self._entities("Edge")
            if not BRep_Tool.Degenerated_s(TopoDS.Edge(i))
        ]

    def Compounds(self) -> list[Compound]:
        """
        :returns: All the compounds in this Shape
        """

        return [Compound(i) for i in self._entities("Compound")]

    def Wires(self) -> list[Wire]:
        """
        :returns: All the wires in this Shape
        """

        return [Wire(i) for i in self._entities("Wire")]

    def Faces(self) -> list[Face]:
        """
        :returns: All the faces in this Shape
        """

        return [Face(i) for i in self._entities("Face")]

    def Shells(self) -> list[Shell]:
        """
        :returns: All the shells in this Shape
        """

        return [Shell(i) for i in self._entities("Shell")]

    def Solids(self) -> list[Solid]:
        """
        :returns: All the solids in this Shape
        """

        return [Solid(i) for i in self._entities("Solid")]

    def CompSolids(self) -> list[CompSolid]:
        """
        :returns: All the compsolids in this Shape
        """

        return [CompSolid(i) for i in self._entities("CompSolid")]

    def _filter(self, selector: Selector | str | None, objs: Iterable[Shape]) -> Shape:

        selectorObj: Selector
        if selector:
            if isinstance(selector, str):
                selectorObj = StringSyntaxSelector(selector)
            else:
                selectorObj = selector
            selected = selectorObj.filter(list(objs))
        else:
            selected = list(objs)

        if len(selected) == 1:
            rv = selected[0]
        else:
            rv = Compound.makeCompound(selected)

        return rv

    def _filter_single(
        self, selector: Selector | str | None, objs: Iterable[Shape]
    ) -> Shape:

        selectorObj: Selector
        if selector:
            if isinstance(selector, str):
                selectorObj = StringSyntaxSelector(selector)
            else:
                selectorObj = selector
            selected = selectorObj.filter(list(objs))
        else:
            selected = list(objs)

        if len(selected) == 0:
            raise ValueError("No Shape available for selection")
        else:
            rv = selected[0]

        return rv

    def vertices(self, selector: Selector | str | None = None) -> Shape:
        """
        Select vertices.
        """

        return self._filter(selector, map(Shape.cast, self._entities("Vertex")))

    def edges(self, selector: Selector | str | None = None) -> Shape:
        """
        Select edges.
        """

        return self._filter(selector, map(Shape.cast, self._entities("Edge")))

    def wires(self, selector: Selector | str | None = None) -> Shape:
        """
        Select wires.
        """

        return self._filter(selector, map(Shape.cast, self._entities("Wire")))

    def faces(self, selector: Selector | str | None = None) -> Shape:
        """
        Select faces.
        """

        return self._filter(selector, map(Shape.cast, self._entities("Face")))

    def shells(self, selector: Selector | str | None = None) -> Shape:
        """
        Select shells.
        """

        return self._filter(selector, map(Shape.cast, self._entities("Shell")))

    def solids(self, selector: Selector | str | None = None) -> Shape:
        """
        Select solids.
        """

        return self._filter(selector, map(Shape.cast, self._entities("Solid")))

    def vertex(self, selector: Selector | str | None = None) -> Vertex:
        """
        Select a single vertex.
        """

        return tcast(
            Vertex,
            self._filter_single(selector, map(Shape.cast, self._entities("Vertex"))),
        )

    def edge(self, selector: Selector | str | None = None) -> Edge:
        """
        Select a single edge.
        """

        return tcast(
            Edge, self._filter_single(selector, map(Shape.cast, self._entities("Edge")))
        )

    def wire(self, selector: Selector | str | None = None) -> Wire:
        """
        Select a single wire.
        """

        return tcast(
            Wire, self._filter_single(selector, map(Shape.cast, self._entities("Wire")))
        )

    def face(self, selector: Selector | str | None = None) -> Face:
        """
        Select a single face.
        """

        return tcast(
            Face, self._filter_single(selector, map(Shape.cast, self._entities("Face")))
        )

    def shell(self, selector: Selector | str | None = None) -> Shell:
        """
        Select a single shell.
        """

        return tcast(
            Shell,
            self._filter_single(selector, map(Shape.cast, self._entities("Shell"))),
        )

    def solid(self, selector: Selector | str | None = None) -> Solid:
        """
        Select a single solid.
        """

        return tcast(
            Solid,
            self._filter_single(selector, map(Shape.cast, self._entities("Solid"))),
        )

    def Area(self) -> float:
        """
        :returns: The surface area of all faces in this Shape
        """
        Properties = GProp_GProps()
        BRepGProp.SurfaceProperties_s(self.wrapped, Properties)

        return Properties.Mass()

    def Volume(self, tol: float | None = None) -> float:
        """
        :returns: The volume of this Shape
        """
        # when density == 1, mass == volume
        return Shape.computeMass(self, tol)

    def _apply_transform(self: T, Tr: gp_Trsf) -> T:

        return self.__class__(BRepBuilderAPI_Transform(self.wrapped, Tr, True).Shape())

    def rotate(
        self: T, startVector: VectorLike, endVector: VectorLike, angleDegrees: float
    ) -> T:
        """
        Rotates a shape around an axis.

        :param startVector: start point of rotation axis
        :type startVector: either a 3-tuple or a Vector
        :param endVector: end point of rotation axis
        :type endVector: either a 3-tuple or a Vector
        :param angleDegrees:  angle to rotate, in degrees
        :returns: a copy of the shape, rotated
        """
        if type(startVector) == tuple:
            startVector = Vector(startVector)

        if type(endVector) == tuple:
            endVector = Vector(endVector)

        Tr = gp_Trsf()
        Tr.SetRotation(
            gp_Ax1(
                Vector(startVector).toPnt(),
                (Vector(endVector) - Vector(startVector)).toDir(),
            ),
            radians(angleDegrees),
        )

        return self._apply_transform(Tr)

    def translate(self: T, vector: VectorLike) -> T:
        """
        Translates this shape through a transformation.
        """

        T = gp_Trsf()
        T.SetTranslation(Vector(vector).wrapped)

        return self._apply_transform(T)

    def scale(self, factor: float) -> Shape:
        """
        Scales this shape through a transformation.
        """

        T = gp_Trsf()
        T.SetScale(gp_Pnt(), factor)

        return self._apply_transform(T)

    def copy(self: T, mesh: bool = False) -> T:
        """
        Creates a new object that is a copy of this object.

        :param mesh: should I copy the triangulation too (default: False)
        :returns: a copy of the object
        """

        return self.__class__(BRepBuilderAPI_Copy(self.wrapped, True, mesh).Shape())

    def transformShape(self, tMatrix: Matrix) -> Shape:
        """
        Transforms this Shape by tMatrix. Also see :py:meth:`transformGeometry`.

        :param tMatrix: The transformation matrix
        :returns: a copy of the object, transformed by the provided matrix,
            with all objects keeping their type
        """

        r = Shape.cast(
            BRepBuilderAPI_Transform(self.wrapped, tMatrix.wrapped.Trsf()).Shape()
        )
        r.forConstruction = self.forConstruction

        return r

    def transformGeometry(self, tMatrix: Matrix) -> Shape:
        """
        Transforms this shape by tMatrix.

        WARNING: transformGeometry will sometimes convert lines and circles to
        splines, but it also has the ability to handle skew and stretching
        transformations.

        If your transformation is only translation and rotation, it is safer to
        use :py:meth:`transformShape`, which doesn't change the underlying type
        of the geometry, but cannot handle skew transformations.

        :param tMatrix: The transformation matrix
        :returns: a copy of the object, but with geometry transformed instead
            of just rotated.
        """
        r = Shape.cast(
            BRepBuilderAPI_GTransform(self.wrapped, tMatrix.wrapped, True).Shape()
        )
        r.forConstruction = self.forConstruction

        return r

    def location(self) -> Location:
        """
        Return the current location
        """

        return Location(self.wrapped.Location())

    def locate(self: T, loc: Location) -> T:
        """
        Apply a location in absolute sense to self.
        """

        self.wrapped.Location(loc.wrapped)

        return self

    def located(self: T, loc: Location) -> T:
        """
        Apply a location in absolute sense to a copy of self.
        """

        r = self.__class__(self.wrapped.Located(loc.wrapped))
        r.forConstruction = self.forConstruction

        return r

    @multimethod
    def move(self: T, loc: Location) -> T:
        """
        Apply a location in relative sense (i.e. update current location) to self.
        """

        self.wrapped.Move(loc.wrapped)

        return self

    @multimethod
    def move(
        self: T,
        x: Real = 0,
        y: Real = 0,
        z: Real = 0,
        rx: Real = 0,
        ry: Real = 0,
        rz: Real = 0,
    ) -> T:
        """
        Apply translation and rotation in relative sense (i.e. update current location) to self.
        """

        self.wrapped.Move(Location(x, y, z, rx, ry, rz).wrapped)

        return self

    @multimethod
    def move(self: T, loc: VectorLike) -> T:
        """
        Apply a VectorLike in relative sense (i.e. update current location) to self.
        """

        self.wrapped.Move(Location(loc).wrapped)

        return self

    @multimethod
    def move(self: T, s: Shape) -> T:
        """
        Apply a Shape as a Location in relative sense (i.e. update current location) to self.
        """

        return self.move(s.toLocs()[0])

    @multimethod
    def moved(self: T, s: Shape) -> Shape:
        """
        Apply a Shape as a Location in relative sense (i.e. update current location) to a copy of self.
        """

        return self.moved(s.toLocs())

    @multimethod
    def moved(self: T, loc: Location) -> T:
        """
        Apply a location in relative sense (i.e. update current location) to a copy of self.
        """

        r = self.__class__(self.wrapped.Moved(loc.wrapped))
        r.forConstruction = self.forConstruction

        return r

    @multimethod
    def moved(self: T, loc1: Location, loc2: Location, *locs: Location) -> Shape:
        """
        Apply multiple locations.
        """

        return self.moved((loc1, loc2) + locs)

    @multimethod
    def moved(self: T, locs: Sequence[Location]) -> Shape:
        """
        Apply multiple locations.
        """

        rv = []

        for l in locs:
            rv.append(self.wrapped.Moved(l.wrapped))

        return _compound_or_shape(rv)

    @multimethod
    def moved(
        self: T,
        x: Real = 0,
        y: Real = 0,
        z: Real = 0,
        rx: Real = 0,
        ry: Real = 0,
        rz: Real = 0,
    ) -> T:
        """
        Apply translation and rotation in relative sense to a copy of self.
        """

        return self.moved(Location(x, y, z, rx, ry, rz))

    @multimethod
    def moved(self: T, loc: VectorLike) -> T:
        """
        Apply a VectorLike in relative sense to a copy of self.
        """

        return self.moved(Location(loc))

    @multimethod
    def moved(self: T, loc1: VectorLike, loc2: VectorLike, *locs: VectorLike) -> Shape:
        """
        Apply multiple VectorLikes in relative sense to a copy of self.
        """

        return self.moved(
            (Location(loc1), Location(loc2)) + tuple(Location(loc) for loc in locs)
        )

    @multimethod
    def moved(self: T, loc: Sequence[VectorLike]) -> Shape:
        """
        Apply multiple VectorLikes in relative sense to a copy of self.
        """

        return self.moved(tuple(Location(l) for l in loc))

    def __hash__(self) -> int:

        return self.hashCode()

    def __eq__(self, other: Any) -> bool:

        return self.isSame(other) if isinstance(other, Shape) else False

    def _bool_op(
        self,
        args: Iterable[Shape],
        tools: Iterable[Shape],
        op: BRepAlgoAPI_BooleanOperation | BRepAlgoAPI_Splitter,
        parallel: bool = True,
    ) -> Shape:
        """
        Generic boolean operation

        :param parallel: Sets the SetRunParallel flag, which enables parallel execution of boolean operations in OCC kernel
        """

        arg = TopTools_ListOfShape()
        for obj in args:
            arg.Append(obj.wrapped)

        tool = TopTools_ListOfShape()
        for obj in tools:
            tool.Append(obj.wrapped)

        op.SetArguments(arg)
        op.SetTools(tool)

        op.SetRunParallel(parallel)
        op.Build()

        return Shape.cast(op.Shape())

    def cut(self, *toCut: Shape, tol: float | None = None) -> Shape:
        """
        Remove the positional arguments from this Shape.

        :param tol: Fuzzy mode tolerance
        """

        cut_op = BRepAlgoAPI_Cut()

        if tol:
            cut_op.SetFuzzyValue(tol)

        return self._bool_op((self,), toCut, cut_op)

    def fuse(
        self, *toFuse: Shape, glue: bool = False, tol: float | None = None
    ) -> Shape:
        """
        Fuse the positional arguments with this Shape.

        :param glue: Sets the glue option for the algorithm, which allows
            increasing performance of the intersection of the input shapes
        :param tol: Fuzzy mode tolerance
        """

        fuse_op = BRepAlgoAPI_Fuse()
        if glue:
            fuse_op.SetGlue(BOPAlgo_GlueEnum.BOPAlgo_GlueShift)
        if tol:
            fuse_op.SetFuzzyValue(tol)

        rv = self._bool_op((self,), toFuse, fuse_op)

        return rv

    def intersect(self, *toIntersect: Shape, tol: float | None = None) -> Shape:
        """
        Intersection of the positional arguments and this Shape.

        :param tol: Fuzzy mode tolerance
        """

        intersect_op = BRepAlgoAPI_Common()

        if tol:
            intersect_op.SetFuzzyValue(tol)

        return self._bool_op((self,), toIntersect, intersect_op)

    def facesIntersectedByLine(
        self,
        point: VectorLike,
        axis: VectorLike,
        tol: float = 1e-4,
        direction: Literal["AlongAxis", "Opposite"] | None = None,
    ) -> list[Face]:
        """
        Computes the intersections between the provided line and the faces of this Shape

        :param point: Base point for defining a line
        :param axis: Axis on which the line rests
        :param tol: Intersection tolerance
        :param direction: Valid values: "AlongAxis", "Opposite";
            If specified, will ignore all faces that are not in the specified direction
            including the face where the point lies if it is the case
        :returns: A list of intersected faces sorted by distance from point
        """

        oc_point = (
            gp_Pnt(*point.toTuple()) if isinstance(point, Vector) else gp_Pnt(*point)
        )
        oc_axis = (
            gp_Dir(Vector(axis).wrapped)
            if not isinstance(axis, Vector)
            else gp_Dir(axis.wrapped)
        )

        line = gce_MakeLin(oc_point, oc_axis).Value()
        shape = self.wrapped

        intersectMaker = BRepIntCurveSurface_Inter()
        intersectMaker.Init(shape, line, tol)

        faces_dist = []  # using a list instead of a dictionary to be able to sort it
        while intersectMaker.More():
            interPt = intersectMaker.Pnt()
            interDirMk = gce_MakeDir(oc_point, interPt)

            distance = oc_point.SquareDistance(interPt)

            # interDir is not done when `oc_point` and `oc_axis` have the same coord
            if interDirMk.IsDone():
                interDir: Any = interDirMk.Value()
            else:
                interDir = None

            if direction == "AlongAxis":
                if (
                    interDir is not None
                    and not interDir.IsOpposite(oc_axis, tol)
                    and distance > tol
                ):
                    faces_dist.append((intersectMaker.Face(), distance))

            elif direction == "Opposite":
                if (
                    interDir is not None
                    and interDir.IsOpposite(oc_axis, tol)
                    and distance > tol
                ):
                    faces_dist.append((intersectMaker.Face(), distance))

            elif direction is None:
                faces_dist.append(
                    (intersectMaker.Face(), abs(distance))
                )  # will sort all intersected faces by distance whatever the direction is
            else:
                raise ValueError(
                    "Invalid direction specification.\nValid specification are 'AlongAxis' and 'Opposite'."
                )

            intersectMaker.Next()

        faces_dist.sort(key=lambda x: x[1])
        faces = [face[0] for face in faces_dist]

        return [Face(face) for face in faces]

    def split(self, *splitters: Shape) -> Shape:
        """
        Split this shape with the positional arguments.
        """

        split_op = BRepAlgoAPI_Splitter()

        return self._bool_op((self,), splitters, split_op)

    def distance(self, other: Shape) -> float:
        """
        Minimal distance between two shapes
        """

        dist_calc = BRepExtrema_DistShapeShape(self.wrapped, other.wrapped)
        dist_calc.SetMultiThread(True)

        return dist_calc.Value()

    def distances(self, *others: Shape) -> Iterator[float]:
        """
        Minimal distances to between self and other shapes
        """

        dist_calc = BRepExtrema_DistShapeShape()
        dist_calc.SetMultiThread(True)

        dist_calc.LoadS1(self.wrapped)

        for s in others:
            dist_calc.LoadS2(s.wrapped)
            dist_calc.Perform()

            yield dist_calc.Value()

    def mesh(self, tolerance: float, angularTolerance: float = 0.1) -> None:
        """
        Generate triangulation if none exists.
        """

        if not BRepTools.Triangulation_s(self.wrapped, tolerance):
            BRepMesh_IncrementalMesh(self.wrapped, tolerance, True, angularTolerance)

    def tessellate(
        self, tolerance: float, angularTolerance: float = 0.1
    ) -> tuple[list[Vector], list[tuple[int, int, int]]]:
        """
        Convert the shape to a triangle mesh.

        Triangles with coincident vertices are not returned.

        :param tolerance: Linear deflection, scaled by the size of the edge being meshed.
        :param angularTolerance: Angular deflection in radians. Default is 0.1.
        :return: Vertices and triangles given as vertex index triples.
        """

        self.mesh(tolerance, angularTolerance)

        vertices: list[Vector] = []
        triangles: list[tuple[int, int, int]] = []
        offset = 0

        for f in self.Faces():

            loc = TopLoc_Location()
            poly = BRep_Tool.Triangulation_s(f.wrapped, loc)
            if poly is None:
                continue
            Trsf = loc.Transformation()
            reverse = (
                True
                if f.wrapped.Orientation() == TopAbs_Orientation.TopAbs_REVERSED
                else False
            )

            # add vertices
            nodes = [
                poly.Node(i).Transformed(Trsf).Coord()
                for i in range(1, poly.NbNodes() + 1)
            ]
            vertices += [Vector(*p) for p in nodes]

            # add triangles, skipping those with coincident vertices
            triangles += [
                (
                    (i1 + offset - 1, i3 + offset - 1, i2 + offset - 1)
                    if reverse
                    else (i1 + offset - 1, i2 + offset - 1, i3 + offset - 1)
                )
                for i1, i2, i3 in (t.Get() for t in poly.Triangles())
                if len({nodes[i1 - 1], nodes[i2 - 1], nodes[i3 - 1]}) == 3
            ]

            offset += poly.NbNodes()

        return vertices, triangles

    def toSplines(
        self: T, degree: int = 3, tolerance: float = 1e-3, nurbs: bool = False
    ) -> T:
        """
        Approximate shape with b-splines of the specified degree.

        :param degree: Maximum degree.
        :param tolerance: Approximation tolerance.
        :param nurbs: Use rational splines.
        """

        params = ShapeCustom_RestrictionParameters()

        result = ShapeCustom.BSplineRestriction_s(
            self.wrapped,
            tolerance,  # 3D tolerance
            tolerance,  # 2D tolerance
            degree,
            1,  # dumy value, degree is leading
            ga.GeomAbs_C0,
            ga.GeomAbs_C0,
            True,  # set degree to be leading
            not nurbs,
            params,
        )

        return self.__class__(result)

    def toNURBS(self: T,) -> T:
        """
        Return a NURBS representation of a given shape.
        """

        bldr = BRepBuilderAPI_NurbsConvert(self.wrapped, Copy=True)

        return self.__class__(bldr.Shape())

    def toVtkPolyData(
        self,
        tolerance: float | None = None,
        angularTolerance: float | None = None,
        normals: bool = False,
    ) -> vtkPolyData:
        """
        Convert shape to vtkPolyData
        """

        # vtk must be loaded before getVtkPolyData(), which returns None otherwise
        from vtkmodules.vtkFiltersCore import vtkTriangleFilter, vtkPolyDataNormals

        vtk_shape = IVtkOCC_Shape(self.wrapped)
        shape_data = IVtkVTK_ShapeData()
        shape_mesher = IVtkOCC_ShapeMesher()

        drawer = vtk_shape.Attributes()
        drawer.SetUIsoAspect(Prs3d_IsoAspect(Quantity_Color(), Aspect_TOL_SOLID, 1, 0))
        drawer.SetVIsoAspect(Prs3d_IsoAspect(Quantity_Color(), Aspect_TOL_SOLID, 1, 0))

        if tolerance:
            drawer.SetDeviationCoefficient(tolerance)

        if angularTolerance:
            drawer.SetDeviationAngle(angularTolerance)

        shape_mesher.Build(vtk_shape, shape_data)

        rv = shape_data.getVtkPolyData()

        # convert to triangles and split edges
        t_filter = vtkTriangleFilter()
        t_filter.SetInputData(rv)
        t_filter.Update()

        rv = t_filter.GetOutput()

        # compute normals
        if normals:
            n_filter = vtkPolyDataNormals()
            n_filter.SetComputePointNormals(True)
            n_filter.SetComputeCellNormals(True)
            n_filter.SetFeatureAngle(360)
            n_filter.SetInputData(rv)
            n_filter.Update()

            rv = n_filter.GetOutput()

        return rv

    def _repr_javascript_(self) -> str:
        """
        Jupyter 3D representation support
        """

        from .jupyter_tools import display

        return display(self)._repr_javascript_()

    def __iter__(self) -> Iterator[Shape]:
        """
        Iterate over subshapes.
        """

        it = TopoDS_Iterator(self.wrapped)

        while it.More():
            yield Shape.cast(it.Value())
            it.Next()

    def ancestors(self, ctx: Shape, kind: Shapes) -> Compound:
        """
        Iterate over ancestors, i.e. shapes of type kind within ctx shape that contain self.
        """

        shape_map = TopTools_IndexedDataMapOfShapeListOfShape()

        TopExp.MapShapesAndAncestors_s(
            ctx.wrapped, shapetype(self.wrapped), inverse_shape_LUT[kind], shape_map
        )

        return Compound.makeCompound(
            Shape.cast(s) for s in shape_map.FindFromKey(self.wrapped)
        )

    def siblings(
        self, ctx: Shape, kind: Shapes, level: int | Iterable[int] = 1
    ) -> Compound:
        """
        Iterate over siblings, i.e. shapes within ctx shape that share subshapes of type kind with self.
        """

        shape_map = TopTools_IndexedDataMapOfShapeListOfShape()
        TopExp.MapShapesAndAncestors_s(
            ctx.wrapped, inverse_shape_LUT[kind], shapetype(self.wrapped), shape_map,
        )
        exclude = TopTools_IndexedMapOfShape()

        def _siblings(shapes: Iterable[Shape], level: int) -> set[Shape]:

            rv: set[Shape] = set()

            for s in shapes:
                exclude.Add(s.wrapped)

            for s in shapes:

                rv.update(
                    Shape.cast(el)
                    for child in s._entities(kind)
                    for el in shape_map.FindFromKey(child)
                    if not exclude.Contains(el)
                )

            return rv if level == 1 else _siblings(rv, level - 1)

        # simple query
        if isinstance(level, int):
            rv = _siblings([self], level)
        else:
            # collect all the requested levels
            rv = set()
            for lvl in level:
                exclude.Clear()
                rv |= _siblings([self], lvl)

        return Compound.makeCompound(rv)

    def __add__(self, other: Shape) -> Shape:
        """
        Fuse self and other.
        """

        return fuse(self, other)

    def __sub__(self, other: Shape) -> Shape:
        """
        Subtract other from self.
        """

        return cut(self, other)

    def __mul__(self, other: Shape) -> Shape:
        """
        Intersect self and other.
        """

        return intersect(self, other)

    def __truediv__(self, other: Shape) -> Shape:
        """
        Split self with other.
        """

        return split(self, other)

    def export(
        self: T,
        fname: str,
        tolerance: float = 0.1,
        angularTolerance: float = 0.1,
        unit: UnitLiterals = "MM",
        outputUnit: UnitLiterals | None = None,
        opt: dict[str, Any] | None = None,
    ) -> None:
        """
        Export Shape to file.
        """

        from .exporters import export  # imported here to prevent circular imports

        export(
            self,
            fname,
            tolerance=tolerance,
            angularTolerance=angularTolerance,
            unit=unit,
            outputUnit=outputUnit,
            opt=opt,
        )

    def __getstate__(self) -> tuple[BytesIO, bool]:

        data = BytesIO()

        BinTools.Write_s(self.wrapped, data)
        data.seek(0)

        return (data, self.forConstruction)

    def __setstate__(self, data: tuple[BytesIO, bool]) -> None:

        wrapped = TopoDS_Shape()

        BinTools.Read_s(wrapped, data[0])

        self.wrapped = wrapped
        self.forConstruction = data[1]

    def replace(self, old: Shape, *new: Shape) -> Self:
        """
        Replace old subshape with new subshapes.
        """

        tools: list[Shape] = []

        for el in new:
            if isinstance(el, Compound):
                tools.extend(el)
            else:
                tools.append(el)

        bldr = BRepTools_ReShape()
        bldr.Replace(old.wrapped, compound(tools).wrapped)

        rv = bldr.Apply(self.wrapped)

        return self.__class__(rv)

    def remove(self, *subshape: Shape) -> Self:
        """
        Remove subshapes.
        """

        bldr = BRepTools_ReShape()

        for el in subshape:
            bldr.Remove(el.wrapped)

        rv = bldr.Apply(self.wrapped)

        return self.__class__(rv)

    def toLocs(self) -> list[Location]:
        """
        Convert self to a list of locations.
        """

        rv: list[Location] = []
        t = self.ShapeType()

        if t == "Compound":
            for el in self:
                rv.extend(el.toLocs())
        elif t == "Face":
            u0, u1, v0, v1 = tcast(Face, self).uvBounds()
            rv.append(tcast(Face, self).locationAt((u1 + u0) / 2, (v1 + v0) / 2))
        elif t == "Edge":
            u0, u1 = tcast(Edge, self).bounds()
            rv.append(tcast(Edge, self).locationAt((u1 + u0) / 2, mode="parameter"))
        else:
            rv.append(Location(self.Center()))

        return rv

    def filter(self, f: Callable[[Shape], bool]) -> Compound:

        return compound(*filter(f, self))

    def sort(self, key: Callable[[Shape], Any]) -> Compound:

        return compound(*sorted(self, key=key))

    def __getitem__(self, item: int | slice) -> Shape:

        if isinstance(item, slice):
            return compound(list(self)[item])
        else:
            return list(self)[item]

    def size(self) -> int:
        """
        Simple size implementation.
        """

        return len(list(self))

    def reverse(self) -> Shape:
        """
        Return a copy of self with reversed orientation.
        """

        return self.cast(self.wrapped.Reversed())

    def __and__(self, other: Shape) -> Compound:
        """
        Set intersection for combining selection results.
        """

        LHS = set(self) if isinstance(self, Compound) else {self}
        RHS = set(other) if isinstance(other, Compound) else {other}

        return compound(*(LHS & RHS))

    def __or__(self, other: Shape) -> Compound:
        """
        Set sum for combining selection results.
        """

        LHS = set(self) if isinstance(self, Compound) else {self}
        RHS = set(other) if isinstance(other, Compound) else {other}

        return compound(*(LHS | RHS))

    def __mod__(self, other: Shape) -> Compound:
        """
        Set difference for combining selection results.
        """

        LHS = set(self) if isinstance(self, Compound) else {self}
        RHS = set(other) if isinstance(other, Compound) else {other}

        return compound(*(LHS - RHS))

    def unpack(self, recursive: bool = True) -> list[Shape]:
        """
        If self is a compound, return a (recursively by default) unpacked list of shapes. 
        Otherwise return a list with self.
        """

        rv: list[Shape] = []

        if self.ShapeType() == "Compound":
            tmp = ShapeExtend_Explorer().SeqFromCompound(self.wrapped, recursive)
            rv.extend(Shape.cast(el) for el in tmp)
        else:
            rv.append(self)

        return rv


class ShapeProtocol(Protocol):
    @property
    def wrapped(self) -> TopoDS_Shape:
        ...

    def __init__(self, wrapped: TopoDS_Shape) -> None:
        ...

    def Faces(self) -> list[Face]:
        ...

    def geomType(self) -> Geoms:
        ...


class Vertex(Shape):
    """
    A Single Point in Space
    """

    wrapped: TopoDS_Vertex

    def __init__(self, obj: TopoDS_Shape, forConstruction: bool = False) -> None:
        """
        Create a vertex
        """
        super(Vertex, self).__init__(obj)

        self.forConstruction = forConstruction
        self.X, self.Y, self.Z = self.toTuple()

    def toTuple(self) -> tuple[float, float, float]:

        geom_point = BRep_Tool.Pnt_s(self.wrapped)
        return (geom_point.X(), geom_point.Y(), geom_point.Z())

    def Center(self) -> Vector:
        """
        The center of a vertex is itself!
        """
        return Vector(self.toTuple())

    @classmethod
    def makeVertex(cls, x: float, y: float, z: float) -> Vertex:

        return cls(BRepBuilderAPI_MakeVertex(gp_Pnt(x, y, z)).Vertex())


ParamMode = Literal["length", "parameter"]
FrameMode = Literal["frenet", "corrected"]


class Mixin1DProtocol(ShapeProtocol, Protocol):
    def _approxCurve(self) -> Geom_BSplineCurve:
        ...

    def _curve(self) -> Geom_Curve:
        ...

    def _geomAdaptor(self) -> BRepAdaptor_Curve | BRepAdaptor_CompCurve:
        ...

    def _curve_and_param(
        self, d: float, mode: ParamMode
    ) -> tuple[BRepAdaptor_Curve | BRepAdaptor_CompCurve, float]:
        ...

    def bounds(self) -> tuple[float, float]:
        ...

    def paramAt(self, d: float) -> float:
        ...

    def positionAt(self, d: float, mode: ParamMode = "length",) -> Vector:
        ...

    def locationAt(
        self,
        d: float,
        mode: ParamMode = "length",
        frame: FrameMode = "frenet",
        planar: bool = False,
    ) -> Location:
        ...

    def curvatureAt(
        self, d: float, mode: ParamMode = "length", resolution: float = 1e-6,
    ) -> float:
        ...

    def paramsLength(self, locations: Iterable[float]) -> list[float]:
        ...

    def startVertex(self) -> Vertex:
        ...

    def endVertex(self) -> Vertex:
        ...


T1D = TypeVar("T1D", bound=Mixin1DProtocol)


class Mixin1D(object):
    def _bounds(self: Mixin1DProtocol) -> tuple[float, float]:

        return self.bounds()

    def bounds(self: Mixin1DProtocol) -> tuple[float, float]:
        """
        Parametric bounds of the curve.
        """

        curve = self._geomAdaptor()
        return curve.FirstParameter(), curve.LastParameter()

    def startPoint(self: Mixin1DProtocol) -> Vector:
        """

        :return: a vector representing the start point of this edge

        Note, circles may have the start and end points the same
        """

        return self.startVertex().Center()

    def endPoint(self: Mixin1DProtocol) -> Vector:
        """

        :return: a vector representing the end point of this edge.

        Note, circles may have the start and end points the same
        """

        return self.endVertex().Center()

    def startVertex(self: Mixin1DProtocol) -> Vertex:
        """

        :return: a vertex representing the start point of this edge

        Note, circles may have the start and end vertex the same
        """

        v1, _ = TopoDS_Vertex(), TopoDS_Vertex()
        ShapeAnalysis.FindBounds_s(self.wrapped, v1, _)

        return Vertex(v1)

    def endVertex(self: Mixin1DProtocol) -> Vertex:
        """

        :return: a vertex representing the end point of this edge.

        Note, circles may have the start and end vertex the same
        """

        _, v2 = TopoDS_Vertex(), TopoDS_Vertex()
        ShapeAnalysis.FindBounds_s(self.wrapped, _, v2)

        return Vertex(v2)

    def _approxCurve(self: Mixin1DProtocol) -> Geom_BSplineCurve:
        """
        Approximate curve adaptor into a real b-spline. Meant for handling of
        BRepAdaptor_CompCurve.
        """

        rv = GeomConvert_ApproxCurve(
            self._geomAdaptor(), TOLERANCE, GeomAbs_C2, MaxSegments=100, MaxDegree=3
        ).Curve()

        return rv

    def _curve(self: Mixin1DProtocol) -> Geom_Curve:
        """
        Return the underlying curve.
        """

        curve = self._geomAdaptor()

        if isinstance(curve, BRepAdaptor_Curve):
            rv = BRep_Tool.Curve_s(
                curve.Edge(), curve.FirstParameter(), curve.LastParameter()
            )
        else:
            rv = self._approxCurve()  # approximate the adaptor as a real curve

        return rv

    def paramAt(self: Mixin1DProtocol, d: Real | Vector) -> float:
        """
        Compute parameter value at the specified normalized distance or a point.

        :param d: normalized distance [0, 1] or a point
        :return: parameter value
        """

        curve = self._geomAdaptor()

        if isinstance(d, Vector):
            curve_ = self._curve()

            rv = GeomAPI_ProjectPointOnCurve(
                d.toPnt(), curve_, curve.FirstParameter(), curve.LastParameter(),
            ).LowerDistanceParameter()

        else:
            l = GCPnts_AbscissaPoint.Length_s(curve)
            rv = GCPnts_AbscissaPoint(curve, l * d, curve.FirstParameter()).Parameter()

        return rv

    def params(
        self: Mixin1DProtocol, pts: Iterable[Vector], tol: float = 1e-6
    ) -> list[float]:
        """
        Computes u values closest to given vectors.

        :param pts: the points to compute the parameters at.
        :return: list of u values.
        """

        us = []

        curve = self._geomAdaptor()
        curve_ = self._curve()
        umin = curve.FirstParameter()
        umax = curve.LastParameter()

        # get the first point
        it = iter(pts)
        pt = next(it)

        proj = GeomAPI_ProjectPointOnCurve(pt.toPnt(), curve_, umin, umax)

        u = proj.LowerDistanceParameter()
        us.append(u)

        for pt in it:
            proj.Perform(pt.toPnt())
            u = proj.LowerDistanceParameter()

            us.append(u)

        return us

    def paramsLength(self: Mixin1DProtocol, locations: Iterable[float]) -> list[float]:
        """
        Computes u values at given relative lengths.

        :param locations: list of distances.
        :returns: list of u values.
        """

        us = []

        curve = self._geomAdaptor()

        L = GCPnts_AbscissaPoint.Length_s(curve)

        for d in locations:
            u = GCPnts_AbscissaPoint(curve, L * d, curve.FirstParameter()).Parameter()
            us.append(u)

        return us

    def tangentAt(
        self: Mixin1DProtocol, locationParam: float = 0.5, mode: ParamMode = "length",
    ) -> Vector:
        """
        Compute tangent vector at the specified location.

        :param locationParam: distance or parameter value (default: 0.5)
        :param mode: position calculation mode (default: length)
        :return: tangent vector
        """

        curve = self._geomAdaptor()

        tmp = gp_Pnt()
        res = gp_Vec()

        if mode == "length":
            param = self.paramAt(locationParam)
        else:
            param = locationParam

        curve.D1(param, tmp, res)

        return Vector(gp_Dir(res))

    def tangents(
        self: Mixin1DProtocol, locations: Iterable[float], mode: ParamMode = "length",
    ) -> list[Vector]:
        """
        Compute tangent vectors at the specified locations.

        :param locations: list of distances or parameters.
        :param mode: position calculation mode (default: length).
        :return: list of tangent vectors
        """

        curve = self._geomAdaptor()
        params: Iterable[float]

        if mode == "length":
            params = self.paramsLength(locations)
        else:
            params = locations

        rv = []
        tmp = gp_Pnt()
        res = gp_Vec()

        for param in params:
            curve.D1(param, tmp, res)
            rv.append(Vector(gp_Dir(res)))

        return rv

    def normal(self: Mixin1DProtocol) -> Vector:
        """
        Calculate the normal Vector. Only possible for planar curves.

        :return: normal vector
        """

        curve = self._geomAdaptor()
        gtype = self.geomType()

        if gtype == "CIRCLE":
            circ = curve.Circle()
            rv = Vector(circ.Axis().Direction())
        elif gtype == "ELLIPSE":
            ell = curve.Ellipse()
            rv = Vector(ell.Axis().Direction())
        else:
            fs = BRepLib_FindSurface(self.wrapped, OnlyPlane=True)
            surf = fs.Surface()

            if isinstance(surf, Geom_Plane):
                pln = surf.Pln()
                direction = (
                    pln.Axis().Direction().Transformed(fs.Location().Transformation())
                )
                rv = Vector(direction)
            else:
                raise ValueError("Normal not defined")

        return rv

    def Center(self: Mixin1DProtocol) -> Vector:

        Properties = GProp_GProps()
        BRepGProp.LinearProperties_s(self.wrapped, Properties)

        return Vector(Properties.CentreOfMass())

    def Length(self: Mixin1DProtocol) -> float:

        return GCPnts_AbscissaPoint.Length_s(self._geomAdaptor())

    def radius(self: Mixin1DProtocol) -> float:
        """
        Calculate the radius.

        Note that when applied to a Wire, the radius is simply the radius of the first edge.

        :return: radius
        :raises ValueError: if kernel can not reduce the shape to a circular edge
        """
        geom = self._geomAdaptor()
        try:
            circ = geom.Circle()
        except (Standard_NoSuchObject, Standard_Failure) as e:
            raise ValueError("Shape could not be reduced to a circle") from e
        return circ.Radius()

    def IsClosed(self: Mixin1DProtocol) -> bool:

        return BRep_Tool.IsClosed_s(self.wrapped)

    def _curve_and_param(
        self: Mixin1DProtocol, d: float, mode: ParamMode
    ) -> tuple[BRepAdaptor_Curve | BRepAdaptor_CompCurve, float]:
        """
        Helper that reurns the curve and u value
        """

        curve = self._geomAdaptor()

        if mode == "length":
            param = self.paramAt(d)
        else:
            param = d

        return curve, param

    def positionAt(
        self: Mixin1DProtocol, d: float, mode: ParamMode = "length",
    ) -> Vector:
        """
        Generate a position along the underlying curve.

        :param d: distance or parameter value
        :param mode: position calculation mode (default: length)
        :return: A Vector on the underlying curve located at the specified d value.
        """

        curve, param = self._curve_and_param(d, mode)

        return Vector(curve.Value(param))

    def positions(
        self: Mixin1DProtocol, ds: Iterable[float], mode: ParamMode = "length",
    ) -> list[Vector]:
        """
        Generate positions along the underlying curve.

        :param ds: distance or parameter values
        :param mode: position calculation mode (default: length)
        :return: A list of Vector objects.
        """

        return [self.positionAt(d, mode) for d in ds]

    def sample(
        self: Mixin1DProtocol, n: int | float
    ) -> tuple[list[Vector], list[float]]:
        """
        Sample a curve based on a number of points or deflection.

        :param n: Number of positions or deflection
        :return: A list of Vectors and a list of parameters.
        """

        gcpnts: GCPnts_QuasiUniformAbscissa | GCPnts_QuasiUniformDeflection

        if isinstance(n, int):
            crv = self._geomAdaptor()
            gcpnts = GCPnts_QuasiUniformAbscissa(crv, n + 1 if crv.IsClosed() else n)
        else:
            crv = self._geomAdaptor()
            gcpnts = GCPnts_QuasiUniformDeflection(crv, n)

        N_pts = gcpnts.NbPoints()

        params = [
            gcpnts.Parameter(i)
            for i in range(1, N_pts if crv.IsClosed() else N_pts + 1)
        ]
        pnts = [Vector(crv.Value(p)) for p in params]

        return pnts, params

    def locationAt(
        self: Mixin1DProtocol,
        d: float,
        mode: ParamMode = "length",
        frame: FrameMode = "frenet",
        planar: bool = False,
    ) -> Location:
        """
        Generate a location along the underlying curve.

        :param d: distance or parameter value
        :param mode: position calculation mode (default: length)
        :param frame: moving frame calculation method (default: frenet)
        :param planar: planar mode
        :return: A Location object representing local coordinate system at the specified distance.
        """

        curve, param = self._curve_and_param(d, mode)

        law: GeomFill_TrihedronLaw
        if frame == "frenet":
            law = GeomFill_Frenet()
        else:
            law = GeomFill_CorrectedFrenet()

        law.SetCurve(curve)

        tangent, normal, binormal = gp_Vec(), gp_Vec(), gp_Vec()

        law.D0(param, tangent, normal, binormal)
        pnt = curve.Value(param)

        T = gp_Trsf()
        if planar:
            T.SetTransformation(
                gp_Ax3(
                    pnt,
                    gp_Dir(0, 0, 1),
                    gp_Dir(Vector(0, 0, 1).cross(Vector(tangent)).normalized().wrapped),
                ),
                gp_Ax3(),
            )
        else:
            T.SetTransformation(
                gp_Ax3(pnt, gp_Dir(tangent.XYZ()), gp_Dir(normal.XYZ())), gp_Ax3()
            )

        return Location(TopLoc_Location(T))

    def locations(
        self: Mixin1DProtocol,
        ds: Iterable[float],
        mode: ParamMode = "length",
        frame: FrameMode = "frenet",
        planar: bool = False,
    ) -> list[Location]:
        """
        Generate locations along the curve.

        :param ds: distance or parameter values
        :param mode: position calculation mode (default: length)
        :param frame: moving frame calculation method (default: frenet)
        :param planar: planar mode
        :return: A list of Location objects representing local coordinate systems at the specified distances.
        """

        return [self.locationAt(d, mode, frame, planar) for d in ds]

    def project(
        self: T1D, face: Face, d: VectorLike, closest: bool = True
    ) -> T1D | list[T1D]:
        """
        Project onto a face along the specified direction.
        """

        # select the closest projection if requested
        rv: T1D | list[T1D]

        bldr = BRepProj_Projection(self.wrapped, face.wrapped, Vector(d).toDir())
        shapes = Compound(bldr.Shape())

        if closest:

            dist_calc = BRepExtrema_DistShapeShape()
            dist_calc.LoadS1(self.wrapped)

            min_dist = inf

            for el in shapes:
                dist_calc.LoadS2(el.wrapped)
                dist_calc.Perform()
                dist = dist_calc.Value()

                if dist < min_dist:
                    min_dist = dist
                    rv = tcast(T1D, el)

        else:
            rv = [tcast(T1D, el) for el in shapes]

        return rv

    def curvatureAt(
        self: Mixin1DProtocol,
        d: float,
        mode: ParamMode = "length",
        resolution: float = 1e-6,
    ) -> float:
        """
        Calculate mean curvature along the underlying curve.

        :param d: distance or parameter value
        :param mode: position calculation mode (default: length)
        :param resolution: resolution of the calculation (default: 1e-6)
        :return: mean curvature value at the specified d value.
        """

        curve, param = self._curve_and_param(d, mode)

        props = LProp_CLProps3d(curve, param, 2, resolution)

        return props.Curvature()

    def curvatures(
        self: Mixin1DProtocol,
        ds: Iterable[float],
        mode: ParamMode = "length",
        resolution: float = 1e-6,
    ) -> list[float]:
        """
        Calculate mean curvatures along the underlying curve.

        :param ds: distance or parameter values
        :param mode: position calculation mode (default: length)
        :param resolution: resolution of the calculation (default: 1e-6)
        :return: mean curvature value at the specified d value.
        """

        return [self.curvatureAt(d, mode, resolution) for d in ds]


class Edge(Shape, Mixin1D):
    """
    A trimmed curve that represents the border of a face
    """

    wrapped: TopoDS_Edge

    def _geomAdaptor(self) -> BRepAdaptor_Curve:
        """
        Return the underlying geometry
        """

        return BRepAdaptor_Curve(self.wrapped)

    def close(self) -> Edge | Wire:
        """
        Close an Edge
        """
        rv: Wire | Edge

        if not self.IsClosed():
            rv = Wire.assembleEdges((self,)).close()
        else:
            rv = self

        return rv

    def arcCenter(self) -> Vector:
        """
        Center of an underlying circle or ellipse geometry.
        """

        g = self.geomType()
        a = self._geomAdaptor()

        if g == "CIRCLE":
            rv = Vector(a.Circle().Position().Location())
        elif g == "ELLIPSE":
            rv = Vector(a.Ellipse().Position().Location())
        else:
            raise ValueError(f"{g} has no arc center")

        return rv

    def trim(self, u0: Real, u1: Real) -> Edge:
        """
        Trim the edge in the parametric space to (u0, u1).

        NB: this operation is done on the base geometry.
        """

        bldr = BRepBuilderAPI_MakeEdge(self._geomAdaptor().Curve().Curve(), u0, u1)

        return self.__class__(bldr.Shape())

    def hasPCurve(self, f: Face) -> bool:
        """
        Check if self has a pcurve defined on f.
        """

        return ShapeAnalysis_Edge().HasPCurve(self.wrapped, f.wrapped)

    @classmethod
    def makeCircle(
        cls,
        radius: float,
        pnt: VectorLike = Vector(0, 0, 0),
        dir: VectorLike = Vector(0, 0, 1),
        angle1: float = 360.0,
        angle2: float = 360,
        orientation: bool = True,
    ) -> Edge:
        pnt = Vector(pnt)
        dir = Vector(dir)

        circle_gp = gp_Circ(gp_Ax2(pnt.toPnt(), dir.toDir()), radius)

        if angle1 == angle2:  # full circle case
            return cls(BRepBuilderAPI_MakeEdge(circle_gp).Edge())
        else:  # arc case
            circle_geom = GC_MakeArcOfCircle(
                circle_gp, radians(angle1), radians(angle2), orientation
            ).Value()
            return cls(BRepBuilderAPI_MakeEdge(circle_geom).Edge())

    @classmethod
    def makeEllipse(
        cls,
        x_radius: float,
        y_radius: float,
        pnt: VectorLike = Vector(0, 0, 0),
        dir: VectorLike = Vector(0, 0, 1),
        xdir: VectorLike = Vector(1, 0, 0),
        angle1: float = 360.0,
        angle2: float = 360.0,
        sense: Literal[-1, 1] = 1,
    ) -> Edge:
        """
        Makes an Ellipse centered at the provided point, having normal in the provided direction.

        :param cls:
        :param x_radius: x radius of the ellipse (along the x-axis of plane the ellipse should lie in)
        :param y_radius: y radius of the ellipse (along the y-axis of plane the ellipse should lie in)
        :param pnt: vector representing the center of the ellipse
        :param dir: vector representing the direction of the plane the ellipse should lie in
        :param angle1: start angle of arc
        :param angle2: end angle of arc (angle2 == angle1 return closed ellipse = default)
        :param sense: clockwise (-1) or counter clockwise (1)
        :return: an Edge
        """

        pnt_p = Vector(pnt).toPnt()
        dir_d = Vector(dir).toDir()
        xdir_d = Vector(xdir).toDir()

        ax1 = gp_Ax1(pnt_p, dir_d)
        ax2 = gp_Ax2(pnt_p, dir_d, xdir_d)

        if y_radius > x_radius:
            # swap x and y radius and rotate by 90° afterwards to create an ellipse with x_radius < y_radius
            correction_angle = radians(90.0)
            ellipse_gp = gp_Elips(ax2, y_radius, x_radius).Rotated(
                ax1, correction_angle
            )
        else:
            correction_angle = 0.0
            ellipse_gp = gp_Elips(ax2, x_radius, y_radius)

        if angle1 == angle2:  # full ellipse case
            ellipse = cls(BRepBuilderAPI_MakeEdge(ellipse_gp).Edge())
        else:  # arc case
            # take correction_angle into account
            ellipse_geom = GC_MakeArcOfEllipse(
                ellipse_gp,
                radians(angle1) - correction_angle,
                radians(angle2) - correction_angle,
                sense == 1,
            ).Value()
            ellipse = cls(BRepBuilderAPI_MakeEdge(ellipse_geom).Edge())

        return ellipse

    @classmethod
    def makeSpline(
        cls,
        listOfVector: list[Vector],
        tangents: Sequence[Vector] | None = None,
        periodic: bool = False,
        parameters: Sequence[float] | None = None,
        scale: bool = True,
        tol: float = 1e-6,
    ) -> Edge:
        """
        Interpolate a spline through the provided points.

        :param listOfVector: a list of Vectors that represent the points
        :param tangents: tuple of Vectors specifying start and finish tangent
        :param periodic: creation of periodic curves
        :param parameters: the value of the parameter at each interpolation point. (The interpolated
          curve is represented as a vector-valued function of a scalar parameter.) If periodic ==
          True, then len(parameters) must be len(intepolation points) + 1, otherwise len(parameters)
          must be equal to len(interpolation points).
        :param scale: whether to scale the specified tangent vectors before interpolating. Each
          tangent is scaled, so it's length is equal to the derivative of the Lagrange interpolated
          curve. I.e., set this to True, if you want to use only the direction of the tangent
          vectors specified by ``tangents``, but not their magnitude.
        :param tol: tolerance of the algorithm (consult OCC documentation). Used to check that the
          specified points are not too close to each other, and that tangent vectors are not too
          short. (In either case interpolation may fail.)
        :return: an Edge
        """
        pnts = TColgp_HArray1OfPnt(1, len(listOfVector))
        for ix, v in enumerate(listOfVector):
            pnts.SetValue(ix + 1, v.toPnt())

        if parameters is None:
            spline_builder = GeomAPI_Interpolate(pnts, periodic, tol)
        else:
            if len(parameters) != (len(listOfVector) + periodic):
                raise ValueError(
                    "There must be one parameter for each interpolation point "
                    "(plus one if periodic), or none specified. Parameter count: "
                    f"{len(parameters)}, point count: {len(listOfVector)}"
                )
            parameters_array = TColStd_HArray1OfReal(1, len(parameters))
            for p_index, p_value in enumerate(parameters):
                parameters_array.SetValue(p_index + 1, p_value)

            spline_builder = GeomAPI_Interpolate(pnts, parameters_array, periodic, tol)

        if tangents:
            if len(tangents) == 2 and len(listOfVector) != 2:
                # Specify only initial and final tangent:
                t1, t2 = tangents
                spline_builder.Load(t1.wrapped, t2.wrapped, scale)
            else:
                if len(tangents) != len(listOfVector):
                    raise ValueError(
                        f"There must be one tangent for each interpolation point, "
                        f"or just two end point tangents. Tangent count: "
                        f"{len(tangents)}, point count: {len(listOfVector)}"
                    )

                # Specify a tangent for each interpolation point:
                tangents_array = TColgp_Array1OfVec(1, len(tangents))
                tangent_enabled_array = TColStd_HArray1OfBoolean(1, len(tangents))
                for t_index, t_value in enumerate(tangents):
                    tangent_enabled_array.SetValue(t_index + 1, t_value is not None)
                    tangent_vec = t_value if t_value is not None else Vector()
                    tangents_array.SetValue(t_index + 1, tangent_vec.wrapped)

                spline_builder.Load(tangents_array, tangent_enabled_array, scale)

        spline_builder.Perform()
        if not spline_builder.IsDone():
            raise ValueError("B-spline interpolation failed")

        spline_geom = spline_builder.Curve()

        return cls(BRepBuilderAPI_MakeEdge(spline_geom).Edge())

    @classmethod
    def makeSplineApprox(
        cls,
        listOfVector: list[Vector],
        tol: float = 1e-3,
        smoothing: tuple[float, float, float] | None = None,
        minDeg: int = 1,
        maxDeg: int = 6,
    ) -> Edge:
        """
        Approximate a spline through the provided points.

        :param listOfVector: a list of Vectors that represent the points
        :param tol: tolerance of the algorithm (consult OCC documentation).
        :param smoothing: optional tuple of 3 weights use for variational smoothing (default: None)
        :param minDeg: minimum spline degree. Enforced only when smothing is None (default: 1)
        :param maxDeg: maximum spline degree (default: 6)
        :return: an Edge
        """
        pnts = TColgp_HArray1OfPnt(1, len(listOfVector))
        for ix, v in enumerate(listOfVector):
            pnts.SetValue(ix + 1, v.toPnt())

        if smoothing:
            spline_builder = GeomAPI_PointsToBSpline(
                pnts, *smoothing, DegMax=maxDeg, Tol3D=tol
            )
        else:
            spline_builder = GeomAPI_PointsToBSpline(
                pnts, DegMin=minDeg, DegMax=maxDeg, Tol3D=tol
            )

        if not spline_builder.IsDone():
            raise ValueError("B-spline approximation failed")

        spline_geom = spline_builder.Curve()

        return cls(BRepBuilderAPI_MakeEdge(spline_geom).Edge())

    @classmethod
    def makeThreePointArc(cls, v1: VectorLike, v2: VectorLike, v3: VectorLike) -> Edge:
        """
        Makes a three point arc through the provided points

        :param cls:
        :param v1: start vector
        :param v2: middle vector
        :param v3: end vector
        :return: an edge object through the three points
        """
        circle_geom = GC_MakeArcOfCircle(
            Vector(v1).toPnt(), Vector(v2).toPnt(), Vector(v3).toPnt()
        ).Value()

        return cls(BRepBuilderAPI_MakeEdge(circle_geom).Edge())

    @classmethod
    def makeTangentArc(cls, v1: VectorLike, v2: VectorLike, v3: VectorLike) -> Edge:
        """
        Makes a tangent arc from point v1, in the direction of v2 and ends at v3.

        :param cls:
        :param v1: start vector
        :param v2: tangent vector
        :param v3: end vector
        :return: an edge
        """
        circle_geom = GC_MakeArcOfCircle(
            Vector(v1).toPnt(), Vector(v2).wrapped, Vector(v3).toPnt()
        ).Value()

        return cls(BRepBuilderAPI_MakeEdge(circle_geom).Edge())

    @classmethod
    def makeLine(cls, v1: VectorLike, v2: VectorLike) -> Edge:
        """
        Create a line between two points

        :param v1: Vector that represents the first point
        :param v2: Vector that represents the second point
        :return: A linear edge between the two provided points
        """
        return cls(
            BRepBuilderAPI_MakeEdge(Vector(v1).toPnt(), Vector(v2).toPnt()).Edge()
        )

    @classmethod
    def makeBezier(cls, points: list[Vector]) -> Edge:
        """
        Create a cubic Bézier Curve from the points.

        :param points: a list of Vectors that represent the points.
            The edge will pass through the first and the last point,
            and the inner points are Bézier control points.
        :return: An edge
        """

        # Convert to a TColgp_Array1OfPnt
        arr = TColgp_Array1OfPnt(1, len(points))
        for i, v in enumerate(points):
            arr.SetValue(i + 1, Vector(v).toPnt())

        bez = Geom_BezierCurve(arr)

        return cls(BRepBuilderAPI_MakeEdge(bez).Edge())


class Wire(Shape, Mixin1D):
    """
    A series of connected, ordered Edges, that typically bounds a Face
    """

    wrapped: TopoDS_Wire

    def _nbEdges(self) -> int:
        """
        Number of edges.
        """

        sa = ShapeAnalysis_Wire()
        sa.Load(self.wrapped)

        return sa.NbEdges()

    def _geomAdaptor(self) -> BRepAdaptor_Curve | BRepAdaptor_CompCurve:
        """
        Return the underlying geometry.
        """

        rv: BRepAdaptor_Curve | BRepAdaptor_CompCurve

        if self._nbEdges() == 1:
            rv = self.Edges()[-1]._geomAdaptor()
        else:
            rv = BRepAdaptor_CompCurve(self.wrapped)

        return rv

    def close(self) -> Wire:
        """
        Close a Wire
        """

        if not self.IsClosed():
            e = Edge.makeLine(self.endPoint(), self.startPoint())
            rv = Wire.combine((self, e))[0]
        else:
            rv = self

        return rv

    @classmethod
    def combine(
        cls, listOfWires: Iterable[Wire | Edge], tol: float = 1e-9
    ) -> list[Wire]:
        """
        Attempt to combine a list of wires and edges into a new wire.

        :param cls:
        :param listOfWires:
        :param tol: default 1e-9
        :return: list[Wire]
        """

        edges_in = TopTools_HSequenceOfShape()
        wires_out = TopTools_HSequenceOfShape()

        for e in Compound.makeCompound(listOfWires).Edges():
            edges_in.Append(e.wrapped)

        ShapeAnalysis_FreeBounds.ConnectEdgesToWires_s(edges_in, tol, False, wires_out)

        return [cls(el) for el in wires_out]

    @classmethod
    def assembleEdges(cls, listOfEdges: Iterable[Edge]) -> Wire:
        """
        Attempts to build a wire that consists of the edges in the provided list

        :param cls:
        :param listOfEdges: a list of Edge objects. The edges are not to be consecutive.
        :return: a wire with the edges assembled

        BRepBuilderAPI_MakeWire::Error() values:

        * BRepBuilderAPI_WireDone = 0
        * BRepBuilderAPI_EmptyWire = 1
        * BRepBuilderAPI_DisconnectedWire = 2
        * BRepBuilderAPI_NonManifoldWire = 3
        """
        wire_builder = BRepBuilderAPI_MakeWire()

        occ_edges_list = TopTools_ListOfShape()
        for e in listOfEdges:
            occ_edges_list.Append(e.wrapped)
        wire_builder.Add(occ_edges_list)

        wire_builder.Build()

        if not wire_builder.IsDone():
            w = (
                "BRepBuilderAPI_MakeWire::Error(): returns the construction status. BRepBuilderAPI_WireDone if the wire is built, or another value of the BRepBuilderAPI_WireError enumeration indicating why the construction failed = "
                + str(wire_builder.Error())
            )
            warnings.warn(w)

        return cls(wire_builder.Wire())

    @classmethod
    def makeCircle(cls, radius: float, center: VectorLike, normal: VectorLike) -> Wire:
        """
        Makes a Circle centered at the provided point, having normal in the provided direction

        :param radius: floating point radius of the circle, must be > 0
        :param center: vector representing the center of the circle
        :param normal: vector representing the direction of the plane the circle should lie in
        """

        circle_edge = Edge.makeCircle(radius, center, normal)
        w = cls.assembleEdges([circle_edge])
        return w

    @classmethod
    def makeEllipse(
        cls,
        x_radius: float,
        y_radius: float,
        center: VectorLike,
        normal: VectorLike,
        xDir: VectorLike,
        angle1: float = 360.0,
        angle2: float = 360.0,
        rotation_angle: float = 0.0,
        closed: bool = True,
    ) -> Wire:
        """
        Makes an Ellipse centered at the provided point, having normal in the provided direction

        :param x_radius: floating point major radius of the ellipse (x-axis), must be > 0
        :param y_radius: floating point minor radius of the ellipse (y-axis), must be > 0
        :param center: vector representing the center of the circle
        :param normal: vector representing the direction of the plane the circle should lie in
        :param angle1: start angle of arc
        :param angle2: end angle of arc
        :param rotation_angle: angle to rotate the created ellipse / arc
        """

        ellipse_edge = Edge.makeEllipse(
            x_radius, y_radius, center, normal, xDir, angle1, angle2
        )

        if angle1 != angle2 and closed:
            line = Edge.makeLine(ellipse_edge.endPoint(), ellipse_edge.startPoint())
            w = cls.assembleEdges([ellipse_edge, line])
        else:
            w = cls.assembleEdges([ellipse_edge])

        if rotation_angle != 0.0:
            w = w.rotate(center, Vector(center) + Vector(normal), rotation_angle)

        return w

    @classmethod
    def makePolygon(
        cls,
        listOfVertices: Iterable[VectorLike],
        forConstruction: bool = False,
        close: bool = False,
    ) -> Wire:
        """
        Construct a polygonal wire from points.
        """

        wire_builder = BRepBuilderAPI_MakePolygon()

        for v in listOfVertices:
            wire_builder.Add(Vector(v).toPnt())

        if close:
            wire_builder.Close()

        w = cls(wire_builder.Wire())
        w.forConstruction = forConstruction

        return w

    @classmethod
    def makeHelix(
        cls,
        pitch: float,
        height: float,
        radius: float,
        center: VectorLike = Vector(0, 0, 0),
        dir: VectorLike = Vector(0, 0, 1),
        angle: float = 360.0,
        lefthand: bool = False,
    ) -> Wire:
        """
        Make a helix with a given pitch, height and radius
        By default a cylindrical surface is used to create the helix. If
        the fourth parameter is set (the apex given in degree) a conical surface is used instead'
        """

        # 1. build underlying cylindrical/conical surface
        if angle == 360.0:
            geom_surf: Geom_Surface = Geom_CylindricalSurface(
                gp_Ax3(Vector(center).toPnt(), Vector(dir).toDir()), radius
            )
        else:
            geom_surf = Geom_ConicalSurface(
                gp_Ax3(Vector(center).toPnt(), Vector(dir).toDir()),
                radians(angle),
                radius,
            )

        # 2. construct an segment in the u,v domain
        if lefthand:
            geom_line = Geom2d_Line(gp_Pnt2d(0.0, 0.0), gp_Dir2d(-2 * pi, pitch))
        else:
            geom_line = Geom2d_Line(gp_Pnt2d(0.0, 0.0), gp_Dir2d(2 * pi, pitch))

        # 3. put it together into a wire
        n_turns = height / pitch
        u_start = geom_line.Value(0.0)
        u_stop = geom_line.Value(n_turns * sqrt((2 * pi) ** 2 + pitch ** 2))
        geom_seg = GC_MakeSegment2d(u_start, u_stop).Value()

        e = BRepBuilderAPI_MakeEdge(geom_seg, geom_surf).Edge()

        # 4. Convert to wire and fix building 3d geom from 2d geom
        w = BRepBuilderAPI_MakeWire(e).Wire()
        BRepLib.BuildCurves3d_s(w, 1e-6, MaxSegment=2000)  # NB: preliminary values

        return cls(w)

    def stitch(self, other: Wire) -> Wire:
        """Attempt to stitch wires"""

        wire_builder = BRepBuilderAPI_MakeWire()
        wire_builder.Add(TopoDS.Wire(self.wrapped))
        wire_builder.Add(TopoDS.Wire(other.wrapped))
        wire_builder.Build()

        return self.__class__(wire_builder.Wire())

    def offset2D(
        self, d: float, kind: Literal["arc", "intersection", "tangent"] = "arc"
    ) -> list[Wire]:
        """Offsets a planar wire"""

        kind_dict = {
            "arc": GeomAbs_JoinType.GeomAbs_Arc,
            "intersection": GeomAbs_JoinType.GeomAbs_Intersection,
            "tangent": GeomAbs_JoinType.GeomAbs_Tangent,
        }

        offset = BRepOffsetAPI_MakeOffset()
        offset.Init(kind_dict[kind])
        offset.AddWire(self.wrapped)
        offset.Perform(d)

        obj = downcast(offset.Shape())

        if isinstance(obj, TopoDS_Compound):
            rv = [self.__class__(el.wrapped) for el in Compound(obj)]
        else:
            rv = [self.__class__(obj)]

        return rv

    def fillet2D(self, radius: float, vertices: Iterable[Vertex]) -> Wire:
        """
        Apply 2D fillet to a wire
        """

        f = Face.makeFromWires(self)

        return f.fillet2D(radius, vertices).outerWire()

    def chamfer2D(self, d: float, vertices: Iterable[Vertex]) -> Wire:
        """
        Apply 2D chamfer to a wire
        """

        f = Face.makeFromWires(self)

        return f.chamfer2D(d, vertices).outerWire()

    def fillet(self, radius: float, vertices: Iterable[Vertex] | None = None) -> Wire:
        """
        Apply 2D or 3D fillet to a wire

        :param radius: the radius of the fillet, must be > zero
        :param vertices: the vertices to delete (where the fillet will be applied).  By default
          all vertices are deleted except ends of open wires.
        :return: A wire with filleted corners
        """

        edges = list(self)
        all_vertices = self.Vertices()
        n_edges = len(edges)
        n_vertices = len(all_vertices)

        newEdges = []
        currentEdge = edges[0]

        verticesSet = set(vertices) if vertices else set()

        for i in range(n_edges):
            if i == n_edges - 1 and not self.IsClosed():
                break
            nextEdge = edges[(i + 1) % n_edges]

            # Create a plane that is spanned by currentEdge and nextEdge
            currentDir = currentEdge.tangentAt(1)
            nextDir = nextEdge.tangentAt(0)
            normalDir = currentDir.cross(nextDir)

            # Check conditions for skipping fillet:
            #  1. The edges are parallel
            #  2. The vertex is not in the vertices white list
            if normalDir.Length == 0 or (
                all_vertices[(i + 1) % n_vertices] not in verticesSet
                and bool(verticesSet)
            ):
                newEdges.append(currentEdge)
                currentEdge = nextEdge
                continue

            # Prepare for using ChFi2d_FilletAPI
            pointInPlane = currentEdge.Center().toPnt()
            cornerPlane = gp_Pln(pointInPlane, normalDir.toDir())

            filletMaker = ChFi2d_FilletAPI(
                currentEdge.wrapped, nextEdge.wrapped, cornerPlane
            )

            ok = filletMaker.Perform(radius)
            if not ok:
                raise ValueError(f"Failed fillet at vertex {i+1}!")

            # Get the result of the fillet operation
            thePoint = next(iter(nextEdge)).Center().toPnt()
            res_arc = filletMaker.Result(
                thePoint, currentEdge.wrapped, nextEdge.wrapped
            )

            newEdges.append(currentEdge)
            newEdges.append(Edge(res_arc))

            currentEdge = nextEdge

        # Add the last edge unless we are closed, since then
        # currentEdge is the first edge, which was already added
        # (and clipped)
        if not self.IsClosed():
            newEdges.append(currentEdge)

        return Wire.assembleEdges(newEdges)

    def Vertices(self) -> list[Vertex]:
        """
        Ordered list of vertices of the wire.
        """

        rv = []

        exp = BRepTools_WireExplorer(self.wrapped)
        rv.append(Vertex(exp.CurrentVertex()))

        while exp.More():
            exp.Next()
            rv.append(Vertex(exp.CurrentVertex()))

        # handle closed wires correclty
        if self.IsClosed():
            rv = rv[:-1]

        return rv

    def __iter__(self) -> Iterator[Edge]:
        """
        Iterate over edges in an ordered way.

        """

        exp = BRepTools_WireExplorer(self.wrapped)

        while exp.Current():
            yield Edge(exp.Current())
            exp.Next()


class Face(Shape):
    """
    a bounded surface that represents part of the boundary of a solid
    """

    wrapped: TopoDS_Face

    def _geomAdaptor(self) -> Geom_Surface:
        """
        Return the underlying geometry
        """
        return BRep_Tool.Surface_s(self.wrapped)

    def _uvBounds(self) -> tuple[float, float, float, float]:

        return self.uvBounds()

    def uvBounds(self) -> tuple[float, float, float, float]:
        """
        Parametric bounds (u_min, u_max, v_min, v_max).
        """

        return BRepTools.UVBounds_s(self.wrapped)

    def paramAt(self, pt: VectorLike) -> tuple[float, float]:
        """
        Computes the (u,v) pair closest to a given vector.

        :returns: (u, v) tuple
        :param pt: the location to compute the normal at.
        :type pt: a vector that lies on or close to the surface.
        """
        # get the geometry
        surface = self._geomAdaptor()

        # project point on surface
        projector = GeomAPI_ProjectPointOnSurf(Vector(pt).toPnt(), surface)

        u, v = projector.LowerDistanceParameters()

        return u, v

    def params(
        self, pts: Iterable[VectorLike], tol: float = 1e-9
    ) -> tuple[list[float], list[float]]:
        """
        Computes (u,v) pairs closest to given vectors.

        :returns: list of (u, v) tuples
        :param pts: the points to compute the normals at.
        :type pts: a list of vectors that lie on the surface.
        """

        us = []
        vs = []

        # get the geometry
        surface = self._geomAdaptor()

        # construct the projector
        projector = ShapeAnalysis_Surface(surface)

        # get the first point
        it = iter(pts)
        pt = next(it)

        uv = projector.ValueOfUV(Vector(pt).toPnt(), tol)
        us.append(uv.X())
        vs.append(uv.Y())

        for pt in it:
            uv = projector.NextValueOfUV(uv, Vector(pt).toPnt(), tol)
            us.append(uv.X())
            vs.append(uv.Y())

        return us, vs

    def positionAt(self, u: Real, v: Real) -> Vector:
        """
        Computes the position vector at the desired location in the u,v parameter space.

        :returns: a vector representing the position
        :param u: the u parametric location to compute the normal at.
        :param v: the v parametric location to compute the normal at.
        """
        p = gp_Pnt()
        vn = gp_Vec()
        BRepGProp_Face(self.wrapped).Normal(u, v, p, vn)

        return Vector(p)

    def locationAt(self, u: Real, v: Real) -> Location:
        """
        Computes the location at the desired location in the u,v parameter space.

        :returns: a location
        :param u: the u parametric location to compute the normal at.
        :param v: the v parametric location to compute the normal at.
        """
        p = gp_Pnt()
        du = gp_Vec()
        dv = gp_Vec()

        ga = self._geomAdaptor()
        ga.D1(u, v, p, du, dv)

        return Location(Plane(Vector(p), Vector(du), Vector(du).cross(Vector(dv))))

    def positions(self, uvs: Iterable[tuple[Real, Real]]) -> list[Vector]:
        """
        Computes position vectors at the desired locations in the u,v parameter space.

        :returns: list of vectors corresponding to the requested u,v positions
        :param uvs: iterable of u,v pairs.
        """
        p = gp_Pnt()
        vn = gp_Vec()
        rv = []

        for u, v in uvs:
            BRepGProp_Face(self.wrapped).Normal(u, v, p, vn)
            rv.append(Vector(p))

        return rv

    @multimethod
    def normalAt(self, locationVector: VectorLike | None = None) -> Vector:
        """
        Computes the normal vector at the desired location on the face.

        :returns: a vector representing the direction
        :param locationVector: the location to compute the normal at. If none, the center of the face is used.
        :type locationVector: a vector that lies on the surface.
        """
        # get the geometry
        surface = self._geomAdaptor()

        if locationVector is None:
            u0, u1, v0, v1 = self._uvBounds()
            u = 0.5 * (u0 + u1)
            v = 0.5 * (v0 + v1)
        else:
            # project point on surface
            projector = GeomAPI_ProjectPointOnSurf(
                Vector(locationVector).toPnt(), surface
            )

            u, v = projector.LowerDistanceParameters()

        p = gp_Pnt()
        vn = gp_Vec()
        BRepGProp_Face(self.wrapped).Normal(u, v, p, vn)

        return Vector(vn).normalized()

    @multimethod
    def normalAt(self, u: Real, v: Real) -> tuple[Vector, Vector]:
        """
        Computes the normal vector at the desired location in the u,v parameter space.

        :returns: a vector representing the normal direction and the position
        :param u: the u parametric location to compute the normal at.
        :param v: the v parametric location to compute the normal at.
        """

        p = gp_Pnt()
        vn = gp_Vec()
        BRepGProp_Face(self.wrapped).Normal(u, v, p, vn)

        return Vector(vn).normalized(), Vector(p)

    def normals(
        self, us: Iterable[Real], vs: Iterable[Real]
    ) -> tuple[list[Vector], list[Vector]]:
        """
        Computes the normal vectors at the desired locations in the u,v parameter space.

        :returns: a tuple of list of vectors representing the normal directions and the positions
        :param us: the u parametric locations to compute the normal at.
        :param vs: the v parametric locations to compute the normal at.
        """

        rv_n = []
        rv_p = []

        p = gp_Pnt()
        vn = gp_Vec()
        BGP = BRepGProp_Face(self.wrapped)

        for u, v in zip(us, vs):
            BGP.Normal(u, v, p, vn)

            rv_n.append(Vector(vn).normalized())
            rv_p.append(Vector(p))

        return rv_n, rv_p

    def tangentAt(self, u: Real, v: Real) -> tuple[Vector, Vector, Vector]:
        """
        Computes tangent vectors at the desired location in the u,v parameter space.

        :returns: vectors representing the tangent directions and the position
        :param u: the u parametric location to compute at.
        :param v: the v parametric location to compute at.
        """

        p = gp_Pnt()
        du = gp_Vec()
        dv = gp_Vec()
        BRepAdaptor_Surface(self.wrapped).D1(u, v, p, du, dv)

        return Vector(du).normalized(), Vector(dv).normalized(), Vector(p)

    def Center(self) -> Vector:

        Properties = GProp_GProps()
        BRepGProp.SurfaceProperties_s(self.wrapped, Properties)

        return Vector(Properties.CentreOfMass())

    def outerWire(self) -> Wire:

        return Wire(BRepTools.OuterWire_s(self.wrapped))

    def innerWires(self) -> list[Wire]:

        outer = self.outerWire()

        return [w for w in self.Wires() if not w.isSame(outer)]

    @classmethod
    def makeNSidedSurface(
        cls,
        edges: Iterable[Edge | Wire],
        constraints: Iterable[Edge | Wire | VectorLike | gp_Pnt],
        continuity: GeomAbs_Shape = GeomAbs_C0,
        degree: int = 3,
        nbPtsOnCur: int = 15,
        nbIter: int = 2,
        anisotropy: bool = False,
        tol2d: float = 0.00001,
        tol3d: float = 0.0001,
        tolAng: float = 0.01,
        tolCurv: float = 0.1,
        maxDeg: int = 8,
        maxSegments: int = 9,
    ) -> Face:
        """
        Returns a surface enclosed by a closed polygon defined by 'edges' and 'constraints'.

        :param edges: edges
        :type edges: list of edges or wires
        :param constraints: constraints
        :type constraints: list of points or edges
        :param continuity: OCC.Core.GeomAbs continuity condition
        :param degree: >=2
        :param nbPtsOnCur: number of points on curve >= 15
        :param nbIter: number of iterations >= 2
        :param anisotropy: bool Anisotropy
        :param tol2d: 2D tolerance >0
        :param tol3d: 3D tolerance >0
        :param tolAng: angular tolerance
        :param tolCurv: tolerance for curvature >0
        :param maxDeg: highest polynomial degree >= 2
        :param maxSegments: greatest number of segments >= 2
        """

        n_sided = BRepOffsetAPI_MakeFilling(
            degree,
            nbPtsOnCur,
            nbIter,
            anisotropy,
            tol2d,
            tol3d,
            tolAng,
            tolCurv,
            maxDeg,
            maxSegments,
        )

        # outer edges
        for el in edges:
            if isinstance(el, Edge):
                n_sided.Add(el.wrapped, continuity)
            else:
                for el_edge in el.Edges():
                    n_sided.Add(el_edge.wrapped, continuity)

        # (inner) constraints
        for c in constraints:
            if isinstance(c, gp_Pnt):
                n_sided.Add(c)
            elif isinstance(c, Vector):
                n_sided.Add(c.toPnt())
            elif isinstance(c, tuple):
                n_sided.Add(Vector(c).toPnt())
            elif isinstance(c, Edge):
                n_sided.Add(c.wrapped, GeomAbs_C0, False)
            elif isinstance(c, Wire):
                for e in c.Edges():
                    n_sided.Add(e.wrapped, GeomAbs_C0, False)
            else:
                raise ValueError(f"Invalid constraint {c}")

        # build, fix and return
        n_sided.Build()

        # Fail clearly if the solver could not converge (otherwise StdFail_NotDone is issued)
        if not n_sided.IsDone():
            raise ValueError(
                "makeNSidedSurface: The filling algorithm failed to converge. "
                "Try a larger nbPtsOnCur or degree, or a looser tol3d"
            )

        face = n_sided.Shape()

        return Face(face).fix()

    @classmethod
    def makePlane(
        cls,
        length: float | None = None,
        width: float | None = None,
        basePnt: VectorLike = (0, 0, 0),
        dir: VectorLike = (0, 0, 1),
    ) -> Face:
        basePnt = Vector(basePnt)
        dir = Vector(dir)

        pln_geom = gp_Pln(basePnt.toPnt(), dir.toDir())

        if length and width:
            pln_shape = BRepBuilderAPI_MakeFace(
                pln_geom, -width * 0.5, width * 0.5, -length * 0.5, length * 0.5
            ).Face()
        else:
            pln_shape = BRepBuilderAPI_MakeFace(pln_geom).Face()

        return cls(pln_shape)

    @overload
    @classmethod
    def makeRuledSurface(cls, edgeOrWire1: Edge, edgeOrWire2: Edge) -> Face:
        ...

    @overload
    @classmethod
    def makeRuledSurface(cls, edgeOrWire1: Wire, edgeOrWire2: Wire) -> Face:
        ...

    @classmethod
    def makeRuledSurface(
        cls, edgeOrWire1: Edge | Wire, edgeOrWire2: Edge | Wire
    ) -> Face:
        """
        makeRuledSurface(Edge|Wire,Edge|Wire) -- Make a ruled surface
        Create a ruled surface out of two edges or wires. If wires are used then
        these must have the same number of edges
        """

        if isinstance(edgeOrWire1, Wire):
            return tcast(
                Face,
                cls.cast(
                    BRepFill.Shell_s(
                        edgeOrWire1.wrapped, tcast(TopoDS_Wire, edgeOrWire2.wrapped)
                    )
                ),
            )
        else:
            return tcast(
                Face,
                cls.cast(
                    BRepFill.Face_s(
                        edgeOrWire1.wrapped, tcast(TopoDS_Edge, edgeOrWire2.wrapped)
                    )
                ),
            )

    @classmethod
    def makeFromWires(cls, outerWire: Wire, innerWires: list[Wire] = []) -> Face:
        """
        Makes a planar face from one or more wires
        """

        if innerWires and not outerWire.IsClosed():
            raise ValueError("Cannot build face(s): outer wire is not closed")

        # check if wires are coplanar
        ws = Compound.makeCompound([outerWire] + innerWires)
        if not BRepLib_FindSurface(ws.wrapped, OnlyPlane=True).Found():
            raise ValueError("Cannot build face(s): wires not planar")

        # fix outer wire
        sf_s = ShapeFix_Shape(outerWire.wrapped)
        sf_s.Perform()
        wo = TopoDS.Wire(sf_s.Shape())

        face_builder = BRepBuilderAPI_MakeFace(wo, True)

        for w in innerWires:
            if not w.IsClosed():
                raise ValueError("Cannot build face(s): inner wire is not closed")
            face_builder.Add(w.wrapped)

        face_builder.Build()

        if not face_builder.IsDone():
            raise ValueError(f"Cannot build face(s): {face_builder.Error()}")

        face = face_builder.Face()

        sf_f = ShapeFix_Face(face)
        sf_f.FixOrientation()
        sf_f.Perform()

        return cls(sf_f.Result())

    @classmethod
    def makeSplineApprox(
        cls,
        points: list[list[Vector]],
        tol: float = 1e-2,
        smoothing: tuple[float, float, float] | None = None,
        minDeg: int = 1,
        maxDeg: int = 3,
    ) -> Face:
        """
        Approximate a spline surface through the provided points.

        :param points: a 2D list of Vectors that represent the points
        :param tol: tolerance of the algorithm (consult OCC documentation).
        :param smoothing: optional tuple of 3 weights use for variational smoothing (default: None)
        :param minDeg: minimum spline degree. Enforced only when smothing is None (default: 1)
        :param maxDeg: maximum spline degree (default: 6)
        """
        points_ = TColgp_HArray2OfPnt(1, len(points), 1, len(points[0]))

        for i, vi in enumerate(points):
            for j, v in enumerate(vi):
                points_.SetValue(i + 1, j + 1, v.toPnt())

        if smoothing:
            spline_builder = GeomAPI_PointsToBSplineSurface(
                points_, *smoothing, DegMax=maxDeg, Tol3D=tol
            )
        else:
            spline_builder = GeomAPI_PointsToBSplineSurface(
                points_, DegMin=minDeg, DegMax=maxDeg, Tol3D=tol
            )

        if not spline_builder.IsDone():
            raise ValueError("B-spline approximation failed")

        spline_geom = spline_builder.Surface()

        return cls(BRepBuilderAPI_MakeFace(spline_geom, Precision.Confusion_s()).Face())

    def fillet2D(self, radius: float, vertices: Iterable[Vertex]) -> Face:
        """
        Apply 2D fillet to a face
        """

        fillet_builder = BRepFilletAPI_MakeFillet2d(self.wrapped)

        for v in vertices:
            fillet_builder.AddFillet(v.wrapped, radius)

        fillet_builder.Build()

        return self.__class__(fillet_builder.Shape())

    def chamfer2D(self, d: float, vertices: Iterable[Vertex]) -> Face:
        """
        Apply 2D chamfer to a face
        """

        chamfer_builder = BRepFilletAPI_MakeFillet2d(self.wrapped)
        edge_map = self._entitiesFrom("Vertex", "Edge")

        for v in vertices:
            edges = edge_map[v]
            if len(edges) < 2:
                raise ValueError("Cannot chamfer at this location")

            e1, e2 = edges

            chamfer_builder.AddChamfer(
                tcast(TopoDS_Edge, e1.wrapped), tcast(TopoDS_Edge, e2.wrapped), d, d
            )

        chamfer_builder.Build()

        return self.__class__(chamfer_builder.Shape()).fix()

    def toPln(self) -> gp_Pln:
        """
        Convert this face to a gp_Pln.

        Note the Location of the resulting plane may not equal the center of this face,
        however the resulting plane will still contain the center of this face.
        """

        adaptor = BRepAdaptor_Surface(self.wrapped)
        return adaptor.Plane()

    def thicken(self, thickness: float) -> Solid:
        """
        Return a thickened face
        """

        builder = BRepOffset_MakeOffset()

        builder.Initialize(
            self.wrapped,
            thickness,
            1.0e-6,
            BRepOffset_Mode.BRepOffset_Skin,
            False,
            False,
            GeomAbs_Intersection,
            True,
        )  # The last True is important to make a solid

        builder.MakeOffsetShape()

        return Solid(builder.Shape())

    @classmethod
    def constructOn(cls, f: Face, outer: Wire, *inner: Wire) -> Face:

        return f.trim(outer, *inner)

    def project(self, other: Face, d: VectorLike) -> Face:

        outer_p = tcast(Wire, self.outerWire().project(other, d))
        inner_p = (tcast(Wire, w.project(other, d)) for w in self.innerWires())

        return self.constructOn(other, outer_p, *inner_p)

    def toArcs(self, tolerance: float = 1e-3) -> Face:
        """
        Approximate planar face with arcs and straight line segments.

        :param tolerance: Approximation tolerance.
        """

        return self.__class__(BRepAlgo.ConvertFace_s(self.wrapped, tolerance))

    @multimethod
    def trim(self, u0: Real, u1: Real, v0: Real, v1: Real, tol: Real = 1e-6) -> Self:
        """
        Trim the face in the (u,v) space to (u0, u1)x(v1, v2).

        NB: this operation is done on the base geometry.
        """

        bldr = BRepBuilderAPI_MakeFace(self._geomAdaptor(), u0, u1, v0, v1, tol)

        return self.__class__(bldr.Shape())

    @multimethod
    def trim(
        self,
        pt1: tuple[Real, Real],
        pt2: tuple[Real, Real],
        pt3: tuple[Real, Real],
        *pts: tuple[Real, Real],
    ) -> Face:
        """
        Trim the face using a polyline defined in the (u,v) space.
        """

        segs_uv = []
        geom = self._geomAdaptor()

        # build (u,v) segments
        for el1, el2 in zip((pt1, pt2, pt3, *pts), (pt2, pt3, *pts, pt1)):
            segs_uv.append(GC_MakeSegment2d(gp_Pnt2d(*el1), gp_Pnt2d(*el2)).Value())

        # convert to edges
        edges = []

        for seg in segs_uv:
            edges.append(BRepBuilderAPI_MakeEdge(seg, geom).Edge())

        # convert to a wire
        builder = BRepBuilderAPI_MakeWire()

        tmp = TopTools_ListOfShape()
        for edge in edges:
            tmp.Append(edge)

        builder.Add(tmp)

        w = builder.Wire()
        BRepLib.BuildCurves3d_s(w)

        # construct the final trimmed face
        return self.constructOn(self, Wire(w))

    @multimethod
    def trim(self, outer: Wire, *inner: Wire) -> Self:
        """
        Trim using wires. The provided wires need to have a pcurve on self.
        """

        bldr = BRepBuilderAPI_MakeFace(self._geomAdaptor(), outer.wrapped)

        for w in inner:
            bldr.Add(TopoDS.Wire(w.wrapped))

        return self.__class__(bldr.Face()).fix()

    def isoline(self, param: Real, direction: Literal["u", "v"] = "v") -> Edge:
        """
        Construct an isoline.
        """

        u1, u2, v1, v2 = self._uvBounds()

        if direction == "u":
            iso = GeomAbs_IsoType.GeomAbs_IsoU
            p1, p2 = v1, v2
        else:
            iso = GeomAbs_IsoType.GeomAbs_IsoV
            p1, p2 = u1, u2

        adaptor = Adaptor3d_IsoCurve(
            GeomAdaptor_Surface(self._geomAdaptor()), iso, param
        )

        return Edge(_adaptor_curve_to_edge(adaptor, p1, p2))

    def isolines(
        self, params: Iterable[Real], direction: Literal["u", "v"] = "v"
    ) -> list[Edge]:
        """
        Construct multiple isolines.
        """

        return [self.isoline(p, direction) for p in params]

    def extend(
        self,
        d: float,
        umin: bool = True,
        umax: bool = True,
        vmin: bool = True,
        vmax: bool = True,
    ) -> Face:
        """
        Extend a face. Does not work well in periodic directions.

        :param d: length of the extension.
        :param umin: extend along the umin isoline.
        :param umax: extend along the umax isoline.
        :param vmin: extend along the vmin isoline.
        :param vmax: extend along the vmax isoline.
        """

        # convert to NURBS if needed
        tmp = self.toNURBS() if self.geomType() != "BSPLINE" else self

        rv = TopoDS_Face()
        BRepLib.ExtendFace_s(tmp.wrapped, d, umin, umax, vmin, vmax, rv)

        return self.__class__(rv)

    def addHole(self, *inner: Wire | Edge) -> Self:
        """
        Add one or more holes.
        """

        bldr = BRepBuilderAPI_MakeFace(self.wrapped)

        for w in inner:
            bldr.Add(TopoDS.Wire(w.wrapped if isinstance(w, Wire) else wire(w).wrapped))

        return self.__class__(bldr.Face()).fix()


class Shell(Shape):
    """
    the outer boundary of a surface
    """

    wrapped: TopoDS_Shell

    @classmethod
    def makeShell(cls, listOfFaces: Iterable[Face]) -> Shell:
        """
        Makes a shell from faces.
        """

        shell_builder = BRepBuilderAPI_Sewing()

        for face in listOfFaces:
            shell_builder.Add(face.wrapped)

        shell_builder.Perform()
        s = shell_builder.SewedShape()

        return cls(s)


TS = TypeVar("TS", bound=ShapeProtocol)


class Mixin3D(object):
    def fillet(self: Any, radius: float, edgeList: Shape | Iterable[Edge]) -> Any:
        """
        Fillets the specified edges of this solid.

        :param radius: float > 0, the radius of the fillet
        :param edgeList:  a list of Edge objects or a Shape containing edges, which must belong to this solid
        :return: Filleted solid
        """
        nativeEdges = [e.wrapped for e in _get_edge_list(edgeList)]

        fillet_builder = BRepFilletAPI_MakeFillet(self.wrapped)

        for e in nativeEdges:
            fillet_builder.Add(radius, e)

        return self.__class__(fillet_builder.Shape())

    def chamfer(
        self: Any,
        length: float,
        length2: float | None,
        edgeList: Shape | Iterable[Edge],
    ) -> Any:
        """
        Chamfers the specified edges of this solid.

        :param length: length > 0, the length (length) of the chamfer
        :param length2: length2 > 0, optional parameter for asymmetrical chamfer. Should be `None` if not required.
        :param edgeList:  a list of Edge objects or a Shape containing edges, which must belong to this solid
        :return: Chamfered solid
        """
        nativeEdges = [e.wrapped for e in _get_edge_list(edgeList)]

        # make a edge --> faces mapping
        edge_face_map = TopTools_IndexedDataMapOfShapeListOfShape()
        TopExp.MapShapesAndAncestors_s(
            self.wrapped, ta.TopAbs_EDGE, ta.TopAbs_FACE, edge_face_map
        )

        # note: we prefer 'length' word to 'radius' as opposed to FreeCAD's API
        chamfer_builder = BRepFilletAPI_MakeChamfer(self.wrapped)

        if length2:
            d1 = length
            d2 = length2
        else:
            d1 = length
            d2 = length

        for e in nativeEdges:
            face = edge_face_map.FindFromKey(e).First()
            chamfer_builder.Add(
                d1, d2, e, TopoDS.Face(face)
            )  # NB: edge_face_map return a generic TopoDS_Shape
        return self.__class__(chamfer_builder.Shape())

    def hollow(
        self: Any,
        faceList: Iterable[Face] | None,
        thickness: float,
        tolerance: float = 0.0001,
        kind: Literal["arc", "intersection"] = "arc",
    ) -> Any:
        """
        Make a hollow solid of self.

        :param faceList: List of faces to be removed, which must be part of the solid. Can
          be an empty list.
        :param thickness: Floating point thickness. Positive shells outwards, negative
          shells inwards.
        :param tolerance: Modelling tolerance of the method, default=0.0001.
        :return: A shelled solid.
        """

        kind_dict = {
            "arc": GeomAbs_JoinType.GeomAbs_Arc,
            "intersection": GeomAbs_JoinType.GeomAbs_Intersection,
        }

        occ_faces_list = TopTools_ListOfShape()
        shell_builder = BRepOffsetAPI_MakeThickSolid()

        if faceList:
            for f in faceList:
                occ_faces_list.Append(f.wrapped)

        shell_builder.MakeThickSolidByJoin(
            self.wrapped,
            occ_faces_list,
            thickness,
            tolerance,
            Intersection=True,
            Join=kind_dict[kind],
        )
        shell_builder.Build()

        if faceList:
            rv = self.__class__(shell_builder.Shape())

        else:  # if no faces provided a watertight solid will be constructed
            s1 = self.__class__(shell_builder.Shape()).Shells()[0].wrapped
            s2 = self.Shells()[0].wrapped

            # s1 can be outer or inner shell depending on the thickness sign
            if thickness > 0:
                sol = BRepBuilderAPI_MakeSolid(s1, s2)
            else:
                sol = BRepBuilderAPI_MakeSolid(s2, s1)

            # fix needed for the orientations
            rv = self.__class__(sol.Shape()).fix()

        return rv

    def isInside(
        self: ShapeProtocol, point: VectorLike, tolerance: float = 1.0e-6
    ) -> bool:
        """
        Returns whether or not the point is inside a solid or compound
        object within the specified tolerance.

        :param point: tuple or Vector representing 3D point to be tested
        :param tolerance: tolerance for inside determination, default=1.0e-6
        :return: bool indicating whether or not point is within solid
        """
        if isinstance(point, Vector):
            point = point.toTuple()

        solid_classifier = BRepClass3d_SolidClassifier(self.wrapped)
        solid_classifier.Perform(gp_Pnt(*point), tolerance)

        return solid_classifier.State() == ta.TopAbs_IN or solid_classifier.IsOnAFace()

    @multimethod
    def dprism(
        self: TS,
        basis: Face | None,
        profiles: list[Wire],
        depth: Real | None = None,
        taper: Real = 0,
        upToFace: Face | None = None,
        thruAll: bool = True,
        additive: bool = True,
    ) -> TS:
        """
        Make a prismatic feature (additive or subtractive)

        :param basis: face to perform the operation on
        :param profiles: list of profiles
        :param depth: depth of the cut or extrusion
        :param upToFace: a face to extrude until
        :param thruAll: cut thruAll
        :return: a Solid object
        """

        sorted_profiles = sortWiresByBuildOrder(profiles)
        faces = [Face.makeFromWires(p[0], p[1:]) for p in sorted_profiles]

        return self.dprism(basis, faces, depth, taper, upToFace, thruAll, additive)  # type: ignore

    @multimethod
    def dprism(
        self: TS,
        basis: Face | None,
        faces: list[Face],
        depth: Real | None = None,
        taper: Real = 0,
        upToFace: Face | None = None,
        thruAll: bool = True,
        additive: bool = True,
    ) -> TS:

        shape: TopoDS_Shape | TopoDS_Solid = self.wrapped
        for face in faces:
            feat = BRepFeat_MakeDPrism(
                shape,
                face.wrapped,
                basis.wrapped if basis else TopoDS_Face(),
                radians(taper),
                additive,
                False,
            )

            if upToFace is not None:
                feat.Perform(upToFace.wrapped)
            elif thruAll or depth is None:
                feat.PerformThruAll()
            else:
                feat.Perform(depth)

            shape = feat.Shape()

        return self.__class__(shape)


class Solid(Shape, Mixin3D):
    """
    a single solid
    """

    wrapped: TopoDS_Solid

    @staticmethod
    def isSolid(obj: Shape) -> bool:
        """
        Returns true if the object is a solid, false otherwise
        """
        if hasattr(obj, "ShapeType"):
            if obj.ShapeType() == "Solid" or (
                obj.ShapeType() == "Compound" and len(obj.Solids()) > 0
            ):
                return True
        return False

    @classmethod
    def makeSolid(cls, shell: Shell) -> Solid:
        """
        Makes a solid from a single shell.
        """

        return cls(ShapeFix_Solid().SolidFromShell(shell.wrapped))

    @classmethod
    def makeBox(
        cls,
        length: float,
        width: float,
        height: float,
        pnt: VectorLike = Vector(0, 0, 0),
        dir: VectorLike = Vector(0, 0, 1),
    ) -> Solid:
        """
        makeBox(length,width,height,[pnt,dir]) -- Make a box located in pnt with the dimensions (length,width,height)
        By default pnt=Vector(0,0,0) and dir=Vector(0,0,1)
        """
        return cls(
            BRepPrimAPI_MakeBox(
                gp_Ax2(Vector(pnt).toPnt(), Vector(dir).toDir()), length, width, height
            ).Shape()
        )

    @classmethod
    def makeCone(
        cls,
        radius1: float,
        radius2: float,
        height: float,
        pnt: VectorLike = Vector(0, 0, 0),
        dir: VectorLike = Vector(0, 0, 1),
        angleDegrees: float = 360,
    ) -> Solid:
        """
        Make a cone with given radii and height
        By default pnt=Vector(0,0,0),
        dir=Vector(0,0,1) and angle=360
        """
        return cls(
            BRepPrimAPI_MakeCone(
                gp_Ax2(Vector(pnt).toPnt(), Vector(dir).toDir()),
                radius1,
                radius2,
                height,
                radians(angleDegrees),
            ).Shape()
        )

    @classmethod
    def makeCylinder(
        cls,
        radius: float,
        height: float,
        pnt: VectorLike = Vector(0, 0, 0),
        dir: VectorLike = Vector(0, 0, 1),
        angleDegrees: float = 360,
    ) -> Solid:
        """
        makeCylinder(radius,height,[pnt,dir,angle]) --
        Make a cylinder with a given radius and height
        By default pnt=Vector(0,0,0),dir=Vector(0,0,1) and angle=360
        """
        return cls(
            BRepPrimAPI_MakeCylinder(
                gp_Ax2(Vector(pnt).toPnt(), Vector(dir).toDir()),
                radius,
                height,
                radians(angleDegrees),
            ).Shape()
        )

    @classmethod
    def makeTorus(
        cls,
        radius1: float,
        radius2: float,
        pnt: VectorLike = Vector(0, 0, 0),
        dir: VectorLike = Vector(0, 0, 1),
        angleDegrees1: float = 0,
        angleDegrees2: float = 360,
    ) -> Solid:
        """
        makeTorus(radius1,radius2,[pnt,dir,angle1,angle2,angle]) --
        Make a torus with a given radii and angles
        By default pnt=Vector(0,0,0),dir=Vector(0,0,1),angle1=0
        ,angle1=360 and angle=360
        """
        return cls(
            BRepPrimAPI_MakeTorus(
                gp_Ax2(Vector(pnt).toPnt(), Vector(dir).toDir()),
                radius1,
                radius2,
                radians(angleDegrees1),
                radians(angleDegrees2),
            ).Shape()
        )

    @classmethod
    def makeLoft(cls, listOfWire: list[Wire], ruled: bool = False) -> Solid:
        """
        makes a loft from a list of wires
        The wires will be converted into faces when possible-- it is presumed that nobody ever actually
        wants to make an infinitely thin shell for a real FreeCADPart.
        """
        # the True flag requests building a solid instead of a shell.
        if len(listOfWire) < 2:
            raise ValueError("More than one wire is required")
        loft_builder = BRepOffsetAPI_ThruSections(True, ruled)

        for w in listOfWire:
            loft_builder.AddWire(w.wrapped)

        loft_builder.Build()

        return cls(loft_builder.Shape())

    @classmethod
    def makeWedge(
        cls,
        dx: float,
        dy: float,
        dz: float,
        xmin: float,
        zmin: float,
        xmax: float,
        zmax: float,
        pnt: VectorLike = Vector(0, 0, 0),
        dir: VectorLike = Vector(0, 0, 1),
    ) -> Solid:
        """
        Make a wedge located in pnt
        By default pnt=Vector(0,0,0) and dir=Vector(0,0,1)
        """

        return cls(
            BRepPrimAPI_MakeWedge(
                gp_Ax2(Vector(pnt).toPnt(), Vector(dir).toDir()),
                dx,
                dy,
                dz,
                xmin,
                zmin,
                xmax,
                zmax,
            ).Solid()
        )

    @classmethod
    def makeSphere(
        cls,
        radius: float,
        pnt: VectorLike = Vector(0, 0, 0),
        dir: VectorLike = Vector(0, 0, 1),
        angleDegrees1: float = 0,
        angleDegrees2: float = 90,
        angleDegrees3: float = 360,
    ) -> Shape:
        """
        Make a sphere with a given radius
        By default pnt=Vector(0,0,0), dir=Vector(0,0,1), angle1=0, angle2=90 and angle3=360
        """
        return cls(
            BRepPrimAPI_MakeSphere(
                gp_Ax2(Vector(pnt).toPnt(), Vector(dir).toDir()),
                radius,
                radians(angleDegrees1),
                radians(angleDegrees2),
                radians(angleDegrees3),
            ).Shape()
        )

    @classmethod
    def _extrudeAuxSpine(
        cls, wire: TopoDS_Wire, spine: TopoDS_Wire, auxSpine: TopoDS_Wire
    ) -> TopoDS_Shape:
        """
        Helper function for extrudeLinearWithRotation
        """
        extrude_builder = BRepOffsetAPI_MakePipeShell(spine)
        extrude_builder.SetMode(auxSpine, False)  # auxiliary spine
        extrude_builder.Add(wire)
        extrude_builder.Build()
        extrude_builder.MakeSolid()
        return extrude_builder.Shape()

    @mypyclassmethod
    @multimethod
    def extrudeLinearWithRotation(
        cls,
        outerWire: Wire,
        innerWires: list[Wire],
        vecCenter: VectorLike,
        vecNormal: VectorLike,
        angleDegrees: Real,
    ) -> Solid:
        """
        Creates a 'twisted prism' by extruding, while simultaneously rotating around the extrusion vector.

        Though the signature may appear to be similar enough to extrudeLinear to merit combining them, the
        construction methods used here are different enough that they should be separate.

        At a high level, the steps followed are:

        (1) accept a set of wires
        (2) create another set of wires like this one, but which are transformed and rotated
        (3) create a ruledSurface between the sets of wires
        (4) create a shell and compute the resulting object

        :param outerWire: the outermost wire
        :param innerWires: a list of inner wires
        :param vecCenter: the center point about which to rotate.  the axis of rotation is defined by
            vecNormal, located at vecCenter.
        :param vecNormal: a vector along which to extrude the wires
        :param angleDegrees: the angle to rotate through while extruding
        :return: a Solid object
        """

        vecNormal_ = Vector(vecNormal)
        vecCenter_ = Vector(vecCenter)

        # make straight spine
        straight_spine_e = Edge.makeLine(vecCenter_, vecCenter_.add(vecNormal_))
        straight_spine_w = Wire.combine([straight_spine_e,])[0].wrapped

        # make an auxiliary spine
        pitch = 360.0 / angleDegrees * vecNormal_.Length
        radius = 1
        aux_spine_w = Wire.makeHelix(
            pitch, vecNormal_.Length, radius, center=vecCenter_, dir=vecNormal_
        ).wrapped

        # extrude the outer wire
        outer_solid = cls._extrudeAuxSpine(
            outerWire.wrapped, straight_spine_w, aux_spine_w
        )

        # extrude inner wires
        inner_solids = [
            cls._extrudeAuxSpine(w.wrapped, straight_spine_w, aux_spine_w)
            for w in innerWires
        ]

        # combine the inner solids into compound
        inner_comp = Compound._makeCompound(inner_solids)

        # subtract from the outer solid
        return cls(BRepAlgoAPI_Cut(outer_solid, inner_comp).Shape())

    @classmethod
    @multimethod
    def extrudeLinearWithRotation(
        cls,
        face: Face,
        vecCenter: VectorLike,
        vecNormal: VectorLike,
        angleDegrees: Real,
    ) -> Solid:

        return cls.extrudeLinearWithRotation(
            face.outerWire(), face.innerWires(), vecCenter, vecNormal, angleDegrees
        )

    @mypyclassmethod
    @multimethod
    def extrudeLinear(
        cls,
        outerWire: Wire,
        innerWires: list[Wire],
        vecNormal: VectorLike,
        taper: Real = 0,
    ) -> Solid:
        """
        Attempt to extrude the list of wires into a prismatic solid in the provided direction

        :param outerWire: the outermost wire
        :param innerWires: a list of inner wires
        :param vecNormal: a vector along which to extrude the wires
        :param taper: taper angle, default=0
        :return: a Solid object

        The wires must not intersect

        Extruding wires is very non-trivial.  Nested wires imply very different geometry, and
        there are many geometries that are invalid. In general, the following conditions must be met:

        * all wires must be closed
        * there cannot be any intersecting or self-intersecting wires
        * wires must be listed from outside in
        * more than one levels of nesting is not supported reliably

        This method will attempt to sort the wires, but there is much work remaining to make this method
        reliable.
        """

        if taper == 0:
            face = Face.makeFromWires(outerWire, innerWires)
        else:
            face = Face.makeFromWires(outerWire)

        return cls.extrudeLinear(face, vecNormal, taper)

    @classmethod
    @multimethod
    def extrudeLinear(
        cls, face: Face, vecNormal: VectorLike, taper: Real = 0,
    ) -> Solid:

        vecNormal_ = Vector(vecNormal)

        if taper == 0:
            prism_builder: Any = BRepPrimAPI_MakePrism(
                face.wrapped, vecNormal_.wrapped, True
            )
        else:
            faceNormal = face.normalAt()
            d = 1 if vecNormal_.getAngle(faceNormal) < radians(90.0) else -1

            # Divided by cos of taper angle to ensure the height chosen by the user is respected
            prism_builder = LocOpe_DPrism(
                face.wrapped,
                (d * vecNormal_.Length) / cos(radians(taper)),
                d * radians(taper),
            )

        return cls(prism_builder.Shape())

    @mypyclassmethod
    @multimethod
    def revolve(
        cls,
        outerWire: Wire,
        innerWires: list[Wire],
        angleDegrees: Real,
        axisStart: VectorLike,
        axisEnd: VectorLike,
    ) -> Solid:
        """
        Attempt to revolve the list of wires into a solid in the provided direction

        :param outerWire: the outermost wire
        :param innerWires: a list of inner wires
        :param angleDegrees: the angle to revolve through.
        :type angleDegrees: float, anything less than 360 degrees will leave the shape open
        :param axisStart: the start point of the axis of rotation
        :param axisEnd: the end point of the axis of rotation
        :return: a Solid object

        The wires must not intersect

        * all wires must be closed
        * there cannot be any intersecting or self-intersecting wires
        * wires must be listed from outside in
        * more than one levels of nesting is not supported reliably
        * the wire(s) that you're revolving cannot be centered

        This method will attempt to sort the wires, but there is much work remaining to make this method
        reliable.
        """
        face = Face.makeFromWires(outerWire, innerWires)

        return cls.revolve(face, angleDegrees, axisStart, axisEnd)

    @classmethod
    @multimethod
    def revolve(
        cls, face: Face, angleDegrees: Real, axisStart: VectorLike, axisEnd: VectorLike,
    ) -> Solid:

        v1 = Vector(axisStart)
        v2 = Vector(axisEnd)
        v2 = v2 - v1
        revol_builder = BRepPrimAPI_MakeRevol(
            face.wrapped, gp_Ax1(v1.toPnt(), v2.toDir()), radians(angleDegrees), True
        )

        return cls(revol_builder.Shape())

    _transModeDict = {
        "transformed": BRepBuilderAPI_Transformed,
        "round": BRepBuilderAPI_RoundCorner,
        "right": BRepBuilderAPI_RightCorner,
    }

    @classmethod
    def _setSweepMode(
        cls,
        builder: BRepOffsetAPI_MakePipeShell,
        path: Wire | Edge,
        mode: Vector | Wire | Edge,
    ) -> bool:

        rotate = False

        if isinstance(mode, Vector):
            ax = gp_Ax2()
            ax.SetLocation(path.startPoint().toPnt())
            ax.SetDirection(mode.toDir())
            builder.SetMode(ax)
            rotate = True
        elif isinstance(mode, (Wire, Edge)):
            builder.SetMode(cls._toWire(mode).wrapped, True)

        return rotate

    @staticmethod
    def _toWire(p: Edge | Wire) -> Wire:

        if isinstance(p, Edge):
            rv = Wire.assembleEdges([p,])
        else:
            rv = p

        return rv

    @mypyclassmethod
    @multimethod
    def sweep(
        cls,
        outerWire: Wire,
        innerWires: list[Wire],
        path: Wire | Edge,
        makeSolid: bool = True,
        isFrenet: bool = False,
        mode: Vector | Wire | Edge | None = None,
        transitionMode: Literal["transformed", "round", "right"] = "transformed",
    ) -> Shape:
        """
        Attempt to sweep the list of wires into a prismatic solid along the provided path

        :param outerWire: the outermost wire
        :param innerWires: a list of inner wires
        :param path: The wire to sweep the face resulting from the wires over
        :param makeSolid: return Solid or Shell (default True)
        :param isFrenet: Frenet mode (default False)
        :param mode: additional sweep mode parameters
        :param transitionMode:
            handling of profile orientation at C1 path discontinuities.
            Possible values are {'transformed','round', 'right'} (default: 'right').
        :return: a Solid object
        """
        p = cls._toWire(path)

        shapes = []
        for w in [outerWire] + innerWires:
            builder = BRepOffsetAPI_MakePipeShell(p.wrapped)

            translate = False
            rotate = False

            # handle sweep mode
            if mode:
                rotate = cls._setSweepMode(builder, path, mode)
            else:
                builder.SetMode(isFrenet)

            builder.SetTransitionMode(cls._transModeDict[transitionMode])

            builder.Add(w.wrapped, translate, rotate)

            builder.Build()
            if makeSolid:
                builder.MakeSolid()

            shapes.append(Shape.cast(builder.Shape()))

        rv, inner_shapes = shapes[0], shapes[1:]

        if inner_shapes:
            rv = rv.cut(*inner_shapes)

        return rv

    @classmethod
    @multimethod
    def sweep(
        cls,
        face: Face,
        path: Wire | Edge,
        makeSolid: bool = True,
        isFrenet: bool = False,
        mode: Vector | Wire | Edge | None = None,
        transitionMode: Literal["transformed", "round", "right"] = "transformed",
    ) -> Shape:

        return cls.sweep(
            face.outerWire(),
            face.innerWires(),
            path,
            makeSolid,
            isFrenet,
            mode,
            transitionMode,
        )

    @classmethod
    def sweep_multi(
        cls,
        profiles: Iterable[Wire | Face],
        path: Wire | Edge,
        makeSolid: bool = True,
        isFrenet: bool = False,
        mode: Vector | Wire | Edge | None = None,
    ) -> Solid:
        """
        Multi section sweep. Only single outer profile per section is allowed.

        :param profiles: list of profiles
        :param path: The wire to sweep the face resulting from the wires over
        :param mode: additional sweep mode parameters.
        :return: a Solid object
        """
        if isinstance(path, Edge):
            w = Wire.assembleEdges([path,]).wrapped
        else:
            w = path.wrapped

        builder = BRepOffsetAPI_MakePipeShell(w)

        translate = False
        rotate = False

        if mode:
            rotate = cls._setSweepMode(builder, path, mode)
        else:
            builder.SetMode(isFrenet)

        for p in profiles:
            w = p.wrapped if isinstance(p, Wire) else p.outerWire().wrapped
            builder.Add(w, translate, rotate)

        builder.Build()

        if makeSolid:
            builder.MakeSolid()

        return cls(builder.Shape())

    def outerShell(self) -> Shell:
        """
        Returns outer shell.
        """

        return Shell(BRepClass3d.OuterShell_s(self.wrapped))

    def innerShells(self) -> list[Shell]:
        """
        Returns inner shells.
        """

        outer = self.outerShell()

        return [s for s in self.Shells() if not s.isSame(outer)]

    def addCavity(self, *shells: Shell | Solid) -> Self:
        """
        Add one or more cavities.
        """

        builder = BRepBuilderAPI_MakeSolid(self.wrapped)

        # if a solid is provided only outer shell is added
        for sh in shells:
            builder.Add(
                sh.wrapped if isinstance(sh, Shell) else sh.outerShell().wrapped
            )

        # fix orientations
        sf = ShapeFix_Solid(builder.Solid())
        sf.Perform()

        return self.__class__(sf.Solid())


class CompSolid(Shape, Mixin3D):
    """
    a single compsolid
    """

    wrapped: TopoDS_CompSolid


class Compound(Shape, Mixin3D):
    """
    a collection of disconnected solids
    """

    wrapped: TopoDS_Compound

    @staticmethod
    def _makeCompound(listOfShapes: Iterable[TopoDS_Shape]) -> TopoDS_Compound:

        comp = TopoDS_Compound()
        comp_builder = TopoDS_Builder()
        comp_builder.MakeCompound(comp)

        for s in listOfShapes:
            comp_builder.Add(comp, s)

        return comp

    def remove(self, *shape: Shape) -> Self:
        """
        Remove the specified shapes.
        """

        comp_builder = TopoDS_Builder()

        for s in shape:
            comp_builder.Remove(self.wrapped, s.wrapped)

        return self

    @classmethod
    def makeCompound(cls, listOfShapes: Iterable[Shape]) -> Compound:
        """
        Create a compound out of a list of shapes
        """

        return cls(cls._makeCompound((s.wrapped for s in listOfShapes)))

    @classmethod
    def makeText(
        cls,
        text: str,
        size: float,
        height: float,
        font: str = "Arial",
        fontPath: str | None = None,
        kind: Literal["regular", "bold", "italic"] = "regular",
        halign: Literal["center", "left", "right"] = "center",
        valign: Literal["center", "top", "bottom"] = "center",
        position: Plane = Plane.XY(),
    ) -> Shape:
        """
        Create a 3D text
        """

        font_kind = {
            "regular": Font_FA_Regular,
            "bold": Font_FA_Bold,
            "italic": Font_FA_Italic,
        }[kind]

        mgr = Font_FontMgr.GetInstance_s()

        if fontPath and mgr.CheckFont(TCollection_AsciiString(fontPath).ToCString()):
            font_t = Font_SystemFont(TCollection_AsciiString(fontPath))
            font_t.SetFontPath(font_kind, TCollection_AsciiString(fontPath))
            mgr.RegisterFont(font_t, True)

        else:
            font_t = mgr.FindFont(
                TCollection_AsciiString(font), Font_StrictLevel_Aliases, font_kind
            )
            if font_t is None:
                raise ValueError(f"Font '{font}' not found")

        builder = Font_BRepTextBuilder()
        font_i = StdPrs_BRepFont(
            NCollection_Utf8String(font_t.FontName().ToCString()),
            font_kind,
            float(size),
        )
        if halign == "left":
            theHAlign = Graphic3d_HTA_LEFT
        elif halign == "center":
            theHAlign = Graphic3d_HTA_CENTER
        else:  # halign == "right"
            theHAlign = Graphic3d_HTA_RIGHT

        if valign == "bottom":
            theVAlign = Graphic3d_VTA_BOTTOM
        elif valign == "center":
            theVAlign = Graphic3d_VTA_CENTER
        else:  # valign == "top":
            theVAlign = Graphic3d_VTA_TOP

        text_flat = Shape(
            builder.Perform(
                font_i,
                NCollection_Utf8String(text),
                theHAlign=theHAlign,
                theVAlign=theVAlign,
            )
        )

        if height != 0:
            vecNormal = text_flat.Faces()[0].normalAt() * height

            text_3d = BRepPrimAPI_MakePrism(text_flat.wrapped, vecNormal.wrapped)
            rv = cls(text_3d.Shape()).transformShape(position.rG)
        else:
            rv = text_flat.transformShape(position.rG)

        return rv

    def __bool__(self) -> bool:
        """
        Check if empty.
        """

        return TopoDS_Iterator(self.wrapped).More()

    def cut(self, *toCut: Shape, tol: float | None = None) -> Compound:
        """
        Remove the positional arguments from this Shape.

        :param tol: Fuzzy mode tolerance
        """

        cut_op = BRepAlgoAPI_Cut()

        if tol:
            cut_op.SetFuzzyValue(tol)

        return tcast(Compound, self._bool_op(self, toCut, cut_op))

    def fuse(
        self, *toFuse: Shape, glue: bool = False, tol: float | None = None
    ) -> Compound:
        """
        Fuse shapes together
        """

        fuse_op = BRepAlgoAPI_Fuse()
        if glue:
            fuse_op.SetGlue(BOPAlgo_GlueEnum.BOPAlgo_GlueShift)
        if tol:
            fuse_op.SetFuzzyValue(tol)

        args = tuple(self) + toFuse

        if len(args) <= 1:
            rv: Shape = args[0]
        else:
            rv = self._bool_op(args[:1], args[1:], fuse_op)

        # fuse_op.RefineEdges()
        # fuse_op.FuseEdges()

        return tcast(Compound, rv)

    def intersect(self, *toIntersect: Shape, tol: float | None = None) -> Compound:
        """
        Intersection of the positional arguments and this Shape.

        :param tol: Fuzzy mode tolerance
        """

        intersect_op = BRepAlgoAPI_Common()

        if tol:
            intersect_op.SetFuzzyValue(tol)

        return tcast(Compound, self._bool_op(self, toIntersect, intersect_op))

    def ancestors(self, ctx: Shape, kind: Shapes) -> Compound:
        """
        Iterate over ancestors, i.e. shapes of same kind within ctx shape that contain elements of self.

        """

        shape_map = TopTools_IndexedDataMapOfShapeListOfShape()
        shapetypes = set(shapetype(ch.wrapped) for ch in self)

        for t in shapetypes:
            TopExp.MapShapesAndAncestors_s(
                ctx.wrapped, t, inverse_shape_LUT[kind], shape_map
            )

        return Compound.makeCompound(
            Shape.cast(a) for s in self for a in shape_map.FindFromKey(s.wrapped)
        )

    def siblings(
        self, ctx: Shape, kind: Shapes, level: int | Iterable[int] = 1
    ) -> Compound:
        """
        Iterate over siblings, i.e. shapes within shape that share subshapes of kind with the elements of self.

        """

        shape_map = TopTools_IndexedDataMapOfShapeListOfShape()
        shapetypes = set(shapetype(ch.wrapped) for ch in self)

        for t in shapetypes:
            TopExp.MapShapesAndAncestors_s(
                ctx.wrapped, inverse_shape_LUT[kind], t, shape_map,
            )

        exclude = TopTools_IndexedMapOfShape()

        def _siblings(shapes: Iterable[Shape], level: int) -> set[Shape]:

            rv: set[Shape] = set()

            for s in shapes:
                exclude.Add(s.wrapped)

            for s in shapes:
                rv.update(
                    Shape.cast(el)
                    for child in s._entities(kind)
                    for el in shape_map.FindFromKey(child)
                    if not exclude.Contains(el)
                )

            return rv if level == 1 else _siblings(rv, level - 1)

        # simple query
        if isinstance(level, int):
            rv = _siblings(self, level)
        else:
            # collect all the requested levels
            rv = set()
            for lvl in level:
                exclude.Clear()
                rv |= _siblings(self, lvl)

        return Compound.makeCompound(rv)


def sortWiresByBuildOrder(wireList: list[Wire]) -> list[list[Wire]]:
    """Tries to determine how wires should be combined into faces.

    Assume:
        The wires make up one or more faces, which could have 'holes'
        Outer wires are listed ahead of inner wires
        there are no wires inside wires inside wires
        ( IE, islands -- we can deal with that later on )
        none of the wires are construction wires

    Compute:
        one or more sets of wires, with the outer wire listed first, and inner
        ones

    Returns, list of lists.
    """

    # check if we have something to sort at all
    if len(wireList) < 2:
        return [
            wireList,
        ]

    # make a Face, NB: this might return a compound of faces
    faces = Face.makeFromWires(wireList[0], wireList[1:])

    rv = []
    for face in faces.Faces():
        rv.append([face.outerWire(),] + face.innerWires())

    return rv


def wiresToFaces(wireList: list[Wire]) -> list[Face]:
    """
    Convert wires to a list of faces.
    """

    return Face.makeFromWires(wireList[0], wireList[1:]).Faces()


def edgesToWires(edges: Iterable[Edge], tol: float = 1e-6) -> list[Wire]:
    """
    Convert edges to a list of wires.
    """

    edges_in = TopTools_HSequenceOfShape()
    wires_out = TopTools_HSequenceOfShape()

    for e in edges:
        edges_in.Append(e.wrapped)

    ShapeAnalysis_FreeBounds.ConnectEdgesToWires_s(edges_in, tol, False, wires_out)

    return [Wire(el) for el in wires_out]


# %% utilities

_cq_shape_LUT = {
    Vertex: "Vertex",
    Edge: "Edge",
    Wire: "Wire",
    Face: "Face",
    Shell: "Shell",
    Solid: "Solid",
    CompSolid: "CompSolid",
    Compound: "Compound",
}


T1 = TypeVar("T1")
T2 = TypeVar("T2")
T3 = TypeVar("T3")
T4 = TypeVar("T4")


@overload
def _get(s: Shape, ts: Type[T1]) -> Iterable[T1]:
    ...


@overload
def _get(s: Shape, ts: tuple[Type[T1]]) -> Iterable[T1]:
    ...


@overload
def _get(s: Shape, ts: tuple[Type[T1], Type[T2]]) -> Iterable[T1 | T2]:
    ...


@overload
def _get(s: Shape, ts: tuple[Type[T1], Type[T2], Type[T3]]) -> Iterable[T1 | T2 | T3]:
    ...


@overload
def _get(
    s: Shape, ts: tuple[Type[T1], Type[T2], Type[T3], Type[T4]]
) -> Iterable[T1 | T2 | T3 | T4]:
    ...


def _get(s, ts):
    """
    Get desired shapes or raise an error.
    """

    # convert input into tuple
    if isinstance(ts, tuple):
        types = tuple(_cq_shape_LUT[t] for t in ts)
    else:
        types = (_cq_shape_LUT[ts],)

    # validate the underlying shape, compounds are unpacked
    t = s.ShapeType()

    if t in types:
        yield s
    elif t == "Compound":
        for el in s:
            if el.ShapeType() in types:
                yield el
            else:
                raise ValueError(
                    f"Required type(s): {types}; encountered {el.ShapeType()}"
                )
    else:
        raise ValueError(f"Required type(s): {types}; encountered {t}")


@overload
def _get_one(s: Shape, ts: Type[T1]) -> T1:
    ...


@overload
def _get_one(s: Shape, ts: tuple[Type[T1]]) -> T1:
    ...


@overload
def _get_one(s: Shape, ts: tuple[Type[T1], Type[T2]]) -> T1 | T2:
    ...


@overload
def _get_one(s: Shape, ts: tuple[Type[T1], Type[T2], Type[T3]]) -> T1 | T2 | T3:
    ...


@overload
def _get_one(
    s: Shape, ts: tuple[Type[T1], Type[T2], Type[T3], Type[T4]]
) -> T1 | T2 | T3 | T4:
    ...


def _get_one(s, ts):
    """
    Get one shape or raise an error.
    """

    # convert input into tuple
    if isinstance(ts, tuple):
        types = tuple(_cq_shape_LUT[t] for t in ts)
    else:
        types = (_cq_shape_LUT[ts],)

    # validate the underlying shape, compounds are unpacked
    t = s.ShapeType()

    if t in types:
        rv = s
    elif t == "Compound":
        for el in s:
            if el.ShapeType() in types:
                rv = el
                break
            else:
                raise ValueError(
                    f"Required type(s): {types}, encountered {el.ShapeType()}"
                )
    else:
        raise ValueError(f"Required type(s): {types}; encountered {t}")

    return rv


def _get_one_wire(s: Shape) -> Wire:
    """
    Get one wire or edge and convert to wire.
    """

    rv = _get_one(s, (Wire, Edge))

    if isinstance(rv, Wire):
        return rv
    else:
        return Wire.assembleEdges((rv,))


def _get_wires(s: Shape) -> Iterable[Wire]:
    """
    Get wires or wires from edges.
    """

    t = s.ShapeType()

    if t == "Wire":
        yield tcast(Wire, s)
    elif t == "Edge":
        yield Wire.assembleEdges((tcast(Edge, s),))
    elif t == "Compound":
        for el in s:
            yield from _get_wires(el)
    else:
        raise ValueError(f"Required type(s): Edge, Wire; encountered {t}")


def _get_edges(*shapes: Shape) -> Iterable[Edge]:
    """
    Get edges or edges from wires.
    """

    for s in shapes:
        t = s.ShapeType()

        if t == "Edge":
            yield s.edge()
        elif t == "Wire":
            yield from _get_edges(s.edges())
        elif t == "Compound":
            for el in s:
                yield from _get_edges(el)
        else:
            raise ValueError(f"Required type(s): Edge, Wire; encountered {t}")


def _get_edge_list(edges: Shape | Iterable[Edge]) -> Iterable[Edge]:
    """
    Normalize a Shape or an iterable of edges to an iterable of edges.
    """

    if isinstance(edges, Shape):
        return _get_edges(edges.edges())

    return edges


def _get_faces(*shapes: Shape) -> Iterable[Face]:
    """
    Get faces or faces from wires or edges.
    """

    for s in shapes:
        t = s.ShapeType()

        if t == "Face":
            yield s.face()
        elif t == "Edge":
            yield face(s)
        elif t == "Wire":
            yield face(s)
        elif t == "Compound":
            yield from _get_faces(*s)
        else:
            raise ValueError(f"Required type(s): Edge, Wire, Face; encountered {t}")


def _get_wire_lists(s: Sequence[Shape]) -> list[list[Wire | Vertex]]:
    """
    Get lists of wires for sweeping or lofting.
    """

    wire_lists: list[list[Wire | Vertex]] = []

    ix_last = len(s) - 1

    for i, el in enumerate(s):
        if i == 0:

            try:
                wire_lists = [[w] for w in _get_wires(el)]
            except ValueError:
                # if no wires were detected, try vertices
                wire_lists = [[v] for v in el.Vertices()]

            # if not faces and vertices were detected return an empty list
            if not wire_lists:
                break

        elif i == ix_last:

            try:
                for wire_list, w in zip(wire_lists, _get_wires(el)):
                    wire_list.append(w)
            except ValueError:
                for wire_list, v in zip(wire_lists, el.Vertices()):
                    wire_list.append(v)

        else:
            for wire_list, w in zip(wire_lists, _get_wires(el)):
                wire_list.append(w)

    return wire_lists


def _get_wire_lists_strict(s: Sequence[Shape]) -> list[list[Wire]]:
    """
    Get lists of wires for sweeping.
    """

    wire_lists: list[list[Wire]] = []

    ix_last = len(s) - 1

    for i, el in enumerate(s):
        if i == 0:

            wire_lists = [[w] for w in _get_wires(el)]

            # if no faces and vertices were detected return an empty list
            if not wire_lists:
                break

        else:
            for wire_list, w in zip(wire_lists, _get_wires(el)):
                wire_list.append(w)

    return wire_lists


def _get_face_lists(s: Sequence[Shape]) -> list[list[Face | Vertex]]:
    """
    Get lists of faces for sweeping or lofting. First and last shape can be a vertex.
    """

    face_lists: list[list[Face | Vertex]] = []

    ix_last = len(s) - 1

    for i, el in enumerate(s):
        if i == 0:

            face_lists = [[f] for f in el.Faces()]

            # if no faces were detected, try vertices
            if not face_lists and not el.edges():
                face_lists = [[v] for v in el.Vertices()]

            # if not faces and vertices were detected return an empty list
            if not face_lists:
                break

        elif i == ix_last:

            # try to add faces
            faces = el.Faces()

            if len(faces) == len(face_lists):
                for face_list, f in zip(face_lists, faces):
                    face_list.append(f)
            else:
                for face_list, v in zip(face_lists, el.Vertices()):
                    face_list.append(v)

        else:
            for face_list, f in zip(face_lists, el.Faces()):
                face_list.append(f)

    # check if the result makes sense - needed in loft to switch to wire mode
    if any(
        isinstance(el[0], Vertex) and isinstance(el[1], Vertex) for el in face_lists
    ):
        return []

    return face_lists


def _get_face_lists_strict(s: Sequence[Shape]) -> list[list[Face]]:
    """
    Get lists of faces for sweeping. No vertices are allowed.
    """

    face_lists: list[list[Face]] = []

    ix_last = len(s) - 1

    for i, el in enumerate(s):
        if i == 0:

            face_lists = [[f] for f in el.Faces()]

            # if no faces were detected return an empty list
            if not face_lists:
                break

        else:
            for face_list, f in zip(face_lists, el.Faces()):
                face_list.append(f)

    return face_lists


def _normalize(s: Shape) -> Shape:
    """
    Apply some normalizations:
    - Shell with only one Face -> Face.
    - Compound with only one element -> element.
    """

    t = s.ShapeType()
    rv = s

    if t == "Shell":
        faces = s.Faces()
        if len(faces) == 1 and not BRep_Tool.IsClosed_s(s.wrapped):
            rv = faces[0]
    elif t == "Compound":
        objs = list(s)
        if len(objs) == 1:
            rv = objs[0]

    return rv


def _compound_or_shape(s: TopoDS_Shape | Sequence[TopoDS_Shape]) -> Shape:
    """
    Convert a list of TopoDS_Shape to a Shape or a Compound.
    """

    if isinstance(s, TopoDS_Shape):
        rv = _normalize(Shape.cast(s))
    elif len(s) == 1:
        rv = _normalize(Shape.cast(list(s)[0]))
    else:
        rv = Compound.makeCompound([_normalize(Shape.cast(el)) for el in s])

    return rv


def _compound(s: TopoDS_Shape | Sequence[TopoDS_Shape]) -> Compound:
    """
    Convert a list of TopoDS_Shape to a Compound.
    """

    if isinstance(s, TopoDS_Shape):
        rv = Compound.makeCompound([_normalize(Shape.cast(s))])
    else:
        rv = Compound.makeCompound([_normalize(Shape.cast(el)) for el in s])

    return rv


def _shape(s: TopoDS_Shape, _: type[T]) -> T:
    """
    Cast a TopoDS_Shape to a Shape of the specfied type.
    """

    return tcast(T, Shape.cast(s))


def _shape_to_faces_shells(
    s: TopoDS_Shape,
) -> tuple[list[TopoDS_Face], list[TopoDS_Shell]]:
    """
    Split a TopoDS_Shape into Faces and Shells. Raise if another type was found.
    """

    rv_faces = []
    rv_shells = []

    t = s.ShapeType()

    if t == TopAbs_ShapeEnum.TopAbs_COMPOUND:
        it = TopoDS_Iterator(s)

        while it.More():
            el = it.Value()

            t = el.ShapeType()

            if t == TopAbs_ShapeEnum.TopAbs_FACE:
                rv_faces.append(TopoDS.Face(el))
            elif t == TopAbs_ShapeEnum.TopAbs_SHELL:
                rv_shells.append(TopoDS.Shell(el))
            else:
                raise ValueError(f"Found unexpected type {t}")

            it.Next()
    elif t == TopAbs_ShapeEnum.TopAbs_SHELL:
        rv_shells.append(TopoDS.Shell(s))
    elif t == TopAbs_ShapeEnum.TopAbs_FACE:
        rv_faces.append(TopoDS.Face(s))
    else:
        raise ValueError(f"Found unexpected type {t}")

    return rv_faces, rv_shells


def _pts_to_harray(pts: Sequence[VectorLike]) -> TColgp_HArray1OfPnt:
    """
    Convert a sequence of Vector to a TColgp harray (OCCT specific).
    """

    rv = TColgp_HArray1OfPnt(1, len(pts))

    for i, p in enumerate(pts):
        rv.SetValue(i + 1, Vector(p).toPnt())

    return rv


def _pts_to_harray2D(pts: Sequence[tuple[Real, Real]]) -> TColgp_HArray1OfPnt2d:
    """
    Convert a sequence of 2d points to a TColgp harray (OCCT specific).
    """

    rv = TColgp_HArray1OfPnt2d(1, len(pts))

    for i, p in enumerate(pts):
        rv.SetValue(i + 1, gp_Pnt2d(*p))

    return rv


def _floats_to_harray(vals: Sequence[float]) -> TColStd_HArray1OfReal:
    """
    Convert a sequence of floats to a TColstd harray (OCCT specific).
    """

    rv = TColStd_HArray1OfReal(1, len(vals))

    for i, val in enumerate(vals):
        rv.SetValue(i + 1, val)

    return rv


def _shapes_to_toptools_list(s: Iterable[Shape]) -> TopTools_ListOfShape:
    """
    Convert an iterable of Shape to a TopTools list (OCCT specific).
    """

    rv = TopTools_ListOfShape()

    for el in s:
        rv.Append(el.wrapped)

    return rv


def _toptools_list_to_shapes(tl: TopTools_ListOfShape) -> list[Shape]:
    """
    Convert a TopTools list (OCCT specific) to a compound.
    """

    return [_normalize(Shape.cast(el)) for el in tl]


_geomabsshape_dict = dict(
    C0=GeomAbs_Shape.GeomAbs_C0,
    C1=GeomAbs_Shape.GeomAbs_C1,
    C2=GeomAbs_Shape.GeomAbs_C2,
    C3=GeomAbs_Shape.GeomAbs_C3,
    CN=GeomAbs_Shape.GeomAbs_CN,
    G1=GeomAbs_Shape.GeomAbs_G1,
    G2=GeomAbs_Shape.GeomAbs_G2,
)


def _to_geomabshape(name: str) -> GeomAbs_Shape:
    """
    Convert a literal to GeomAbs_Shape enum (OCCT specific).
    """

    return _geomabsshape_dict[name.upper()]


_parametrization_dict = dict(
    uniform=Approx_ParametrizationType.Approx_IsoParametric,
    chordal=Approx_ParametrizationType.Approx_ChordLength,
    centripetal=Approx_ParametrizationType.Approx_Centripetal,
)


def _to_parametrization(name: str) -> Approx_ParametrizationType:
    """
    Convert a literal to Approx_ParametrizationType enum (OCCT specific).
    """

    return _parametrization_dict[name.lower()]


def _adaptor_curve_to_edge(crv: Adaptor3d_Curve, p1: float, p2: float) -> TopoDS_Edge:

    GCT = GeomAbs_CurveType

    t = crv.GetType()

    if t == GCT.GeomAbs_BSplineCurve:
        bldr = BRepBuilderAPI_MakeEdge(crv.BSpline(), p1, p2)
    elif t == GCT.GeomAbs_BezierCurve:
        bldr = BRepBuilderAPI_MakeEdge(crv.Bezier(), p1, p2)
    elif t == GCT.GeomAbs_Circle:
        bldr = BRepBuilderAPI_MakeEdge(crv.Circle(), p1, p2)
    elif t == GCT.GeomAbs_Line:
        bldr = BRepBuilderAPI_MakeEdge(crv.Line(), p1, p2)
    elif t == GCT.GeomAbs_Ellipse:
        bldr = BRepBuilderAPI_MakeEdge(crv.Ellipse(), p1, p2)
    elif t == GCT.GeomAbs_Hyperbola:
        bldr = BRepBuilderAPI_MakeEdge(crv.Hyperbola(), p1, p2)
    elif t == GCT.GeomAbs_Parabola:
        bldr = BRepBuilderAPI_MakeEdge(crv.Parabola(), p1, p2)
    elif t == GCT.GeomAbs_OffsetCurve:
        bldr = BRepBuilderAPI_MakeEdge(crv.OffsetCurve(), p1, p2)
    else:
        raise ValueError(r"{t} is not a supported curve type")

    return bldr.Edge()


# %% history related helpers


class Op:
    """
    Operation history element.
    """

    _name: str | None
    _tracked: set[Shape]
    _deleted: list[Shape]
    _modified: dict[Shape, Shape]
    _generated: dict[Shape, Shape]
    _images: dict[Shape, Shape]
    _first: dict[Shape, Shape]
    _last: dict[Shape, Shape]
    _first_shape: Shape
    _last_shape: Shape

    def __init__(self, name: str | None = None) -> None:

        self._name = name if name else None

        self._tracked = set()
        self._deleted = []
        self._modified = {}
        self._generated = {}
        self._images = {}
        self._first = {}
        self._last = {}
        self._first_shape = compound()
        self._last_shape = compound()

    def _get(self, d: dict[Shape, Shape], k: Shape, default: bool = False) -> Shape:

        if k.ShapeType() == "Compound":
            tmp: list[Shape] = []

            for el in k.unpack():
                val = d.get(el, el) if default else d[el]
                if val.ShapeType() == "Compound":
                    tmp.extend(val)
                else:
                    tmp.append(val)

            return _normalize(compound(tmp))
        else:
            return _normalize(d.get(k, k) if default else d[k])

    def modified(self, s: Shape | None = None, default: bool = False) -> Shape:
        """
        Shapes modified from s.
        """

        if s:
            return self._get(self._modified, s, default)

        return _normalize(compound(*set(self._modified.values())))

    def generated(self, s: Shape | None = None) -> Shape:
        """
        Shapes generated from s.
        """

        if s:
            return self._get(self._generated, s)

        return _normalize(compound(*self._generated.values()))

    def deleted(self) -> Shape:
        """
        Deleted shapes.
        """

        return _normalize(compound(self._deleted))

    def images(self, s: Shape) -> Shape:
        """
        Images of s.
        """

        return self._get(self._images, s)

    def first(self, s: Shape | None = None) -> Shape:
        """
        First shape (e.g. bottom face) or first shape generated from s.
        """

        if s:
            return self._get(self._first, s)

        return _normalize(self._first_shape)

    def last(self, s: Shape | None = None) -> Shape:
        """
        Last shape (e.g. top face) or last shape generated from s.
        """

        if s:
            return self._get(self._last, s)

        return _normalize(self._last_shape)


def _combine_hist_dict(d1: dict[Shape, Shape], *ds: dict[Shape, Shape]) -> None:
    """
    Helper for combining of history dicts.
    If a key occurs twice, both values are added to a compound.
    """

    for d in ds:
        common_keys = d1.keys() & d.keys()
        new_keys = d.keys() - d1.keys()

        for k in common_keys:
            d1[k] |= d[k]

        for k in new_keys:
            d1[k] = d[k]


def _combine_ops(op: Op, *ops: Op) -> Op:
    """
    Combine multiple history steps into one. Modifies first step in-place.
    """

    for el in ops:

        op._tracked.update(el._tracked)
        op._deleted.extend(el._deleted)
        _combine_hist_dict(op._modified, el._modified)
        _combine_hist_dict(op._generated, el._generated)
        _combine_hist_dict(op._images, el._images)
        _combine_hist_dict(op._first, el._first)
        _combine_hist_dict(op._last, el._last)
        op._first_shape |= el._first_shape
        op._last_shape |= el._last_shape

    return op


def _apply_reshape(op: Op, ctx: ShapeBuild_ReShape) -> Op:
    """
    Apply (if applicable) additional ReShape history to an existing Op. Used by solid.
    """

    hist = ctx.History()

    if hist.HasModified():

        # update modified
        for key, val in op._modified.items():

            processed = []

            for subshape in val:
                modified = hist.Modified(subshape.wrapped)

                if not modified.IsEmpty():
                    processed.extend([Shape.cast(el) for el in modified])
                else:
                    processed.append(subshape)

            op._modified[key] = compound(processed)

        # update images
        for key, val in op._images.items():

            mod = hist.Modified(val.wrapped)
            if not mod.IsEmpty():
                op._images[key] = Shape.cast(mod.First())

    return op


def _polish_images(op: Op, s: Shape) -> Op:
    """
    Workaround for Reshape context not tracking (face, face) relations when fixing solids.
    """

    face_dict = {f: f for f in s.Faces()}

    for k, v in op._images.items():
        if isinstance(k, Face):
            op._images[k] = compound([face_dict[f] for f in v.Faces()])

    return op


class History:
    """
    Operation history.
    """

    ops: list[Op]
    opDict: dict[str, Op]

    def __init__(self) -> None:

        self.ops = []
        self.opDict = dict()

    def __getitem__(self, ix: int | str) -> Op:

        if isinstance(ix, str):
            return self.opDict[ix]
        else:
            return self.ops[ix]

    def pop(self) -> Op:

        return self.ops.pop()

    def append(self, op: Op, name: str | None = None) -> None:

        self.ops.append(op)
        if name:
            self.opDict[name] = op


BuilderType: TypeAlias = (
    BOPAlgo_Builder
    | BRepBuilderAPI_MakeShape
    | BRepPrimAPI_MakePrism
    | BRepPrimAPI_MakeRevol
    | BRepTools_History
)


def _update_history(
    history: History | None,
    name: str | None,
    shapes: Sequence[Shape],
    *builders: BuilderType,
) -> None:
    """
    Update history based on specified shapes and builders.
    """

    if history:
        # construct the history step
        op = Op()

        # track all subshapes
        for shape in shapes:
            op._tracked.update(shape.Solids())
            op._tracked.update(shape.Shells())
            op._tracked.update(shape.Faces())
            op._tracked.update(shape.Edges())
            op._tracked.update(shape.Vertices())

        # iterate over all builders and collect history information
        builder: Any
        for builder in builders:

            if isinstance(builder, BRepBuilderAPI_Command):
                assert (
                    builder.IsDone()
                ), f"Builder {builder} not done, cannot fill history."

            has_first_last = isinstance(
                builder, (BRepPrimAPI_MakeRevol, BRepPrimAPI_MakePrism,),
            )
            has_first_last_shape = isinstance(
                builder,
                (
                    BRepPrimAPI_MakeRevol,
                    BRepPrimAPI_MakePrism,
                    BRepOffsetAPI_MakePipeShell,
                    BRepFeat_MakePrism,
                    BRepFeat_MakeDPrism,
                ),
            )
            has_generated = isinstance(
                builder,
                (
                    BRepPrimAPI_MakeRevol,
                    BRepPrimAPI_MakePrism,
                    BRepOffsetAPI_MakePipeShell,
                    BRepTools_History,
                    BRepBuilderAPI_MakeShape,
                    BOPAlgo_Builder,
                    BRepOffset_MakeOffset,
                    BRepBuilderAPI_MakeWire,
                ),
            )
            has_modifidied = isinstance(
                builder,
                (
                    BRepPrimAPI_MakeRevol,
                    BRepPrimAPI_MakePrism,
                    BRepOffsetAPI_MakePipeShell,
                    BRepTools_History,
                    BRepBuilderAPI_MakeShape,
                    BOPAlgo_Builder,
                    BRepOffset_MakeOffset,
                ),
            )
            has_deleted = isinstance(
                builder,
                (
                    BRepPrimAPI_MakeRevol,
                    BRepPrimAPI_MakePrism,
                    BRepOffsetAPI_MakePipeShell,
                    BOPAlgo_Builder,
                    BRepOffset_MakeOffset,
                ),
            )

            for el in op._tracked:
                wrapped = el.wrapped

                if has_deleted:
                    if builder.IsDeleted(wrapped):
                        op._deleted.append(el)

                if has_generated:
                    gen = _compound_or_shape(list(builder.Generated(wrapped)))
                    if gen:
                        if el in op._generated:
                            op._generated[el] |= gen
                        else:
                            op._generated[el] = gen

                if has_modifidied:
                    try:
                        mod = _compound(list(builder.Modified(wrapped)))
                        if mod:
                            if el in op._modified:
                                op._modified[el] |= mod
                            else:
                                op._modified[el] = mod
                    except (
                        Standard_NoSuchObject,
                        Standard_TypeMismatch,
                        Standard_Failure,
                    ):
                        pass

                if has_first_last:
                    op._first[el] = _compound_or_shape(builder.FirstShape(el.wrapped))
                    op._last[el] = _compound_or_shape(builder.LastShape(el.wrapped))

                if has_first_last_shape:
                    op._first_shape |= _compound_or_shape(builder.FirstShape())
                    op._last_shape |= _compound_or_shape(builder.LastShape())

        history.append(op, name)


def _remap_history_values(history: History | None, aux: History,) -> None:
    """
    Remap generated and modified in history using aux. Used when solid/shell is called inside a function.
    """

    if history:
        last_op = history[-1]
        last_aux = aux[-1]

        # handle generated
        for k, v in last_op._generated.items():
            last_op._generated[k] = last_aux._modified.get(v, v)

        # handle modified
        for k, v in last_op._modified.items():
            last_op._modified[k] = last_aux._modified.get(v, v)

        # handle last shape
        last_op._last_shape = compound(
            [_normalize(last_aux._modified.get(el, el)) for el in last_op._last_shape]
        )

        # handle first shape
        last_op._first_shape = compound(
            [_normalize(last_aux._modified.get(el, el)) for el in last_op._first_shape]
        )


def _update_images(history: History | None, *builders: BuilderType) -> None:

    if history is not None:
        op = history.ops[-1]

        builder: Any
        for builder in builders:
            images = builder.Images()

            # store all subshape relations, assume subshapes not present in Images are mapped onto themselves
            for s in op._tracked:
                try:
                    op._images[s] = _compound_or_shape(list(images.Find(s.wrapped)))
                except Standard_NoSuchObject:
                    op._images[s] = s


def _update_removed(history: History | None, shapes: Sequence[Shape]) -> None:
    """
    Add shapes to the removed field of the last operation.
    """

    if history:
        last_op = history[-1]
        last_op._deleted.extend(shapes)


# %% alternative constructors


@multidispatch
def edgeOn(
    base: Shape,
    pts: Sequence[tuple[Real, Real]],
    periodic: bool = False,
    tol: float = 1e-6,
) -> Edge:
    """
    Build an edge on a face by interpolating points in its (u,v) parameter space.

    :param base: Face (or shape containing a face) on which the edge is built.
    :param pts: Points given as (u,v) parameter pairs of ``base``.
    :param periodic: Build a closed, periodic interpolation.
    :param tol: Interpolation tolerance.
    :return: Edge lying on ``base``.
    """

    f = _get_one(base, Face)

    # interpolate the u,v points
    spline_bldr = Geom2dAPI_Interpolate(_pts_to_harray2D(pts), periodic, tol)
    spline_bldr.Perform()

    # build the final edge
    rv = BRepBuilderAPI_MakeEdge(spline_bldr.Curve(), f._geomAdaptor()).Edge()
    BRepLib.BuildCurves3d_s(rv)

    return _shape(rv, Edge)


@multidispatch
def edgeOn(
    fbase: Shape, edg: Shape, *edgs: Shape, tol: float = 1e-6, N: int = 20,
) -> Shape:
    """
    Map one or more edges onto a base face in the (u,v) space.

    Each edge is sampled and the x and y coordinates of the samples are used as
    (u,v) parameters of ``fbase``; the z coordinate is ignored.

    :param fbase: Face (or shape containing a face) to map onto.
    :param edg: First edge (or shape containing edges) to map.
    :param edgs: Additional edges to map.
    :param tol: Interpolation tolerance.
    :param N: Number of sample points per edge.
    :return: Mapped edge, or a Compound of edges if more than one was mapped.
    """

    f = _get_one(fbase, Face)

    rvs: list[TopoDS_Shape] = []

    for el in _get_edges(edg, *edgs):

        # sample the original curve
        pts3D, params = el.sample(N)

        # convert to 2D points ignoring the z coord
        pts = [(el.x, el.y) for el in pts3D]

        # handle periodicity
        t0, t1 = el._bounds()
        el_crv = el._geomAdaptor()

        periodic = False

        # periodic (and closed)
        if el_crv.IsPeriodic() and el_crv.IsClosed():
            periodic = True
            params.append(t0 + el_crv.Period())

        # only closed
        elif el_crv.IsClosed():
            pts.append(pts[0])
            params.append(t1)

        # interpolate the u,v points
        spline_bldr = Geom2dAPI_Interpolate(
            _pts_to_harray2D(pts), _floats_to_harray(params), periodic, tol
        )
        spline_bldr.Perform()

        # build the final edge
        rv = BRepBuilderAPI_MakeEdge(spline_bldr.Curve(), f._geomAdaptor()).Edge()
        BRepLib.BuildCurves3d_s(rv)

        rvs.append(rv)

    return _compound_or_shape(rvs)


def wireOn(base: Shape, w: Shape, tol: float = 1e-6, N: int = 20) -> Wire:
    """
    Map a wire onto a base face in the (u,v) space.

    The x and y coordinates of the wire are used as (u,v) parameters of ``base``;
    see :func:`edgeOn`.

    :param base: Face (or shape containing a face) to map onto.
    :param w: Wire to map.
    :param tol: Interpolation tolerance.
    :param N: Number of sample points per edge.
    :return: Wire lying on ``base``.
    """

    rvs = [edgeOn(base, e, tol=tol, N=N) for e in w.Edges()]

    return wire(rvs)


def _reorder_edges(edges: list[Edge]) -> tuple[list[int], list[bool]]:
    """
    Private helper for reordering of edges before wire construction. Returns order and
    correct orientation.
    """

    n_edges = len(edges)
    order = [0] * len(edges)
    reverse = [False] * n_edges

    ana = ShapeAnalysis_WireOrder()

    for e in edges:
        ana.Add(e.startPoint().toXYZ(), e.endPoint().toXYZ())

    ana.Perform()

    for i in range(n_edges):
        i_old = ana.Ordered(i + 1)
        i_old_abs = abs(i_old) - 1

        order[i] = i_old_abs
        reverse[i] = i_old < 0

    return order, reverse


@multidispatch
def wire(*s: Shape, history: History | None = None, name: str | None = None,) -> Wire:
    """
    Build a wire from edges.

    Edges are reordered and reversed as needed so that they form a correct wire.

    :param s: Edges, or shapes containing edges.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The constructed wire.
    :raises AssertionError: If the edges cannot be connected into a wire.
    """

    builder = BRepBuilderAPI_MakeWire()

    # collect all edges and initialize
    new_edges = []
    edges: list[Edge] = []
    for el in s:
        edges.extend(_get_edges(el))

    # reorder and check orientation
    order, reverse = _reorder_edges(edges)

    # build and store new edges for history construction
    for i, rev in zip(order, reverse):
        edge = edges[i].edge().wrapped

        if rev:
            edge = TopoDS.Edge(edge.Reversed())

        builder.Add(edge)
        status = builder.Error()

        assert (
            status == BRepBuilderAPI_WireError.BRepBuilderAPI_WireDone
        ), f"Wire construction failed: {status}"

        new_edges.append(Edge(builder.Edge()))

    # NB: this is a dummy update, the builder does not implement history correctly
    _update_history(history, name, s, builder)

    # Update history manually
    if history:
        op = history[-1]
        for ix, v, rev in zip(order, new_edges, reverse):
            k = edges[ix]
            op._modified[k] = v
            op._images[k] = v

            if rev:
                op._modified[k.endVertex()] = v.startVertex()
                op._modified[k.startVertex()] = v.endVertex()
                op._images[k.endVertex()] = v.startVertex()
                op._images[k.startVertex()] = v.endVertex()
            else:
                op._modified[k.startVertex()] = v.startVertex()
                op._modified[k.endVertex()] = v.endVertex()
                op._images[k.startVertex()] = v.startVertex()
                op._images[k.endVertex()] = v.endVertex()

    return _shape(builder.Shape(), Wire)


@multidispatch
def wire(
    s: Sequence[Shape], history: History | None = None, name: str | None = None,
) -> Wire:
    """
    Build a wire from a sequence of edges. See the variadic overload.
    """

    return wire(*s, history=history, name=name)


@multidispatch
def face(*s: Shape) -> Face:
    """
    Build a planar face from closed edges or wires.

    The outermost wire becomes the outer boundary, wires lying inside it become
    holes.

    :param s: Edges or wires, or shapes containing them.
    :return: The constructed face.
    :raises ValueError: If no face can be built.
    """

    from OCP.BOPAlgo import BOPAlgo_Tools

    ws = Compound.makeCompound(w for el in s for w in _get_wires(el)).wrapped
    rv = TopoDS_Compound()

    status = BOPAlgo_Tools.WiresToFaces_s(ws, rv)

    if not status:
        raise ValueError("Face construction failed")

    return _get_one(_compound_or_shape(rv), Face)


@multidispatch
def face(s: Sequence[Shape]) -> Face:
    """
    Build a planar face from a sequence of edges or wires. See the variadic
    overload.
    """

    return face(*s)


def faceOn(base: Shape, *fcs: Shape, tol: float = 1e-6, N: int = 20) -> Face | Compound:
    """
    Build face(s) on base by mapping planar face(s) onto the (u,v) space of base.

    The x and y coordinates of the boundaries of ``fcs`` are used as (u,v)
    parameters of ``base``; see :func:`edgeOn`. Holes are preserved.

    :param base: Face (or shape containing a face) to map onto.
    :param fcs: Planar faces, or shapes containing them, to map.
    :param tol: Interpolation tolerance.
    :param N: Number of sample points per edge.
    :return: Mapped face, or a Compound of faces if more than one was mapped.
    """

    rv: Shape
    rvs = []

    # get a face
    fbase = _get_one(base, Face)

    # iterate over all faces
    for el in fcs:
        for fc in el.Faces():
            # construct pcurves and trim in one go
            rvs.append(
                fbase.trim(
                    tcast(Wire, wireOn(fbase, fc.outerWire(), tol=tol, N=N)),
                    *(
                        tcast(Wire, wireOn(fbase, w, tol=tol, N=N))
                        for w in fc.innerWires()
                    ),
                )
            )

    if len(rvs) == 1:
        rv = rvs[0]
    else:
        rv = compound(rvs)

    return rv


def _process_sewing_history(
    history: History | None, faces: list[Face], builder: BRepBuilderAPI_Sewing,
) -> None:
    """
    Reusable helper for processing sewing history.
    """

    # fill history if provided
    if history is not None:
        # store all top-level shape relations
        op = history[-1]
        for f in faces:
            op._images[f] = Face(builder.Modified(f.wrapped))


@multidispatch
def shell(
    *s: Shape,
    tol: float = 1e-6,
    manifold: bool = True,
    ctx: Sequence[Shape] | Shape | None = None,
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Build a shell by sewing faces. If ctx is specified, local sewing is performed.

    :param s: Faces, or shapes containing faces.
    :param tol: Sewing tolerance.
    :param manifold: If False, allow non-manifold sewing (edges shared by more
        than two faces).
    :param ctx: Context shape(s) into which the faces are sewn.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: Shell, or a Compound if sewing produced several shells.
    """

    builder = BRepBuilderAPI_Sewing(tol, option4=not manifold)
    if ctx:
        if isinstance(ctx, Shape):
            builder.Load(ctx.wrapped)
        else:
            builder.Load(compound(ctx).wrapped)

    faces: list[Face] = []

    for el in s:
        for f in _get(el, Face):
            builder.Add(f.wrapped)
            faces.append(f)

    builder.Perform()
    sewed = builder.SewedShape()

    # if specified, use context for history mapping
    if ctx:
        if isinstance(ctx, Shape):
            faces.extend(ctx.Faces())
        else:
            for el in ctx:
                faces.extend(el.Faces())

    _update_history(history, name, faces, builder.GetContext().History())
    _process_sewing_history(history, faces, builder)

    rv = []

    # split the results
    rv_faces, rv_shells = _shape_to_faces_shells(sewed)

    rv.extend(rv_shells)

    # for one closed face sewing will not produce a shell, so a special treatment is needed
    for f_topo in rv_faces:
        tmp = TopoDS_Shell()

        builder_topo = TopoDS_Builder()
        builder_topo.MakeShell(tmp)
        builder_topo.Add(tmp, f_topo)

        rv.append(tmp)

    return _compound_or_shape(rv)


@multidispatch
def shell(
    s: Sequence[Shape],
    tol: float = 1e-6,
    manifold: bool = True,
    ctx: Sequence[Shape] | Shape | None = None,
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Build a shell from a sequence of faces. See the variadic overload.
    """

    return shell(*s, tol=tol, manifold=manifold, ctx=ctx, history=history, name=name)


@multidispatch
def solid(
    s1: Shape,
    *sn: Shape,
    tol: float = 1e-6,
    history: History | None = None,
    name: str | None = None,
) -> Compound | Solid:
    """
    Build a solid from faces or shells.

    If shells are present, one solid is built from each shell and loose faces
    are ignored. Otherwise the faces are sewn into a shell first.

    :param s1: Faces or shells, or shapes containing them.
    :param sn: Additional faces or shells.
    :param tol: Sewing tolerance.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: Solid, or a Compound if several solids were built.
    """

    ctx = ShapeBuild_ReShape()
    builder = ShapeFix_Solid()
    builder.SetContext(ctx)

    # get both Shells and Faces
    s = [s1, *sn]
    shells_faces = [f for el in s for f in _get(el, (Shell, Face))]
    # try to collect shells
    shells = [el.wrapped for el in shells_faces if isinstance(el, Shell)]

    # if no shells are present, use faces to construct them
    if not shells:
        faces = [el for el in shells_faces if isinstance(el, Face)]
        rvs = [
            builder.SolidFromShell(
                TopoDS.Shell(shell(*faces, tol=tol, history=history, name=name).wrapped)
            )
        ]

        if history:
            # NB: reusing the history from shell()
            _apply_reshape(history.ops[-1], ctx)

        rv = tcast(Compound | Solid, _compound_or_shape(rvs))

    # otherwise construct solids with provided shells
    else:
        rvs = [builder.SolidFromShell(sh) for sh in shells]
        rv = tcast(Compound | Solid, _compound_or_shape(rvs))

        if history:
            # update history - this is likely a noop for this branch
            _update_history(history, name, shells_faces, ctx.History())
            # update images by hand
            op = history.ops[-1]
            for el in op._tracked:
                if isSubshape(el, rv):
                    op._images[el] = el

    if history:
        _polish_images(history.ops[-1], rv)

    return rv


@multidispatch
def solid(
    s: Sequence[Shape],
    inner: Sequence[Shape] | None = None,
    tol: float = 1e-6,
    history: History | None = None,
    name: str | None = None,
) -> Solid:
    """
    Build a solid, possibly with voids, from a sequence of faces.

    :param s: Faces forming the outer boundary.
    :param inner: Faces forming the boundaries of internal voids.
    :param tol: Sewing tolerance.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The constructed solid.
    """

    builder = BRepBuilderAPI_MakeSolid()
    builder.Add(_get_one(shell(*s, tol=tol, history=history, name=name), Shell).wrapped)

    if inner:
        for sh in _get(shell(*inner, tol=tol, history=history), Shell):
            builder.Add(sh.wrapped)

    # fix orientations
    ctx = ShapeBuild_ReShape()

    sf = ShapeFix_Solid(builder.Solid())
    sf.SetContext(ctx)
    sf.Perform()

    rv = _shape(sf.Solid(), Solid)

    # combine histories of all shell operations if needed
    if history:
        if inner:
            inner_op = history.pop()
            _combine_ops(history.ops[-1], inner_op)

        _apply_reshape(history.ops[-1], ctx)
        _polish_images(history.ops[-1], rv)

    return rv


@multimethod
def compound(*s: Shape) -> Compound:
    """
    Build a compound from shapes.

    :param s: Shapes to combine. They are not modified or fused.
    :return: Compound containing ``s``.
    """

    rv = TopoDS_Compound()

    builder = TopoDS_Builder()
    builder.MakeCompound(rv)

    for el in s:
        builder.Add(rv, el.wrapped)

    return Compound(rv)


@multimethod
def compound(s: Sequence[Shape] | Generator[Shape, None, None]) -> Compound:
    """
    Build a compound from a sequence of shapes. See the variadic overload.
    """

    return compound(*s)


# %% primitives


@multimethod
def vertex(x: Real, y: Real, z: Real) -> Vertex:
    """
    Construct a vertex from coordinates.

    :param x: X coordinate.
    :param y: Y coordinate.
    :param z: Z coordinate.
    :return: Vertex at (x, y, z).
    """

    return _shape(BRepBuilderAPI_MakeVertex(gp_Pnt(x, y, z)).Vertex(), Vertex)


@multimethod
def vertex(p: VectorLike) -> Vertex:
    """
    Construct a vertex from VectorLike.

    :param p: Location of the vertex.
    :return: Vertex at ``p``.
    """

    return _shape(BRepBuilderAPI_MakeVertex(Vector(p).toPnt()).Vertex(), Vertex)


def segment(p1: VectorLike, p2: VectorLike) -> Edge:
    """
    Construct a straight line segment from two points.

    :param p1: Start point.
    :param p2: End point.
    :return: Linear edge from ``p1`` to ``p2``.
    """

    return _shape(
        BRepBuilderAPI_MakeEdge(Vector(p1).toPnt(), Vector(p2).toPnt()).Edge(), Edge
    )


def polyline(*pts: VectorLike) -> Wire:
    """
    Construct an open polyline from points.

    :param pts: Points to connect in order.
    :return: Wire of linear edges.
    """

    builder = BRepBuilderAPI_MakePolygon()

    for p in pts:
        builder.Add(Vector(p).toPnt())

    return _shape(builder.Wire(), Wire)


def polygon(*pts: VectorLike) -> Wire:
    """
    Construct a polygon (closed polyline) from points.

    The last point is connected back to the first one; do not repeat it.

    :param pts: Points to connect in order.
    :return: Closed wire of linear edges.
    """

    builder = BRepBuilderAPI_MakePolygon()

    for p in pts:
        builder.Add(Vector(p).toPnt())

    builder.Close()

    return _shape(builder.Wire(), Wire)


def rect(w: float, h: float) -> Wire:
    """
    Construct a rectangle in the XY plane, centered at the origin.

    :param w: Width in X direction.
    :param h: Height in Y direction.
    :return: Closed wire. Use :func:`face` to get a face.
    """

    return polygon(
        (-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)
    )


@multimethod
def spline(*pts: VectorLike, tol: float = 1e-6, periodic: bool = False) -> Edge:
    """
    Construct a spline interpolating points.

    :param pts: Points the spline passes through.
    :param tol: Interpolation tolerance.
    :param periodic: Build a closed, periodic spline.
    :return: Spline edge.
    """

    data = _pts_to_harray(pts)

    builder = GeomAPI_Interpolate(data, periodic, tol)
    builder.Perform()

    return _shape(BRepBuilderAPI_MakeEdge(builder.Curve()).Edge(), Edge)


@multimethod
def spline(
    pts: Sequence[VectorLike],
    tgts: Sequence[VectorLike] | None = None,
    params: Sequence[float] | None = None,
    tol: float = 1e-6,
    periodic: bool = False,
    scale: bool = True,
) -> Edge:
    """
    Construct a spline interpolating points specified via a sequence.

    :param pts: Points the spline passes through.
    :param tgts: Tangents, either one per point or two (start and end tangent).
    :param params: Curve parameter value for each point.
    :param tol: Interpolation tolerance.
    :param periodic: Build a closed, periodic spline.
    :param scale: Scale the tangents to match the point spacing. If False, the
        tangent magnitudes are used as given.
    :return: Spline edge.
    """

    data = _pts_to_harray(pts)

    if params is not None:
        builder = GeomAPI_Interpolate(data, _floats_to_harray(params), periodic, tol)
    else:
        builder = GeomAPI_Interpolate(data, periodic, tol)

    if tgts is not None:
        if len(tgts) != len(pts):
            builder.Load(Vector(tgts[0]).wrapped, Vector(tgts[1]).wrapped, scale)
        else:
            tgts_ocp = TColgp_Array1OfVec(1, len(tgts))
            tgts_ocp_flag = TColStd_HArray1OfBoolean(1, len(tgts))

            for i, t in enumerate(tgts):
                tgts_ocp.SetValue(i + 1, Vector(t).wrapped)
                tgts_ocp_flag.SetValue(i + 1, True)

            builder.Load(tgts_ocp, tgts_ocp_flag, scale)

    builder.Perform()

    return _shape(BRepBuilderAPI_MakeEdge(builder.Curve()).Edge(), Edge)


def circle(r: float, start: Real = 0, end: Real = 360) -> Edge:
    """
    Construct a circle or circular arc in the XY plane, centered at the origin.

    The arc goes counterclockwise from ``start`` to ``end``. Angles are in
    degrees, measured from the X axis.

    :param r: Radius (unlike most solid primitives, which take a diameter).
    :param start: Start angle.
    :param end: End angle. Must satisfy ``start < end <= start + 360``.
    :return: Circular edge, closed if ``end - start == 360``. Use :func:`face`
        to get a disk.
    :raises ValueError: If ``r`` is not positive or the angles are invalid.
    """

    if r <= 0:
        raise ValueError(f"circle(): radius must be positive, got {r}")

    if not start < end <= start + 360:
        raise ValueError(
            "circle(): angles must satisfy start < end <= start + 360, "
            f"got start={start}, end={end}"
        )

    circ = gp_Circ(gp_Ax2(Vector().toPnt(), Vector(0, 0, 1).toDir()), r)

    if end - start == 360:
        builder = BRepBuilderAPI_MakeEdge(circ)
    else:
        builder = BRepBuilderAPI_MakeEdge(circ, radians(start), radians(end))

    return _shape(builder.Edge(), Edge)


def ellipse(r1: float, r2: float) -> Edge:
    """
    Construct an ellipse in the XY plane, centered at the origin.

    :param r1: Major radius, in X direction. Must not be smaller than ``r2``.
    :param r2: Minor radius, in Y direction.
    :return: Closed elliptical edge.
    """

    return _shape(
        BRepBuilderAPI_MakeEdge(
            gp_Elips(gp_Ax2(Vector().toPnt(), Vector(0, 0, 1).toDir()), r1, r2)
        ).Edge(),
        Edge,
    )


def arc(
    p1: VectorLike,
    p2: VectorLike,
    p3: VectorLike | None = None,
    *,
    tangent: VectorLike | None = None,
) -> Edge:
    """
    Construct a circular arc from three points, or from two points and a tangent.

    - ``arc(p1, p2, p3)``: from ``p1`` through ``p2`` to ``p3``.
    - ``arc(p1, p2, tangent=t)``: from ``p1`` to ``p2``, with tangent ``t`` at ``p1``.

    For an arc defined by radius and angles, use :func:`circle`.

    :param p1: Start point.
    :param p2: Point on the arc if ``p3`` is given, end point otherwise.
    :param p3: End point.
    :param tangent: Tangent direction at ``p1``.
    :return: Circular edge.
    :raises TypeError: If not exactly one of ``p3`` and ``tangent`` is given.
    :raises ValueError: If the points are coincident or collinear, or the
        tangent is zero or parallel to the line ``p1``-``p2``.
    """

    if (p3 is None) == (tangent is None):
        raise TypeError(
            "arc() takes either a third point, arc(p1, p2, p3), "
            "or a tangent, arc(p1, p2, tangent=t), but not both"
        )

    v1, v2 = Vector(p1), Vector(p2)

    if (v2 - v1).Length <= TOLERANCE:
        raise ValueError("arc(): p1 and p2 must be distinct")

    if p3 is not None:
        v3 = Vector(p3)

        if (v3 - v1).Length <= TOLERANCE or (v3 - v2).Length <= TOLERANCE:
            raise ValueError("arc(): the three points must be distinct")

        if (v2 - v1).normalized().cross((v3 - v1).normalized()).Length <= TOLERANCE:
            raise ValueError("arc(): the three points must not be collinear")

        return Edge.makeThreePointArc(v1, v2, v3)

    assert tangent is not None
    vt = Vector(tangent)

    if vt.Length <= TOLERANCE:
        raise ValueError("arc(): tangent must be non-zero")

    if vt.normalized().cross((v2 - v1).normalized()).Length <= TOLERANCE:
        raise ValueError("arc(): tangent must not be parallel to the line p1-p2")

    return Edge.makeTangentArc(v1, vt, v2)


def bezier(*pts: VectorLike) -> Edge:
    """
    Construct a Bézier curve.

    :param pts: Points defining the curve. The curve passes through the first
        and the last point; the inner points are control points.
    :return: Bézier edge of degree ``len(pts) - 1``.
    :raises ValueError: If fewer than 2 points are given.
    """

    if len(pts) < 2:
        raise ValueError(f"bezier(): at least 2 points are required, got {len(pts)}")

    return Edge.makeBezier([Vector(p) for p in pts])


def helix(pitch: Real, height: Real, radius: Real, lefthand: bool = False) -> Edge:
    """
    Construct a cylindrical helix around the Z axis.

    The helix starts on the positive X axis at Z=0 and rises by ``height``.

    :param pitch: Height of one full turn.
    :param height: Total height.
    :param radius: Radius (unlike most solid primitives, which take a diameter).
    :param lefthand: Wind clockwise (seen from +Z) instead of counterclockwise.
    :return: Helical edge.
    :raises ValueError: If ``pitch``, ``height`` or ``radius`` is not positive.
    """

    for name, val in (("pitch", pitch), ("height", height), ("radius", radius)):
        if val <= 0:
            raise ValueError(f"helix(): {name} must be positive, got {val}")

    return Wire.makeHelix(pitch, height, radius, lefthand=lefthand).Edges()[0]


@multimethod
def plane(w: Real, l: Real) -> Face:
    """
    Construct a finite rectangular face in the XY plane, centered at the origin.

    :param w: Width in X direction.
    :param l: Length in Y direction.
    :return: Planar face with normal +Z.
    """

    pln_geom = gp_Pln(Vector(0, 0, 0).toPnt(), Vector(0, 0, 1).toDir())

    return _shape(
        BRepBuilderAPI_MakeFace(pln_geom, -w / 2, w / 2, -l / 2, l / 2).Face(), Face
    )


@multimethod
def plane() -> Face:
    """
    Construct an infinite planar face: the XY plane, with normal +Z.

    This is a crude approximation. Truly infinite faces in OCCT do not work as
    expected in all contexts.
    """

    INF = 1e60

    pln_geom = gp_Pln(Vector(0, 0, 0).toPnt(), Vector(0, 0, 1).toDir())

    return _shape(BRepBuilderAPI_MakeFace(pln_geom, -INF, INF, -INF, INF).Face(), Face)


def box(w: float, l: float, h: float) -> Solid:
    """
    Construct a solid box, centered in X and Y, with its bottom face at Z=0.

    :param w: Width in X direction.
    :param l: Length in Y direction.
    :param h: Height in Z direction.
    :return: Box spanning [-w/2, w/2] x [-l/2, l/2] x [0, h].
    """

    return _shape(
        BRepPrimAPI_MakeBox(
            gp_Ax2(Vector(-w / 2, -l / 2, 0).toPnt(), Vector(0, 0, 1).toDir()), w, l, h
        ).Shape(),
        Solid,
    )


def cylinder(d: float, h: float) -> Solid:
    """
    Construct a solid cylinder along the Z axis, with its base centered at the
    origin.

    :param d: Diameter.
    :param h: Height in Z direction.
    :return: Cylinder spanning [0, h] in Z.
    """

    return _shape(
        BRepPrimAPI_MakeCylinder(
            gp_Ax2(Vector(0, 0, 0).toPnt(), Vector(0, 0, 1).toDir()), d / 2, h, 2 * pi
        ).Shape(),
        Solid,
    )


def sphere(d: float) -> Solid:
    """
    Construct a solid sphere centered at the origin.

    :param d: Diameter.
    :return: The sphere.
    """

    return _shape(
        BRepPrimAPI_MakeSphere(
            gp_Ax2(Vector(0, 0, 0).toPnt(), Vector(0, 0, 1).toDir()), d / 2,
        ).Shape(),
        Solid,
    )


def torus(d1: float, d2: float) -> Solid:
    """
    Construct a solid torus centered at the origin, with the Z axis as its axis
    of revolution.

    :param d1: Major diameter, i.e. the diameter of the tube's center circle in
        the XY plane.
    :param d2: Minor diameter, i.e. the diameter of the tube.
    :return: The torus.
    """

    return _shape(
        BRepPrimAPI_MakeTorus(
            gp_Ax2(Vector(0, 0, 0).toPnt(), Vector(0, 0, 1).toDir()),
            d1 / 2,
            d2 / 2,
            0,
            2 * pi,
        ).Shape(),
        Solid,
    )


@multidispatch
def cone(d: Real, h: Real) -> Solid:
    """
    Construct a full solid cone along the Z axis, with its base centered at the
    origin and its apex at Z=h.

    :param d: Base diameter.
    :param h: Height in Z direction.
    :return: The cone.
    """

    return cone(d, 0.0, h)


@multidispatch
def cone(d1: Real, d2: Real, h: Real) -> Solid:
    """
    Construct a truncated solid cone (frustum) along the Z axis, with its base
    centered at the origin.

    :param d1: Diameter at Z=0.
    :param d2: Diameter at Z=h. Must differ from ``d1``; use :func:`cylinder`
        for equal diameters.
    :param h: Height in Z direction.
    :return: The cone.
    :raises Standard_DomainError: If ``d1`` equals ``d2``.
    """

    return _shape(
        BRepPrimAPI_MakeCone(
            gp_Ax2(Vector(0, 0, 0).toPnt(), Vector(0, 0, 1).toDir()),
            d1 / 2,
            d2 / 2,
            h,
            2 * pi,
        ).Shape(),
        Solid,
    )


@multimethod
def text(
    txt: str,
    size: Real,
    font: str = "Arial",
    path: str | None = None,
    kind: Literal["regular", "bold", "italic"] = "regular",
    halign: Literal["center", "left", "right"] = "center",
    valign: Literal["center", "top", "bottom"] = "center",
) -> Shape:
    """
    Create a flat text in the XY plane.

    :param txt: Text to render.
    :param size: Font size in model units.
    :param font: Name of an installed font.
    :param path: Path to a font file. If it points to a valid font, it takes
        precedence over ``font``.
    :param kind: Font style.
    :param halign: Horizontal alignment relative to the origin.
    :param valign: Vertical alignment relative to the origin.
    :return: Planar face(s) of the glyphs.
    :raises ValueError: If the font cannot be found.
    """

    builder = Font_BRepTextBuilder()

    font_kind = {
        "regular": Font_FA_Regular,
        "bold": Font_FA_Bold,
        "italic": Font_FA_Italic,
    }[kind]

    mgr = Font_FontMgr.GetInstance_s()

    if path and mgr.CheckFont(TCollection_AsciiString(path).ToCString()):
        font_t = Font_SystemFont(TCollection_AsciiString(path))
        font_t.SetFontPath(font_kind, TCollection_AsciiString(path))
        mgr.RegisterFont(font_t, True)

    else:
        font_t = mgr.FindFont(
            TCollection_AsciiString(font), Font_StrictLevel_Aliases, font_kind
        )
        if font_t is None:
            raise ValueError(f"Font '{font}' not found")

    font_i = StdPrs_BRepFont(
        NCollection_Utf8String(font_t.FontName().ToCString()), font_kind, float(size),
    )

    if halign == "left":
        theHAlign = Graphic3d_HTA_LEFT
    elif halign == "center":
        theHAlign = Graphic3d_HTA_CENTER
    else:
        theHAlign = Graphic3d_HTA_RIGHT

    if valign == "bottom":
        theVAlign = Graphic3d_VTA_BOTTOM
    elif valign == "center":
        theVAlign = Graphic3d_VTA_CENTER
    else:
        theVAlign = Graphic3d_VTA_TOP

    rv = builder.Perform(
        font_i, NCollection_Utf8String(txt), theHAlign=theHAlign, theVAlign=theVAlign
    )

    return clean(compound(_compound_or_shape(rv).Faces()).fuse())


@multimethod
def text(
    txt: str,
    size: Real,
    spine: Shape,
    planar: bool = False,
    font: str = "Arial",
    path: str | None = None,
    kind: Literal["regular", "bold", "italic"] = "regular",
    halign: Literal["center", "left", "right"] = "center",
    valign: Literal["center", "top", "bottom"] = "center",
) -> Shape:
    """
    Create a text along a spine.

    Each glyph is placed on the spine at an arc length, measured from the start
    of the spine, equal to its X position in the flat text (see the first
    overload).

    :param txt: Text to render.
    :param size: Font size in model units.
    :param spine: Wire or edge along which the text runs.
    :param planar: If True, the glyphs lie in the plane of the spine. Otherwise
        they stand perpendicular to it.
    :param font: Name of an installed font.
    :param path: Path to a font file. If it points to a valid font, it takes
        precedence over ``font``.
    :param kind: Font style.
    :param halign: Horizontal alignment of the flat text.
    :param valign: Vertical alignment relative to the spine.
    :return: Face(s) of the glyphs.
    """

    spine = _get_one_wire(spine)
    L = spine.Length()

    rv = []
    for el in text(txt, size, font, path, kind, halign, valign).Faces():
        pos = el.BoundingBox().center.x

        # position
        rv.append(
            el.moved(-pos)
            .moved(rx=-90 if planar else 0, ry=-90)
            .moved(spine.locationAt(pos / L))
        )

    return _normalize(compound(rv))


@multimethod
def text(
    txt: str,
    size: Real,
    spine: Shape,
    base: Shape,
    font: str = "Arial",
    path: str | None = None,
    kind: Literal["regular", "bold", "italic"] = "regular",
    halign: Literal["center", "left", "right"] = "center",
    valign: Literal["center", "top", "bottom"] = "center",
) -> Shape:
    """
    Create a text along a spine and project it onto a base surface.

    The text is built as in the spine overload (with ``planar=False``) and each
    glyph is then projected along its normal onto ``base``.

    :param txt: Text to render.
    :param size: Font size in model units.
    :param spine: Wire or edge along which the text runs.
    :param base: Face (or shape containing a face) onto which the text is
        projected.
    :param font: Name of an installed font.
    :param path: Path to a font file. If it points to a valid font, it takes
        precedence over ``font``.
    :param kind: Font style.
    :param halign: Horizontal alignment of the flat text.
    :param valign: Vertical alignment relative to the spine.
    :return: Face(s) of the glyphs lying on ``base``.
    """

    base = _get_one(base, Face)

    tmp = text(txt, size, spine, False, font, path, kind, halign, valign)

    rv = []
    for f in tmp.Faces():
        rv.append(f.project(base, f.normalAt()))

    return _normalize(compound(rv))


# %% ops


def _bool_op(
    s1: Shape,
    s2: Shape,
    builder: BRepAlgoAPI_BooleanOperation | BRepAlgoAPI_Splitter,
    tol: float = 0.0,
    parallel: bool = True,
) -> None:

    arg = TopTools_ListOfShape()
    arg.Append(s1.wrapped)

    tool = TopTools_ListOfShape()
    tool.Append(s2.wrapped)

    builder.SetArguments(arg)
    builder.SetTools(tool)

    builder.SetRunParallel(parallel)
    builder.SetUseOBB(True)

    if tol:
        builder.SetFuzzyValue(tol)

    builder.Build()


def _set_glue(builder: BOPAlgo_Builder, glue: GlueLiteral) -> None:

    if glue:
        builder.SetGlue(
            BOPAlgo_GlueEnum.BOPAlgo_GlueFull
            if glue == "full"
            else BOPAlgo_GlueEnum.BOPAlgo_GlueShift
        )


def _set_builder_options(builder: BOPAlgo_Builder, tol: float) -> None:

    builder.SetRunParallel(True)
    builder.SetUseOBB(True)
    builder.SetNonDestructive(True)

    if tol:
        builder.SetFuzzyValue(tol)


def _perform_check_bool_op(builder: BOPAlgo_Builder):

    builder.Perform()

    if builder.HasErrors():
        buf = BytesIO()
        rep = builder.GetReport()
        rep.Dump(buf)
        buf.seek(0)

        raise ValueError(f"Bool operation failed: {buf.read().decode()}")


def setThreads(n: int) -> None:
    """
    Set number of threads to be used by boolean operations.

    :param n: Number of threads of the default OCCT thread pool.
    """

    pool = OSD_ThreadPool.DefaultPool_s()
    pool.Init(n)


def fuse(
    s1: Shape,
    s2: Shape,
    *shapes: Shape,
    tol: float = 0.0,
    glue: GlueLiteral = None,
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Fuse at least two shapes.

    Separate arguments may overlap each other. The members of a single Compound
    argument must not overlap, otherwise the result can be silently wrong.

    :param s1: First shape.
    :param s2: Second shape.
    :param shapes: Additional shapes.
    :param tol: Fuzzy tolerance; 0 disables fuzzy mode.
    :param glue: Gluing option for shapes that touch or overlap without
        intersecting: ``"partial"`` for partially coinciding faces, ``"full"``
        for fully coinciding faces, None for no gluing.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The fused shape.
    """

    builder = BOPAlgo_BOP()
    builder.SetOperation(BOPAlgo_FUSE)

    _set_glue(builder, glue)
    _set_builder_options(builder, tol)

    builder.AddArgument(s1.wrapped)
    builder.AddTool(s2.wrapped)

    for s in shapes:
        builder.AddTool(s.wrapped)

    _perform_check_bool_op(builder)

    _update_history(history, name, [s1, s2, *shapes], builder)

    return _compound_or_shape(builder.Shape())


def cut(
    s1: Shape,
    s2: Shape,
    tol: float = 0.0,
    glue: GlueLiteral = None,
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Subtract ``s2`` from ``s1``.

    The members of a Compound argument must not overlap each other, otherwise
    the result can be silently wrong. To cut with several overlapping tools,
    :func:`fuse` them first.

    :param s1: Shape to cut from.
    :param s2: Tool shape that is removed.
    :param tol: Fuzzy tolerance; 0 disables fuzzy mode.
    :param glue: Gluing option, see :func:`fuse`.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The remaining part of ``s1``.
    """

    builder = BOPAlgo_BOP()
    builder.SetOperation(BOPAlgo_CUT)

    _set_glue(builder, glue)
    _set_builder_options(builder, tol)

    builder.AddArgument(s1.wrapped)
    builder.AddTool(s2.wrapped)

    _perform_check_bool_op(builder)

    _update_history(history, name, [s1, s2], builder)

    return _compound_or_shape(builder.Shape())


def intersect(
    s1: Shape,
    s2: Shape,
    tol: float = 0.0,
    glue: GlueLiteral = None,
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Intersect two shapes.

    The members of a Compound argument must not overlap each other, otherwise
    the result can be silently wrong.

    :param s1: First shape.
    :param s2: Second shape.
    :param tol: Fuzzy tolerance; 0 disables fuzzy mode.
    :param glue: Gluing option, see :func:`fuse`.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The common part of ``s1`` and ``s2``.
    """

    builder = BOPAlgo_BOP()
    builder.SetOperation(BOPAlgo_COMMON)

    _set_glue(builder, glue)
    _set_builder_options(builder, tol)

    builder.AddArgument(s1.wrapped)
    builder.AddTool(s2.wrapped)

    _perform_check_bool_op(builder)

    _update_history(history, name, [s1, s2], builder)

    return _compound_or_shape(builder.Shape())


def split(
    s1: Shape,
    s2: Shape,
    tol: float = 0.0,
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Split one shape with another.

    The members of a Compound argument must not overlap each other, otherwise
    the result can be silently wrong.

    :param s1: Shape to split.
    :param s2: Tool shape used for splitting; it is not part of the result.
    :param tol: Fuzzy tolerance; 0 disables fuzzy mode.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The pieces of ``s1``, usually as a Compound.
    """

    builder = BOPAlgo_Splitter()
    _set_builder_options(builder, tol)

    builder.AddArgument(s1.wrapped)
    builder.AddTool(s2.wrapped)

    _perform_check_bool_op(builder)

    _update_history(history, name, [s1, s2], builder)

    return _compound_or_shape(builder.Shape())


def enclose(
    *shapes: Shape,
    tol: float = 0.0,
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Build a solid enclosed by the specified faces. Faces can intersect or touch.
    If all faces are touching, solid() has better performance.

    :param shapes: Faces, or shapes containing faces.
    :param tol: Fuzzy tolerance; 0 disables fuzzy mode.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: Solid, or a Compound if several solids are enclosed.
    """

    builder = BOPAlgo_MakerVolume()
    # ignore non-intersecting internal faces
    builder.SetAvoidInternalShapes(True)
    _set_builder_options(builder, tol)

    for s in shapes:
        builder.AddArgument(s.wrapped)

    _perform_check_bool_op(builder)

    _update_history(history, name, shapes, builder)

    return _compound_or_shape(builder.Shape())


def imprint(
    *shapes: Shape,
    tol: float = 0.0,
    glue: GlueLiteral = "partial",
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Imprint arbitrary number of shapes.

    Depending on the use case, it might be required to use a different `glue` option. Moreover, for large models
    it might be needed to limit the number of threads using :meth:`cadquery.func.setThreads`

    :param shapes: Shapes to imprint onto each other.
    :param tol: Fuzzy tolerance; 0 disables fuzzy mode.
    :param glue: Gluing option, see :func:`fuse`.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: Compound of the input shapes with shared faces, edges and vertices
        at their contacts.
    """

    builder = BOPAlgo_Builder()

    _set_glue(builder, glue)
    _set_builder_options(builder, tol)

    for s in shapes:
        builder.AddArgument(s.wrapped)

    _perform_check_bool_op(builder)

    # fill history if provided
    _update_history(history, name, [*shapes], builder)
    _update_images(history, builder)

    return _compound_or_shape(builder.Shape())


def clean(s: Shape) -> Shape:
    """
    Clean superfluous edges and faces.

    Adjacent faces and edges lying on the same underlying geometry are merged.

    :param s: Shape to clean.
    :return: The cleaned shape.
    """

    builder = ShapeUpgrade_UnifySameDomain(s.wrapped, True, True, True)
    builder.AllowInternalEdges(False)
    builder.Build()

    return _compound_or_shape(builder.Shape())


def fill(s: Shape, constraints: Sequence[Shape | VectorLike] = ()) -> Shape:
    """
    Fill edges/wire possibly obeying constraints.

    The resulting surface is not necessarily planar. For planar boundaries
    :func:`face` is usually preferable.

    :param s: Edges or wire forming a closed boundary.
    :param constraints: Additional edges or points the surface has to pass
        through.
    :return: The filling face.
    """

    builder = BRepOffsetAPI_MakeFilling()

    for e in _get_edges(s):
        builder.Add(e.wrapped, GeomAbs_C0)

    for c in constraints:
        if isinstance(c, Shape):
            for e in _get_edges(c):
                builder.Add(e.wrapped, GeomAbs_C0, False)
        else:
            builder.Add(Vector(c).toPnt())

    builder.Build()

    return _compound_or_shape(builder.Shape())


def cap(s: Shape, ctx: Shape, constraints: Sequence[Shape | VectorLike] = ()) -> Shape:
    """
    Fill edges/wire possibly obeying constraints and try to connect smoothly to the context shape.

    :param s: Edges or wire forming a closed boundary. Each edge must belong to
        a face of ``ctx``.
    :param ctx: Context shape; the filling is tangent (G1) to its faces along
        the boundary.
    :param constraints: Additional edges or points the surface has to pass
        through.
    :return: The filling face.
    """

    builder = BRepOffsetAPI_MakeFilling()
    builder.SetResolParam(2, 15, 5)

    for e in _get_edges(s):
        f = _get_one(e.ancestors(ctx, "Face"), Face)
        builder.Add(e.wrapped, f.wrapped, GeomAbs_Shape.GeomAbs_G1, True)

    for c in constraints:
        if isinstance(c, Shape):
            for e in _get_edges(c):
                builder.Add(e.wrapped, GeomAbs_C0, False)
        else:
            builder.Add(Vector(c).toPnt())

    builder.Build()

    return _compound_or_shape(builder.Shape())


def fillet(
    s: Shape,
    edges: Shape,
    r: float,
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Fillet selected edges in a given shell or solid.

    :param s: Shell or solid to fillet.
    :param edges: Edges of ``s`` to fillet, or a shape containing them.
    :param r: Fillet radius.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The filleted shape.
    :raises ValueError: If the fillet cannot be built.
    """

    builder = BRepFilletAPI_MakeFillet(_get_one(s, (Shell, Solid)).wrapped,)

    for el in _get_edges(edges.edges()):
        builder.Add(r, el.wrapped)

    builder.Build()

    if not builder.IsDone():
        raise ValueError("Fillet failed, try a smaller radius or fewer edges")

    _update_history(history, name, [s, edges], builder)

    return _compound_or_shape(builder.Shape())


def chamfer(
    s: Shape,
    edges: Shape,
    d: float,
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Chamfer selected edges in a given shell or solid.

    :param s: Shell or solid to chamfer.
    :param edges: Edges of ``s`` to chamfer, or a shape containing them.
    :param d: Chamfer distance, the same on both adjacent faces.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The chamfered shape.
    :raises ValueError: If the chamfer cannot be built.
    """

    builder = BRepFilletAPI_MakeChamfer(_get_one(s, (Shell, Solid)).wrapped,)

    for el in _get_edges(edges.edges()):
        builder.Add(d, el.wrapped)

    builder.Build()

    if not builder.IsDone():
        raise ValueError("Chamfer failed, try a smaller distance or fewer edges")

    _update_history(history, name, [s, edges], builder)

    return _compound_or_shape(builder.Shape())


def extrude(
    s: Shape,
    d: VectorLike,
    both: bool = False,
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Extrude a shape along a vector.

    Vertices, edges, wires and faces become edges, faces, shells and solids
    respectively.

    :param s: Shape to extrude.
    :param d: Extrusion vector; its length is the extrusion distance.
    :param both: Extrude symmetrically in both directions, i.e. from ``-d`` to
        ``d`` (total length ``2*|d|``).
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The extruded shape.
    """

    results = []
    builders = []

    for el in _get(s, (Vertex, Edge, Wire, Face)):

        if both:
            builder = BRepPrimAPI_MakePrism(
                el.moved(-Vector(d)).wrapped, (2 * Vector(d)).wrapped
            )
        else:
            builder = BRepPrimAPI_MakePrism(el.wrapped, Vector(d).wrapped)

        builder.Build()

        results.append(builder.Shape())
        builders.append(builder)

    _update_history(history, name, [s], *builders)

    return _compound_or_shape(results)


def revolve(
    s: Shape,
    p: VectorLike,
    d: VectorLike,
    a: float = 360,
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Revolve a shape around an axis.

    Vertices, edges, wires and faces become edges, faces, shells and solids
    respectively.

    :param s: Shape to revolve.
    :param p: Point on the axis of revolution.
    :param d: Direction of the axis of revolution.
    :param a: Angle of revolution in degrees.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The revolved shape.
    """

    results = []
    builders = []

    ax = gp_Ax1(Vector(p).toPnt(), Vector(d).toDir())

    for el in _get(s, (Vertex, Edge, Wire, Face)):

        builder = BRepPrimAPI_MakeRevol(el.wrapped, ax, radians(a))
        builder.Build()

        results.append(builder.Shape())
        builders.append(builder)

    _update_history(history, name, [s], *builders)

    return _compound_or_shape(results)


def offset(
    s: Shape,
    t: float,
    cap: bool = True,
    both: bool = False,
    tol: float = 1e-6,
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Offset or thicken faces or shells.

    :param s: Faces or shells, or a shape containing them.
    :param t: Offset distance, measured along the face normal; negative values
        offset against the normal.
    :param cap: If True, thicken into a solid bounded by the original and the
        offset surface. If False, return only the offset surface.
    :param both: Offset by ``t`` and ``-t`` and fuse the results.
    :param tol: Offset tolerance.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The offset or thickened shape.
    """

    def _offset(t: float):

        results = []
        builders = []

        for el in _get(s, (Face, Shell)):

            builder = BRepOffset_MakeOffset()
            builders.append(builder)

            builder.Initialize(
                el.wrapped,
                t,
                tol,
                BRepOffset_Mode.BRepOffset_Skin,
                False,
                False,
                GeomAbs_Intersection,
                cap,
            )

            builder.MakeOffsetShape()

            results.append(builder.Shape())

        return results, builders

    if both:
        results_pos, builders1 = _offset(t)
        results_neg, builders2 = _offset(-t)

        results_both = [
            Shape(el1) + Shape(el2) for el1, el2 in zip(results_pos, results_neg)
        ]

        _update_history(history, name, [s], *builders1, *builders2)
        _update_removed(history, s.Faces())

        if len(results_both) == 1:
            rv = results_both[0]
        else:
            rv = Compound.makeCompound(results_both)

    else:
        results, builders = _offset(t)
        _update_history(history, name, [s], *builders)

        rv = _compound_or_shape(results)

    return rv


def offset2D(
    s: Shape,
    t: float,
    ctx: Shape | None = None,
    kind: Literal["arc", "intersection", "tangent"] = "arc",
    closed: bool = True,
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    2D offset edges or wires. ctx face might be needed for ambiguous wires/edges.
    Only works with planar geometries.

    :param s: Edges or wires, or a shape containing them.
    :param t: Offset distance; positive values offset outward for closed wires.
    :param ctx: Face whose geometry defines the offset plane.
    :param kind: How corners are joined: with an arc, by extending and
        intersecting the offset edges, or tangentially.
    :param closed: If True, open wires are offset into a closed outline around
        them. If False, the result stays open.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The offset wire(s).
    """

    kind_dict = {
        "arc": GeomAbs_JoinType.GeomAbs_Arc,
        "intersection": GeomAbs_JoinType.GeomAbs_Intersection,
        "tangent": GeomAbs_JoinType.GeomAbs_Tangent,
    }

    if ctx:
        # build a dummy face based on the geometry of the ctx face.
        fbldr = BRepBuilderAPI_MakeFace(_get_one(ctx, Face)._geomAdaptor(), 1e-6)

        for el in _get_wires(s):
            fbldr.Add(el.wrapped)

        fbldr.Build()

        bldr = BRepOffsetAPI_MakeOffset(fbldr.Face(), kind_dict[kind], not closed)

    else:
        # simple case - input wire defines a plane
        bldr = BRepOffsetAPI_MakeOffset()
        bldr.Init(kind_dict[kind], not closed)

        for el in _get_wires(s):
            bldr.AddWire(el.wrapped)

    bldr.Perform(t)

    _update_history(history, name, [s], bldr)

    return _compound_or_shape(bldr.Shape())


def chamfer2D(
    s: Shape,
    verts: Shape,
    d: float,
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Apply a 2D chamfer to a planar face.

    :param s: Planar face to chamfer.
    :param verts: Vertices of ``s`` to chamfer, or a shape containing them.
    :param d: Chamfer distance, the same on both adjacent edges.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The chamfered face.
    :raises ValueError: If a vertex is not shared by two edges.
    """

    f = _get_one(s, Face)
    vertices = verts.Vertices()

    bldr = BRepFilletAPI_MakeFillet2d(tcast(TopoDS_Face, f.wrapped))
    edge_map = s._entitiesFrom("Vertex", "Edge")

    for v in vertices:
        edges = edge_map[v]
        if len(edges) < 2:
            raise ValueError("Cannot chamfer at this location")

        e1, e2 = edges

        bldr.AddChamfer(
            tcast(TopoDS_Edge, e1.wrapped), tcast(TopoDS_Edge, e2.wrapped), d, d
        )

    bldr.Build()

    _update_history(history, name, [s], bldr)

    # special chamfer case
    if history:
        op = history[-1]
        generated = list(bldr.ChamferEdges())
        for i, v in enumerate(vertices):
            op._generated[v] = _compound_or_shape(generated[i])

    return _compound_or_shape(bldr.Shape())


def fillet2D(
    s: Shape,
    verts: Shape,
    r: float,
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Apply a 2D fillet to a planar face.

    :param s: Planar face to fillet.
    :param verts: Vertices of ``s`` to fillet, or a shape containing them.
    :param r: Fillet radius.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The filleted face.
    """

    f = _get_one(s, Face)
    vertices = verts.Vertices()

    bldr = BRepFilletAPI_MakeFillet2d(tcast(TopoDS_Face, f.wrapped))

    for v in vertices:
        bldr.AddFillet(tcast(TopoDS_Vertex, v.wrapped), r)

    bldr.Build()

    _update_history(history, name, [s], bldr)

    if history:
        op = history[-1]
        generated = list(bldr.FilletEdges())
        for i, v in enumerate(vertices):
            op._generated[v] = _compound_or_shape(generated[i])

    return _compound_or_shape(bldr.Shape())


_trans_mode_dict = {
    "transformed": BRepBuilderAPI_Transformed,
    "round": BRepBuilderAPI_RoundCorner,
    "right": BRepBuilderAPI_RightCorner,
}


@multidispatch
def sweep(
    s: Shape,
    path: Shape,
    aux: Shape | None = None,
    cap: bool = False,
    transition: Literal["transformed", "round", "right"] = "transformed",
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Sweep edge, wire or face along a path. For faces cap has no effect.
    Do not mix faces with other types.

    :param s: Profile(s) to sweep. Faces yield solids, edges and wires yield
        shells (or solids if ``cap`` is True).
    :param path: Wire or edge along which the profile is swept.
    :param aux: Auxiliary spine controlling the rotation of the profile along
        the path. If None, the corrected Frenet frame of the path is used.
    :param cap: Close the ends of swept wires to produce a solid.
    :param transition: How the profile is handled at discontinuities of the
        path: transformed, extended with round corners, or with right corners.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The swept shape.
    """

    spine = _get_one_wire(path)

    results: list[TopoDS_Shape] = []
    builders = []

    def _make_builder() -> BRepOffsetAPI_MakePipeShell:

        rv = BRepOffsetAPI_MakePipeShell(spine.wrapped)
        if aux:
            rv.SetMode(_get_one_wire(aux).wrapped, True)
        else:
            rv.SetMode(False)

        rv.SetTransitionMode(_trans_mode_dict[transition])

        return rv

    # try to get faces
    faces = s.Faces()

    # if faces were supplied
    if faces:
        # for history handling
        tops_hist = []
        bots_hist = []
        solid_hist = History()

        for f in faces:
            builder = _make_builder()
            builders.append(builder)

            builder.Add(f.outerWire().wrapped, False, False)
            builder.Build()
            builder.MakeSolid()

            # for bookkeeping of inner sweeps and cap construction
            builders_inner = []
            tops = []
            bots = []
            sides = []

            # extract the outer side and initial cap
            bot = Shape(builder.FirstShape())
            top = Shape(builder.LastShape())
            side = compound()
            for el in f.outerWire():
                side |= _compound_or_shape(list(builder.Generated(el.wrapped)))

            for w in f.innerWires():
                builder_inner = _make_builder()
                builders_inner.append(builder_inner)

                builder_inner.Add(w.wrapped, False, False)
                builder_inner.Build()
                builder_inner.MakeSolid()

                bots.append(Shape(builder_inner.FirstShape()))
                tops.append(Shape(builder_inner.LastShape()))

                side_inner = compound()
                for el in w:
                    side_inner |= _compound_or_shape(
                        list(builder_inner.Generated(el.wrapped))
                    )

                sides.append(side_inner)

            top -= compound(tops)
            bot -= compound(bots)

            results.append(solid(side, *sides, top, bot, history=solid_hist).wrapped)
            tops_hist.append(top)
            bots_hist.append(bot)

            builders.extend(builders_inner)

        rv = _compound_or_shape(results)

        _update_history(history, name, faces + [spine], *builders)

        if history:
            history[-1]._last_shape = compound(tops_hist)
            history[-1]._first_shape = compound(bots_hist)
            # remapping is needed because of the additional solid call
            _remap_history_values(history, solid_hist)

    # otherwise sweep wires
    else:
        for w in _get_wires(s):
            builder = _make_builder()
            builders.append(builder)

            builder.Add(w.wrapped, False, False)
            builder.Build()

            if cap:
                builder.MakeSolid()

            results.append(builder.Shape())

        rv = _compound_or_shape(results)

        _update_history(history, name, [s, path], *builders)

    return rv


@multidispatch
def sweep(
    s: Sequence[Shape],
    path: Shape,
    aux: Shape | None = None,
    cap: bool = False,
    transition: Literal["transformed", "round", "right"] = "transformed",
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Sweep edges, wires or faces along a path, multiple sections are supported.
    For faces cap has no effect. Do not mix faces with other types.

    :param s: Sections to sweep through, in order along the path. Faces must
        have the same number of inner wires.
    :param path: Wire or edge along which the sections are swept.
    :param aux: Auxiliary spine controlling the rotation of the sections along
        the path. If None, the corrected Frenet frame of the path is used.
    :param cap: Close the ends of swept wires to produce a solid.
    :param transition: How the sections are handled at discontinuities of the
        path: transformed, extended with round corners, or with right corners.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The swept shape.
    """

    spine = _get_one_wire(path)

    results: list[TopoDS_Shape] = []
    builders = []
    # for history handling
    tops_hist = []
    bots_hist = []
    solid_hist = History()

    def _make_builder() -> BRepOffsetAPI_MakePipeShell:

        rv = BRepOffsetAPI_MakePipeShell(spine.wrapped)

        if aux:
            rv.SetMode(_get_one_wire(aux).wrapped, True)
        else:
            rv.SetMode(False)

        rv.SetTransitionMode(_trans_mode_dict[transition])

        return rv

    # try to construct sweeps using faces
    for el in _get_face_lists_strict(s):

        # build outer part
        builder = _make_builder()
        builders.append(builder)

        for f in el:
            builder.Add(f.outerWire().wrapped, False, False)

        builder.Build()
        builder.MakeSolid()

        # build inner parts
        builders_inner = []
        tops = []
        bots = []
        sides = []

        # extract the outer side and initial cap
        bot = Shape(builder.FirstShape())
        top = Shape(builder.LastShape())
        side = Shape(builder.Shape()).faces() % bot % top

        # initialize builders
        for w in el[0].innerWires():
            builder_inner = _make_builder()
            builder_inner.Add(w.wrapped, False, False)

            builders_inner.append(builder_inner)

        # add remaining sections
        for f in el[1:]:
            for builder_inner, w in zip(builders_inner, f.innerWires()):
                builder_inner.Add(w.wrapped, False, False)

        # actually build
        for builder_inner in builders_inner:
            builder_inner.Build()
            builder_inner.MakeSolid()

            bots.append(Shape(builder_inner.FirstShape()))
            tops.append(Shape(builder_inner.LastShape()))

            side_inner = Shape(builder_inner.Shape()).faces() % bots[-1] % tops[-1]
            sides.append(side_inner)

        # assemble final result using sewing
        top -= compound(tops)
        bot -= compound(bots)

        results.append(solid(side, *sides, top, bot, history=solid_hist).wrapped)
        tops_hist.append(top)
        bots_hist.append(bot)

        builders.extend(builders_inner)

    # update history if there is a result
    if results:
        _update_history(history, name, [*s, path], *builders)

        if history:
            history[-1]._last_shape = compound(tops_hist)
            history[-1]._first_shape = compound(bots_hist)
            # remapping is needed because of the additional solid call
            _remap_history_values(history, solid_hist)

    # if no faces were provided try with wires
    else:
        # construct sweeps
        for el2 in _get_wire_lists_strict(s):
            builder = _make_builder()
            builders.append(builder)

            for w in el2:
                builder.Add(w.wrapped, False, False)

            builder.Build()

            if cap:
                builder.MakeSolid()

            results.append(builder.Shape())

        _update_history(history, name, [*s, path], *builders)

    return _compound_or_shape(results)


@multidispatch
def loft(
    s: Sequence[Shape],
    cap: bool = False,
    ruled: bool = False,
    continuity: Literal["C1", "C2", "C3"] = "C2",
    parametrization: Literal["uniform", "chordal", "centripetal"] = "uniform",
    degree: int = 3,
    compat: bool = True,
    smoothing: bool = False,
    weights: tuple[float, float, float] = (1, 1, 1),
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Loft edges, wires or faces. For faces cap has no effect. Do not mix faces with other types.

    :param s: Sections to loft through, in order. Vertices are allowed as first
        or last section. Faces must have the same number of inner wires.
    :param cap: Close the ends of lofted wires to produce a solid.
    :param ruled: Connect consecutive sections with ruled (straight) surfaces
        instead of a smooth approximation.
    :param continuity: Required continuity of the approximated surface.
    :param parametrization: Parametrization used for the approximation.
    :param degree: Maximal degree of the approximated surface.
    :param compat: Check and fix the orientation and starting points of the
        sections to avoid twisting.
    :param smoothing: Use smoothing in the approximation.
    :param weights: Smoothing weights for the first derivative, curvature and
        torsion criteria.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The lofted shape.
    """

    if any(el.Faces() for el in s) and any(el.edges() and not el.Faces() for el in s):
        raise ValueError("Do not mix faces with other types")

    results: list[TopoDS_Shape] = []
    builders = []
    # for history handling
    tops_hist = []
    bots_hist = []
    solid_hist = History()

    def _make_builder(cap: bool) -> BRepOffsetAPI_ThruSections:
        rv = BRepOffsetAPI_ThruSections(cap, ruled)
        rv.SetMaxDegree(degree)
        rv.CheckCompatibility(compat)
        rv.SetContinuity(_to_geomabshape(continuity))
        rv.SetParType(_to_parametrization(parametrization))
        rv.SetSmoothing(smoothing)
        rv.SetCriteriumWeight(*weights)

        return rv

    # try to construct lofts using faces
    for el in _get_face_lists(s):
        # build outer part
        builder = _make_builder(True)
        builders.append(builder)

        # used to check if building inner parts makes sense
        has_vertex = False

        for f in el:
            if isinstance(f, Face):
                builder.AddWire(f.outerWire().wrapped)
            else:
                builder.AddVertex(f.wrapped)
                has_vertex = True

        builder.Build()
        builder.Check()

        # build inner parts
        builders_inner = []
        tops = []
        bots = []
        sides = []

        # extract the outer side and initial cap
        bot = Shape(builder.FirstShape()) if builder.FirstShape() else compound()
        top = Shape(builder.LastShape()) if builder.LastShape() else compound()
        side = Shape(builder.Shape()).faces() % bot % top

        # only initialize inner builders if no vertex was encountered
        if not has_vertex:
            # initialize builders
            for w in tcast(Face, el[0]).innerWires():
                builder_inner = _make_builder(True)

                builder_inner.AddWire(w.wrapped)
                builders_inner.append(builder_inner)

            # add remaining sections
            for f in el[1:]:
                for builder_inner, w in zip(
                    builders_inner, tcast(Face, f).innerWires()
                ):
                    builder_inner.AddWire(w.wrapped)

        # actually build
        for builder_inner in builders_inner:
            builder_inner.Build()
            builder_inner.Check()

            bots.append(Shape(builder_inner.FirstShape()))
            tops.append(Shape(builder_inner.LastShape()))

            side_inner = Shape(builder_inner.Shape()).faces() % bots[-1] % tops[-1]
            sides.append(side_inner)

        # assemble final result using sewing
        top -= compound(tops)
        bot -= compound(bots)

        results.append(solid(side, *sides, top, bot, history=solid_hist).wrapped)
        tops_hist.append(top)
        bots_hist.append(bot)

    if results:
        _update_history(history, name, s, *builders, *builders_inner)

        if history:
            history[-1]._last_shape = compound(tops_hist)
            history[-1]._first_shape = compound(bots_hist)
            # remapping is needed because of the additional solid call
            _remap_history_values(history, solid_hist)

    # otherwise construct using wires
    else:
        for el2 in _get_wire_lists(s):
            builder = _make_builder(cap)
            builders.append(builder)

            for w2 in el2:
                if isinstance(w2, Wire):
                    builder.AddWire(w2.wrapped)
                else:
                    builder.AddVertex(w2.wrapped)

            builder.Build()
            builder.Check()

            results.append(builder.Shape())

        _update_history(history, name, list(s), *builders)

    return _compound_or_shape(results)


@multidispatch
def loft(
    s1: Shape,
    s2: Shape,
    *s: Shape,
    cap: bool = False,
    ruled: bool = False,
    continuity: Literal["C1", "C2", "C3"] = "C2",
    parametrization: Literal["uniform", "chordal", "centripetal"] = "uniform",
    degree: int = 3,
    compat: bool = True,
    smoothing: bool = False,
    weights: tuple[float, float, float] = (1, 1, 1),
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Loft edges, wires or faces given as separate arguments. See the sequence
    overload.
    """

    return loft(
        [s1, s2, *s],
        cap,
        ruled,
        continuity,
        parametrization,
        degree,
        compat,
        smoothing,
        weights,
        history,
        name,
    )


@multidispatch
def project(
    s: Shape,
    base: Shape,
    continuity: Literal["C1", "C2", "C3"] = "C2",
    degree: int = 3,
    maxseg: int = 30,
    tol: float = 1e-4,
) -> Shape:
    """
    Project s onto base using normal projection.

    :param s: Edges or wires to project.
    :param base: Shape to project onto.
    :param continuity: Required continuity of the projected curves.
    :param degree: Maximal degree of the projected curves.
    :param maxseg: Maximal number of segments of the projected curves.
    :param tol: 3D tolerance of the projection.
    :return: The projected edges or wires.
    """

    bldr = BRepAlgo_NormalProjection(base.wrapped)
    bldr.SetParams(tol, tol ** (2 / 3), _to_geomabshape(continuity), degree, maxseg)

    for el in _get_wires(s):
        bldr.Add(el.wrapped)

    bldr.Build()

    return _compound_or_shape(bldr.Projection())


@multidispatch
def project(s: Shape, base: Shape, direction: VectorLike,) -> Shape:
    """
    Project s onto base using cylindrical projection.

    :param s: Edges, or a shape containing edges, to project.
    :param base: Shape to project onto.
    :param direction: Projection direction.
    :return: The projected edges or wires. Every intersection with ``base`` is
        included, e.g. both the front and the back of a solid.
    """

    results = []

    for el in _get_edges(s):
        bldr = BRepProj_Projection(el.wrapped, base.wrapped, Vector(direction).toDir())

        while bldr.More():
            results.append(_compound_or_shape(bldr.Current()))
            bldr.Next()

    return _normalize(compound(results))


_offset_kind_dict = {
    "arc": GeomAbs_JoinType.GeomAbs_Arc,
    "intersection": GeomAbs_JoinType.GeomAbs_Intersection,
}


@multidispatch
def hollow(
    s: Shape,
    faces: Shape | None,
    t: float,
    tol: float = 1e-3,
    kind: Literal["arc", "intersection"] = "intersection",
    history: History | None = None,
    name: str | None = None,
):
    """
    Make a hollow solid by removing faces and applying thickness t.

    :param s: Solid to hollow.
    :param faces: Faces of ``s`` to remove, or None to build a closed hollow
        solid with an internal void.
    :param t: Wall thickness. Positive values add material outside of ``s``,
        negative values inside.
    :param tol: Offset tolerance.
    :param kind: How the offset faces are joined at edges: with arcs or by
        intersection.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The hollow solid.
    """

    bldr = BRepOffsetAPI_MakeThickSolid()
    _faces = (
        _shapes_to_toptools_list(faces.Faces()) if faces else TopTools_ListOfShape()
    )

    bldr.MakeThickSolidByJoin(
        s.solid().wrapped,
        _faces,
        t,
        tol,
        Intersection=True,
        Join=_offset_kind_dict[kind],
    )
    bldr.Build()

    rv = _compound_or_shape(bldr.Shape())

    # if no faces provided a watertight solid will be constructed
    if faces is None:
        sh1 = rv.shell().wrapped
        sh2 = s.shell().wrapped

        # sh1 can be outer or inner shell depending on the thickness sign
        if t > 0:
            sol = BRepBuilderAPI_MakeSolid(sh1, sh2)
        else:
            sol = BRepBuilderAPI_MakeSolid(sh2, sh1)

        # fix needed for the orientations
        rv = _compound_or_shape(sol.Shape()).fix()

    _update_history(history, name, [s], bldr)

    return rv


@multidispatch
def hollow(
    s: Shape,
    t: float,
    tol: float = 1e-3,
    kind: Literal["arc", "intersection"] = "intersection",
    history: History | None = None,
    name: str | None = None,
) -> Solid:
    """
    Make a closed hollow solid with an internal void. See the first overload.
    """

    return hollow(s, None, t, tol, kind, history, name)


def _update_prism_history(
    ctx: Shape,
    base: Shape | None,
    faces: Shape,
    t: Real | Shape | tuple[Shape, Shape] | None,
    s_tmp: TopoDS_Shape,
    history: History | None,
    name: str | None,
    builders: Sequence[BuilderType],
) -> Shape:
    """
    Helper for prism history handling.
    """

    _tracked = [ctx, faces]
    if isinstance(t, Shape):
        _tracked.append(t)
    elif isinstance(t, tuple):
        _tracked.extend(t)

    if base is not None:
        _tracked.append(base)

    _update_history(history, name, _tracked, *builders)

    rv = _compound_or_shape(s_tmp)

    #  add last if extruding upto
    if isinstance(t, Shape) and history is not None:
        op = history[-1]
        if op._last_shape.size() == 0:
            op._last_shape = op.modified(t)

    return rv


@multidispatch
def prism(
    ctx: Shape,
    base: Shape | None,
    faces: Shape,
    t: Real | Shape | tuple[Shape, Shape] | None,
    angle: Real = 0.0,
    additive: bool = True,
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Build a drafted prismatic feature that can be additive or subtractive.

    Each profile face is extruded along its normal.

    :param ctx: Shape to which the feature is added or from which it is cut.
    :param base: Face of ``ctx`` on which the profiles lie, or None.
    :param faces: Profile faces, or a shape containing them.
    :param t: Extent of the feature: a distance, a face to extrude up to, a
        pair of faces to extrude from and to, or None to go through all of
        ``ctx``.
    :param angle: Draft angle in degrees.
    :param additive: Fuse the feature with ``ctx`` if True, cut it otherwise.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The modified shape.
    """

    builders = []

    s_tmp = ctx.wrapped

    for f in _get_faces(faces):
        bldr: BRepFeat_MakePrism | BRepFeat_MakeDPrism
        # if taper is requested, use the dprism builder
        if angle != 0:
            bldr = BRepFeat_MakeDPrism(
                s_tmp,
                f.wrapped,
                base.face().wrapped if base else TopoDS_Face(),
                radians(angle),
                additive,
                False,
            )
        # otherwise use the prism builder to get cleaner topologies
        else:
            bldr = BRepFeat_MakePrism(
                s_tmp,
                f.wrapped,
                base.face().wrapped if base else TopoDS_Face(),
                f.normalAt().toDir(),
                additive,
                False,
            )

        builders.append(bldr)

        # dispatch on thickness type
        if isinstance(t, Shape):
            bldr.Perform(t.face().wrapped)
        elif isinstance(t, tuple):
            bldr.Perform(t[0].face().wrapped, t[1].face().wrapped)
        elif t is None:
            bldr.PerformThruAll()
        else:
            bldr.Perform(t)

        s_tmp = bldr.Shape()

    return _update_prism_history(ctx, base, faces, t, s_tmp, history, name, builders)


@multidispatch
def prism(
    ctx: Shape,
    base: Shape | None,
    faces: Shape,
    t: Real | Shape | tuple[Shape, Shape] | None,
    dir: VectorLike,
    additive: bool = True,
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Build a (potentially tilted) prismatic feature that can be additive or subtractive.

    :param ctx: Shape to which the feature is added or from which it is cut.
    :param base: Face of ``ctx`` on which the profiles lie, or None.
    :param faces: Profile faces, or a shape containing them.
    :param t: Extent of the feature: a distance, a face to extrude up to, a
        pair of faces to extrude from and to, or None to go through all of
        ``ctx``.
    :param dir: Extrusion direction.
    :param additive: Fuse the feature with ``ctx`` if True, cut it otherwise.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The modified shape.
    """

    builders = []

    s_tmp = ctx.wrapped

    for f in _get_faces(faces):
        bldr = BRepFeat_MakePrism(
            s_tmp,
            f.wrapped,
            base.face().wrapped if base else TopoDS_Face(),
            Vector(dir).toDir(),
            additive,
            False,
        )

        builders.append(bldr)

        # dispatch on thickness type
        if isinstance(t, Shape):
            bldr.Perform(t.face().wrapped)
        elif isinstance(t, tuple):
            bldr.Perform(t[0].face().wrapped, t[1].face().wrapped)
        elif t is None:
            bldr.PerformThruAll()
        else:
            bldr.Perform(t)

        s_tmp = bldr.Shape()

    return _update_prism_history(ctx, base, faces, t, s_tmp, history, name, builders)


@multidispatch
def draft(
    ctx: Shape,
    base: Shape,
    faces: Shape,
    angle: Real,
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Add a draft angle to the specified faces.

    :param ctx: Shape to modify.
    :param base: Planar face defining the neutral plane; its normal is the pull
        direction.
    :param faces: Faces of ``ctx`` to draft, or a shape containing them.
    :param angle: Draft angle in degrees.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The modified shape.
    :raises ValueError: If a face cannot be drafted.
    """

    base_face = base.face()
    n_dir = base_face.normalAt().toDir()
    base_pln = base_face.toPln()

    bldr = BRepOffsetAPI_DraftAngle(ctx.wrapped)

    for f in _get_faces(faces):
        bldr.Add(f.wrapped, n_dir, radians(angle), base_pln)

        if not bldr.AddDone():
            raise ValueError(f"Face {f} cannot be used in a draft operation.")

    bldr.Build()

    _update_history(history, name, [ctx], bldr)

    return _compound_or_shape(bldr.Shape())


@multidispatch
def draft(
    ctx: Shape,
    base: Shape,
    faces: Shape,
    dir: VectorLike,
    angle: Real,
    history: History | None = None,
    name: str | None = None,
) -> Shape:
    """
    Add a draft angle to the specified faces using an explicit pull direction.

    :param ctx: Shape to modify.
    :param base: Planar face defining the neutral plane.
    :param faces: Faces of ``ctx`` to draft, or a shape containing them.
    :param dir: Pull direction.
    :param angle: Draft angle in degrees.
    :param history: If given, the operation is recorded in this history.
    :param name: Name under which the operation is recorded in ``history``.
    :return: The modified shape.
    :raises ValueError: If a face cannot be drafted.
    """

    base_face = base.face()
    n_dir = Vector(dir).toDir()
    base_pln = base_face.toPln()

    bldr = BRepOffsetAPI_DraftAngle(ctx.wrapped)

    for f in _get_faces(faces):
        bldr.Add(f.wrapped, n_dir, radians(angle), base_pln)

        if not bldr.AddDone():
            raise ValueError(f"Face {f} cannot be used in a draft operation.")

    bldr.Build()

    _update_history(history, name, [ctx], bldr)

    return _compound_or_shape(bldr.Shape())


# %% diagnostics


def check(
    s: Shape,
    results: list[tuple[list[Shape], Any]] | None = None,
    tol: float | None = None,
    verbose: bool = True,
) -> bool:
    """
    Check if a shape is valid.

    :param s: Shape to check.
    :param results: If given, this list is cleared and filled with
        ``(faulty subshapes, status)`` tuples, one per detected problem.
    :param tol: Fuzzy tolerance.
    :param verbose: Emit a warning for each detected problem.
    :return: True if the shape is valid.
    """

    analyzer = BRepAlgoAPI_Check(s.wrapped)
    analyzer.SetRunParallel(True)
    analyzer.SetUseOBB(True)

    analyzer.Perform()

    rv = analyzer.IsValid()

    if tol:
        analyzer.SetFuzzyValue(tol)

    # generate warnings, output detailed results if requested
    if results is not None:
        results.clear()

    for r in analyzer.Result():
        res = (_toptools_list_to_shapes(r.GetFaultyShapes1()), r.GetCheckStatus())
        msg = f"\n\tCheck failed.\n\tSubshapes: {res[0]} \n\tStatus: {res[1]}"

        if verbose:
            warn(msg)

        if results is not None:
            results.append(res)

    return rv


def isSubshape(s1: Shape, s2: Shape) -> bool:
    """
    Check if s1 is a subshape of s2.

    :param s1: Candidate subshape.
    :param s2: Shape to search in.
    :return: True if ``s1`` is contained in the topology of ``s2``.
    """

    shape_map = TopTools_IndexedDataMapOfShapeListOfShape()

    TopExp.MapShapesAndAncestors_s(
        s2.wrapped, shapetype(s1.wrapped), inverse_shape_LUT[s2.ShapeType()], shape_map
    )

    return shape_map.Contains(s1.wrapped)


# %% properties


def closest(s1: Shape, s2: Shape) -> tuple[Vector, Vector]:
    """
    Closest points between two shapes.

    :param s1: First shape.
    :param s2: Second shape.
    :return: The closest point on ``s1`` and the closest point on ``s2``.
    """
    # configure
    ext = BRepExtrema_DistShapeShape()
    ext.SetMultiThread(True)

    # load shapes
    ext.LoadS1(s1.wrapped)
    ext.LoadS2(s2.wrapped)

    # perform
    assert ext.Perform()

    return Vector(ext.PointOnShape1(1)), Vector(ext.PointOnShape2(1))


@dataclass(frozen=True)
class HLRResult:
    """
    Result of a hidden-line-removal projection.

    The returned plane describes the 2D projection coordinate system:

    * ``plane.xDir`` is screen +X/right in world coordinates.
    * ``plane.yDir`` is screen +Y/up in world coordinates.
    * ``plane.zDir`` is the projection direction/view-plane normal.
    """

    visible: Compound
    hidden: Compound
    plane: Plane


def hlr(
    s: Shape,
    dir: VectorLike,
    pnt: VectorLike = (0, 0, 0),
    up: VectorLike | None = None,
    focus: float | None = None,
) -> HLRResult:
    """
    Project a shape onto a plane and perform hidden-line removal. Useful for
    generating views for technical drawings.

    ``dir`` defines the projection plane's normal, and ``pnt`` defines its origin.
    Orthographic projection is used by default; supplying ``focus`` enables
    perspective projection.

    :param s: Shape to project.
    :param dir: Projection direction and normal of the projection plane.
    :param pnt: Origin of the projection plane.
    :param up: Preferred positive Y direction of the projected view. If omitted,
        OCCT chooses the in-plane orientation.
    :param focus: Focal distance for perspective projection. If omitted,
        orthographic projection is used.
    :return: Visible and hidden projected edges together with the projection
        plane.
    :raises ValueError: If ``dir`` or ``up`` is zero, or if ``up`` is parallel
        to ``dir``.
    """
    hlr = HLRBRep_Algo()
    hlr.Add(s.wrapped)

    origin = Vector(pnt)
    normal = Vector(dir)

    if normal.Length == 0.0:
        raise ValueError("dir must be nonzero")

    normal = normal.normalized()

    if up is None:
        coordinate_system = gp_Ax2(origin.toPnt(), normal.toDir())
        plane = Plane(
            origin, xDir=Vector(coordinate_system.XDirection()), normal=normal
        )
    else:
        up_dir = Vector(up)

        if up_dir.Length == 0.0:
            raise ValueError("up must be nonzero")

        up_dir = up_dir.normalized()
        x_dir = up_dir.cross(normal)

        if x_dir.Length < 1e-6:
            raise ValueError("up must not be parallel to dir")

        x_dir = x_dir.normalized()
        plane = Plane(origin, xDir=x_dir, normal=normal)
        coordinate_system = gp_Ax2(
            plane.origin.toPnt(), plane.zDir.toDir(), plane.xDir.toDir()
        )

    if focus is not None:
        projector = HLRAlgo_Projector(coordinate_system, focus)
    else:
        projector = HLRAlgo_Projector(coordinate_system)

    hlr.Projector(projector)
    hlr.Update()
    hlr.Hide()

    hlr_shapes = HLRBRep_HLRToShape(hlr)

    visible = []

    visible_sharp_edges = hlr_shapes.VCompound()
    if not visible_sharp_edges.IsNull():
        visible.append(visible_sharp_edges)

    visible_smooth_edges = hlr_shapes.Rg1LineVCompound()
    if not visible_smooth_edges.IsNull():
        visible.append(visible_smooth_edges)

    visible_contour_edges = hlr_shapes.OutLineVCompound()
    if not visible_contour_edges.IsNull():
        visible.append(visible_contour_edges)

    hidden = []

    hidden_sharp_edges = hlr_shapes.HCompound()
    if not hidden_sharp_edges.IsNull():
        hidden.append(hidden_sharp_edges)

    hidden_contour_edges = hlr_shapes.OutLineHCompound()
    if not hidden_contour_edges.IsNull():
        hidden.append(hidden_contour_edges)

    # Fix the underlying geometry - otherwise we will get segfaults
    for el in visible:
        BRepLib.BuildCurves3d_s(el, TOLERANCE)
    for el in hidden:
        BRepLib.BuildCurves3d_s(el, TOLERANCE)

    # Extract edges
    visible_edges = compound(_compound_or_shape(visible).Edges())
    hidden_edges = compound(_compound_or_shape(hidden).Edges())

    return HLRResult(visible_edges, hidden_edges, plane)
