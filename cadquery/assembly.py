from functools import reduce
from typing import (
    Union,
    Optional,
    List,
    Dict,
    Any,
    overload,
    Tuple,
    Iterator,
    cast,
    get_args,
)
from typing_extensions import Literal, Self
from uuid import uuid1 as uuid
from warnings import warn
from itertools import chain

from .cq import Workplane
from .occ_impl.shapes import (
    Shape,
    Compound,
    isSubshape,
    compound,
    GlueLiteral,
    imprint,
    History,
)
from .occ_impl.geom import Location
from .occ_impl.assembly import Color, Material
from .occ_impl.solver import (
    ConstraintKind,
    ConstraintSolver,
    ConstraintSpec as Constraint,
    UnaryConstraintKind,
    BinaryConstraintKind,
)
from .occ_impl.importers.assembly import importStep as _importStep, importXbf, importXml

from .types import UnitLiterals, STEPExportModeLiterals

from .selectors import _expression_grammar as _selector_grammar
from .utils import deprecate, BiDict, instance_of

# type definitions
AssemblyObjects = Union[Shape, Workplane, None]
ImportLiterals = Literal["STEP", "XML", "XBF"]
ExportLiterals = Literal["STEP", "XML", "XBF", "GLTF", "VTKJS", "VRML", "STL"]

PATH_DELIM = "/"

# entity selector grammar definition


def _define_grammar():

    from pyparsing import (
        Literal as Literal,
        Word,
        Optional,
        alphas,
        alphanums,
        DelimitedList,
    )

    Separator = Literal("@").suppress()
    TagSeparator = Literal("?").suppress()

    Name = DelimitedList(
        Word(alphas, alphanums + "_"), PATH_DELIM, combine=True
    ).set_results_name("name")
    Tag = Word(alphas, alphanums + "_").set_results_name("tag")
    Selector = _selector_grammar.set_results_name("selector")

    SelectorType = (
        Literal("solids") | Literal("faces") | Literal("edges") | Literal("vertices")
    ).set_results_name("selector_kind")

    return (
        Name
        + Optional(TagSeparator + Tag)
        + Optional(Separator + SelectorType + Separator + Selector)
    )


_grammar = _define_grammar()


def _ensure_material(material):
    """
    Convert string to Material if needed.
    """
    return Material(material) if isinstance(material, str) else material


class Assembly(object):
    """Nested assembly of Workplane and Shape objects defining their relative positions."""

    loc: Location
    name: str
    color: Optional[Color]
    material: Optional[Material]
    metadata: Dict[str, Any]

    obj: AssemblyObjects
    parent: Optional["Assembly"]
    children: List["Assembly"]

    objects: Dict[str, "Assembly"]
    constraints: List[Constraint]

    imprinted: bool
    imprintingMode: GlueLiteral

    # Allows metadata to be stored for exports
    _subshape_names: BiDict[Shape, str]
    _subshape_colors: BiDict[Shape, Color]
    _subshape_layers: BiDict[Shape, str]

    _solve_result: Optional[Dict[str, Any]]

    def __init__(
        self,
        obj: AssemblyObjects = None,
        loc: Optional[Location] = None,
        name: Optional[str] = None,
        color: Optional[Color] = None,
        material: Optional[Material] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """
        construct an assembly

        :param obj: root object of the assembly (default: None)
        :param loc: location of the root object (default: None, interpreted as identity transformation)
        :param name: unique name of the root object (default: None, resulting in an UUID being generated)
        :param color: color of the added object (default: None)
        :param material: material (for visual and/or physical properties) of the added object (default: None)
        :param metadata: a store for user-defined metadata (default: None)
        :return: An Assembly object.


        To create an empty assembly use::

            assy = Assembly(None)

        To create one constraint a root object::

            b = Workplane().box(1, 1, 1)
            assy = Assembly(b, Location(Vector(0, 0, 1)), name="root")

        """

        self.obj = obj
        self.loc = loc if loc else Location()
        self.name = name if name else str(uuid())
        self.color = color if color else None
        self.material = material if material else None
        self.metadata = metadata if metadata else {}
        self.parent = None

        self.children = []
        self.constraints = []
        self.objects = {self.name: self}

        self.imprinted = False
        self.imprintingMode = None

        self._solve_result = None

        self._subshape_names = BiDict()
        self._subshape_colors = BiDict()
        self._subshape_layers = BiDict()

    def _copy(self) -> "Assembly":
        """
        Make a deep copy of an assembly
        """

        rv = self.__class__(
            self.obj, self.loc, self.name, self.color, self.material, self.metadata
        )

        rv._subshape_colors = BiDict(self._subshape_colors)
        rv._subshape_names = BiDict(self._subshape_names)
        rv._subshape_layers = BiDict(self._subshape_layers)

        for ch in self.children:
            ch_copy = ch._copy()
            ch_copy.parent = rv

            rv.children.append(ch_copy)
            rv.objects[ch_copy.name] = ch_copy
            rv.objects.update(
                (f"{ch_copy.name}/{k}", v)
                for k, v in ch_copy.objects.items()
                if k != ch_copy.name
            )

        return rv

    @overload
    def add(
        self,
        obj: "Assembly",
        loc: Optional[Location] = None,
        name: Optional[str] = None,
        color: Optional[Color] = None,
        material: Optional[Union[Material, str]] = None,
    ) -> Self:
        """
        Add a subassembly to the current assembly.

        :param obj: subassembly to be added
        :param loc: location of the root object (default: None, resulting in the location stored in
          the subassembly being used)
        :param name: unique name of the root object (default: None, resulting in the name stored in
          the subassembly being used)
        :param color: color of the added object (default: None, resulting in the color stored in the
          subassembly being used)
        """
        ...

    @overload
    def add(
        self,
        obj: AssemblyObjects,
        loc: Optional[Location] = None,
        name: Optional[str] = None,
        color: Optional[Color] = None,
        material: Optional[Union[Material, str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Self:
        """
        Add a subassembly to the current assembly with explicit location and name.

        :param obj: object to be added as a subassembly
        :param loc: location of the root object (default: None, interpreted as identity
          transformation)
        :param name: unique name of the root object (default: None, resulting in an UUID being
          generated)
        :param color: color of the added object (default: None)
        :param material: material (for visual and/or physical properties) of the added object
          (default: None)
        :param metadata: a store for user-defined metadata (default: None)
        """
        ...

    def add(self, arg, **kwargs):
        """
        Add a subassembly to the current assembly.
        """

        if isinstance(arg, Assembly):

            # enforce unique names
            name = kwargs["name"] if kwargs.get("name") else arg.name
            if name in self.objects:
                raise ValueError(
                    f"Unique name is required. {name} is already in the assembly"
                )

            subassy = arg._copy()

            subassy.loc = kwargs["loc"] if kwargs.get("loc") else arg.loc
            subassy.name = kwargs["name"] if kwargs.get("name") else arg.name
            subassy.color = kwargs["color"] if kwargs.get("color") else arg.color
            subassy.material = _ensure_material(
                kwargs["material"] if kwargs.get("material") else arg.material
            )
            subassy.metadata = (
                kwargs["metadata"] if kwargs.get("metadata") else arg.metadata
            )

            subassy.parent = self

            self.children.append(subassy)
            flattened = subassy._flatten()
            self.objects.update(flattened)
            self._update_parents_add(flattened)

            self.imprinted = False

        else:
            # Convert the material string to a Material object, if needed
            if "material" in kwargs:
                kwargs["material"] = _ensure_material(kwargs["material"])

            assy = self.__class__(arg, **kwargs)
            assy.parent = self

            self.add(assy)

        return self

    def _update_parents_add(self, flattened):
        """
        Helper for updating objects field of each parent.
        """

        if (parent := self.parent) :
            flattened = {f"{self.name}{PATH_DELIM}{k}": v for k, v in flattened.items()}

            parent.objects.update(flattened)
            parent.imprinted = False

            parent._update_parents_add(flattened)

    def remove(self, name: str) -> "Assembly":
        """
        Remove a part/subassembly from the current assembly.

        :param name: Name of the part/subassembly to be removed
        :return: The modified assembly

        *NOTE* This method can cause problems with deeply nested assemblies and does not remove
        constraints associated with the removed part/subassembly.
        """

        # Make sure the part/subassembly is actually part of the assembly
        if name not in self.objects:
            raise ValueError(f"No object with name '{name}' found in the assembly")

        # Get the part/assembly to be removed
        to_remove = self.objects[name]

        if to_remove.parent is None:
            raise ValueError(f"{name} is a top level assembly and cannot be removed")

        parent = cast(Assembly, to_remove.parent)
        objects = parent.objects

        # Remove the part/assembly from the parent's children list
        parent.children.remove(to_remove)

        # Remove the part and all its descendants from the objects dictionary
        descendant_names = tuple(to_remove._flatten().keys())
        for name in descendant_names:
            objects.pop(name)

        # Update the parent reference
        to_remove.parent = None

        # Update all ancestors
        parent._update_parents_remove(descendant_names)

        return self

    def _update_parents_remove(self, names: tuple[str, ...]):
        """
        Helper for removing key references from nested assemblies.
        """

        if (parent := self.parent) :
            names = tuple(f"{self.name}{PATH_DELIM}{name}" for name in names)

            objects = parent.objects
            for n in names:
                objects.pop(n)

            parent._update_parents_remove(names)

    def _query(self, q: str) -> Tuple[str, Optional[Shape]]:
        """
        Execute a selector query on the assembly.
        The query is expected to be in the following format:

            name[?tag][@kind@args]

        valid example include:

            obj_name @ faces @ >Z
            obj_name?tag1@faces@>Z
            obj_name ? tag
            obj_name

        """

        tmp: Workplane
        res: Workplane

        query = _grammar.parse_string(q, True)
        name: str = query.name

        obj = self.objects[name].obj

        if isinstance(obj, Workplane) and query.tag:
            tmp = obj._getTagged(query.tag)
        elif isinstance(obj, (Workplane, Shape)):
            tmp = Workplane().add(obj)
        else:
            raise ValueError("Workplane or Shape required to define a constraint")

        if query.selector:
            res = getattr(tmp, query.selector_kind)(query.selector)
        else:
            res = tmp

        val = res.val()

        return name, val if isinstance(val, Shape) else None

    def _subloc(self, name: str) -> Tuple[Location, str]:
        """
        Calculate relative location of an object in a subassembly.

        Returns the relative positions as well as the name of the top assembly.
        """

        rv = Location()
        obj = self.objects[name]
        name_out = name

        if obj not in self.children and obj is not self:
            locs = []
            while not obj.parent is self:
                locs.append(obj.loc)
                obj = cast(Assembly, obj.parent)
                name_out = obj.name

            # This must reduce in the order of (parent, ..., child)
            rv = reduce(lambda l1, l2: l2 * l1, locs)

        return (rv, name_out)

    @overload
    def constrain(
        self, q1: str, q2: str, kind: ConstraintKind, param: Any = None
    ) -> Self:
        ...

    @overload
    def constrain(self, q1: str, kind: ConstraintKind, param: Any = None) -> Self:
        ...

    @overload
    def constrain(
        self,
        id1: str,
        s1: Shape,
        id2: str,
        s2: Shape,
        kind: ConstraintKind,
        param: Any = None,
    ) -> Self:
        ...

    @overload
    def constrain(
        self, id1: str, s1: Shape, kind: ConstraintKind, param: Any = None,
    ) -> Self:
        ...

    def constrain(self, *args, param=None):
        """
        Define a new constraint.
        """

        # dispatch on arguments
        if len(args) == 2:
            q1, kind = args
            id1, s1 = self._query(q1)
        elif len(args) == 3 and instance_of(args[1], UnaryConstraintKind):
            q1, kind, param = args
            id1, s1 = self._query(q1)
        elif len(args) == 3:
            q1, q2, kind = args
            id1, s1 = self._query(q1)
            id2, s2 = self._query(q2)
        elif len(args) == 4:
            q1, q2, kind, param = args
            id1, s1 = self._query(q1)
            id2, s2 = self._query(q2)
        elif len(args) == 5:
            id1, s1, id2, s2, kind = args
        elif len(args) == 6:
            id1, s1, id2, s2, kind, param = args
        else:
            raise ValueError(f"Incompatible arguments: {args}")

        # handle unary and binary constraints
        if instance_of(kind, UnaryConstraintKind):
            loc1, id1_top = self._subloc(id1)
            c = Constraint((id1_top,), (s1,), (loc1,), kind, param)
        elif instance_of(kind, BinaryConstraintKind):
            loc1, id1_top = self._subloc(id1)
            loc2, id2_top = self._subloc(id2)
            c = Constraint((id1_top, id2_top), (s1, s2), (loc1, loc2), kind, param)
        else:
            raise ValueError(f"Unknown constraint: {kind}")

        self.constraints.append(c)

        return self

    def solve(self, verbosity: int = 0) -> Self:
        """
        Solve the constraints.
        """

        # Get all entities and number them. First entity is marked as locked
        ents = {}

        i = 0
        locked: List[int] = []

        for c in self.constraints:
            for name in c.objects:
                if name not in ents:
                    ents[name] = i
                    i += 1
                if (c.kind == "Fixed" or name == self.name) and ents[
                    name
                ] not in locked:
                    locked.append(ents[name])

        # Lock the first occurring entity if needed.
        if not locked:
            unary_objects = [
                c.objects[0]
                for c in self.constraints
                if instance_of(c.kind, UnaryConstraintKind)
            ]
            binary_objects = [
                c.objects[0]
                for c in self.constraints
                if instance_of(c.kind, BinaryConstraintKind)
            ]
            for b in binary_objects:
                if b not in unary_objects:
                    locked.append(ents[b])
                    break

        # Lock the first occurring entity if needed.
        if not locked:
            locked.append(0)

        locs = [self.objects[n].loc for n in ents]

        # construct the constraint mapping
        constraints = []
        for c in self.constraints:
            ixs = tuple(ents[obj] for obj in c.objects)
            pods = c.toPODs()

            for pod in pods:
                constraints.append((ixs, pod))

        # check if any constraints were specified
        if not constraints:
            raise ValueError("At least one constraint required")

        # check if at least two entities are present
        if len(ents) < 2:
            raise ValueError("At least two entities need to be constrained")

        # instantiate the solver
        scale = self.toCompound().BoundingBox().DiagonalLength
        solver = ConstraintSolver(locs, constraints, locked=locked, scale=scale)

        # solve
        locs_new, self._solve_result = solver.solve(verbosity)

        # update positions

        # find the inverse root loc
        loc_root_inv = Location()

        if self.obj:
            for loc_new, n in zip(locs_new, ents):
                if n == self.name:
                    loc_root_inv = loc_new.inverse
                    break

        # update the positions
        for loc_new, n in zip(locs_new, ents):
            if n != self.name:
                self.objects[n].loc = loc_root_inv * loc_new

        # toggle imprinted field
        self._update_parents_solve()

        return self

    def _update_parents_solve(self):
        """
        Helper for updating imprinted field of each parent.
        """

        self.imprinted = False

        if (parent := self.parent) :
            parent._update_parents_solve()

    @deprecate()
    def save(
        self,
        path: str,
        exportType: Optional[ExportLiterals] = None,
        mode: STEPExportModeLiterals = "default",
        tolerance: float = 0.1,
        angularTolerance: float = 0.1,
        **kwargs,
    ) -> Self:
        """
        Save assembly to a file.

        :param path: Path and filename for writing.
        :param exportType: export format (default: None, results in format being inferred form the path)
        :param mode: STEP only - See :meth:`~cadquery.occ_impl.exporters.assembly.exportAssembly`.
        :param tolerance: the deflection tolerance, in model units. Only used for glTF, VRML. Default 0.1.
        :param angularTolerance: the angular tolerance, in radians. Only used for glTF, VRML. Default 0.1.
        :param \\**kwargs: Additional keyword arguments.  Only used for STEP, glTF and STL.
            See :meth:`~cadquery.occ_impl.exporters.assembly.exportAssembly`.
        :param ascii: STL only - Sets whether or not STL export should be text or binary
        :type ascii: bool
        """

        return self.export(
            path, exportType, mode, tolerance, angularTolerance, **kwargs
        )

    def export(
        self,
        path: str,
        exportType: Optional[ExportLiterals] = None,
        mode: STEPExportModeLiterals = "default",
        tolerance: float = 0.1,
        angularTolerance: float = 0.1,
        unit: UnitLiterals = "MM",
        outputUnit: Optional[UnitLiterals] = None,
        **kwargs,
    ) -> Self:
        """
        Save assembly to a file.

        :param path: Path and filename for writing.
        :param exportType: export format (default: None, results in format being inferred form the path)
        :param mode: STEP only - See :meth:`~cadquery.occ_impl.exporters.assembly.exportAssembly`.
        :param tolerance: the deflection tolerance, in model units. Only used for glTF, VRML. Default 0.1.
        :param angularTolerance: the angular tolerance, in radians. Only used for glTF, VRML. Default 0.1.
        :param unit: The internal unit of the model's geometry values. Only used for STEP. Default "MM".
        :type unit: UnitLiterals
        :param outputUnit: The unit to use in the STEP file header. If None, defaults to the value of ``unit``.
            Use this when you want the output file to declare a different unit than the model's internal unit,
            for example to export a MM model as a STEP file declaring meters.
        :type outputUnit: UnitLiterals or None
        :param \\**kwargs: Additional keyword arguments.  Only used for STEP, glTF and STL.
            See :meth:`~cadquery.occ_impl.exporters.assembly.exportAssembly`.
        :param ascii: STL only - Sets whether or not STL export should be text or binary
        :type ascii: bool
        """

        # Make sure the export mode setting is correct
        if mode not in get_args(STEPExportModeLiterals):
            raise ValueError(f"Unknown assembly export mode {mode} for STEP")

        from .occ_impl.exporters.assembly import (
            exportAssembly,
            exportCAF,
            exportVTKJS,
            exportVRML,
            exportGLTF,
        )

        if exportType is None:
            t = path.split(".")[-1].upper()
            if t in ("STEP", "XML", "XBF", "VRML", "VTKJS", "GLTF", "GLB", "STL"):
                exportType = cast(ExportLiterals, t)
            else:
                raise ValueError("Unknown extension, specify export type explicitly")

        if exportType == "STEP":
            exportAssembly(self, path, mode, unit, outputUnit, **kwargs)
        elif exportType == "XML":
            exportCAF(self, path, False)
        elif exportType == "XBF":
            exportCAF(self, path, True)
        elif exportType == "VRML":
            exportVRML(self, path, tolerance, angularTolerance)
        elif exportType == "GLTF" or exportType == "GLB":
            exportGLTF(self, path, None, tolerance, angularTolerance)
        elif exportType == "VTKJS":
            exportVTKJS(self, path)
        elif exportType == "STL":
            # Handle the ascii setting for STL export
            export_ascii = False
            if "ascii" in kwargs:
                export_ascii = bool(kwargs.get("ascii"))

            self.toCompound().exportStl(path, tolerance, angularTolerance, export_ascii)
        else:
            raise ValueError(f"Unknown format: {exportType}")

        return self

    @classmethod
    def importStep(cls, path: str, unit: UnitLiterals = "MM") -> Self:
        """
        Reads an assembly from a STEP file.

        :param path: Path and filename for reading.
        :param unit: The unit of measurement for the STEP file. Default "MM".
        :return: An Assembly object.
        """

        return cls.load(path, importType="STEP", unit=unit)

    @classmethod
    def load(
        cls,
        path: str,
        importType: Optional[ImportLiterals] = None,
        unit: UnitLiterals = "MM",
    ) -> Self:
        """
        Load step, xbf or xml. Only STEP supports unit conversion on loading.
        """

        if importType is None:
            t = path.split(".")[-1].upper()
            if t in ("STEP", "XML", "XBF"):
                importType = cast(ImportLiterals, t)
            else:
                raise ValueError("Unknown extension, specify import type explicitly")

        assy = cls()

        if importType == "STEP":
            _importStep(assy, path, unit)
        elif importType == "XML":
            importXml(assy, path)
        elif importType == "XBF":
            importXbf(assy, path)

        return assy

    @property
    def shapes(self) -> List[Shape]:
        """
        List of Shape objects in the .obj field
        """

        rv: List[Shape] = []

        if isinstance(self.obj, Shape):
            rv = [self.obj]
        elif isinstance(self.obj, Workplane):
            rv = [el for el in self.obj.vals() if isinstance(el, Shape)]

        return rv

    def traverse(self) -> Iterator[Tuple[str, "Assembly"]]:
        """
        Yield (name, child) pairs in a bottom-up manner
        """

        for ch in self.children:
            for el in ch.traverse():
                yield el

        yield (self.name, self)

    def _flatten(self, parents=[]):
        """
        Generate a dict with all ancestors with keys indicating parent-child relations.
        """

        rv = {}

        for ch in self.children:
            rv.update(ch._flatten(parents=parents + [self.name]))

        rv[PATH_DELIM.join(parents + [self.name])] = self

        return rv

    def __iter__(
        self,
        loc: Optional[Location] = None,
        name: Optional[str] = None,
        color: Optional[Color] = None,
        depth: int = 0,
    ) -> Iterator[Tuple[Shape, str, Location, Optional[Color]]]:
        """
        Assembly iterator yielding shapes, names, locations and colors.
        """

        if depth <= 1:
            name = self.name
        else:
            name = f"{name}/{self.name}"

        loc = loc * self.loc if loc else self.loc
        color = self.color if self.color else color

        if self.obj:
            yield self.obj if isinstance(self.obj, Shape) else Compound.makeCompound(
                s for s in self.obj.vals() if isinstance(s, Shape)
            ), name, loc, color

        for ch in self.children:
            yield from ch.__iter__(loc, name, color, depth + 1)

    def toCompound(self) -> Compound:
        """
        Returns a Compound made from this Assembly (including all children) with the
        current Locations applied. Usually this method would only be used after solving.
        """

        shapes = self.shapes
        shapes.extend((child.toCompound() for child in self.children))

        return Compound.makeCompound(shapes).locate(self.loc)

    def _repr_javascript_(self):
        """
        Jupyter 3D representation support
        """

        from .occ_impl.jupyter_tools import display

        return display(self)._repr_javascript_()

    def addSubshape(
        self,
        s: Shape,
        name: Optional[str] = None,
        color: Optional[Color] = None,
        layer: Optional[str] = None,
    ) -> "Assembly":
        """
        Handles name, color and layer metadata for subshapes.

        :param s: The subshape to add metadata to.
        :param name: The name to assign to the subshape.
        :param color: The color to assign to the subshape.
        :param layer: The layer to assign to the subshape.
        :return: The modified assembly.
        """

        # check if the subshape belongs to the stored object
        if any(isSubshape(s, obj) for obj in self.shapes):
            assy = self
        else:
            warn(
                "Current node does not contain any Shapes, searching in subnodes. In the future this will result in an error."
            )

            found = False
            for ch in self.children:
                if any(isSubshape(s, obj) for obj in ch.shapes):
                    assy = ch
                    found = True
                    break

            if not found:
                raise ValueError(
                    f"{s} is not a subshape of the current node or its children"
                )

        # Handle any metadata we were passed
        if name:
            assy._subshape_names[s] = name
        if color:
            assy._subshape_colors[s] = color
        if layer:
            assy._subshape_layers[s] = layer

        return self

    def __getitem__(self, name: str) -> Union["Assembly", Shape]:
        """
        [] based access to children.

        """

        if name in self.objects:
            return self.objects[name]
        elif name in self._subshape_names.inv:
            rv = self._subshape_names.inv[name]
            return rv[0] if len(rv) == 1 else compound(rv)

        raise KeyError

    def _ipython_key_completions_(self) -> List[str]:
        """
        IPython autocompletion helper.
        """

        return list(chain(self.objects.keys(), self._subshape_names.inv.keys()))

    def __contains__(self, name: str) -> bool:

        return name in self.objects or name in self._subshape_names.inv

    def __getattr__(self, name: str) -> Union["Assembly", Shape]:
        """
        . based access to children.
        """

        if name in self.objects:
            return self.objects[name]
        elif name in self._subshape_names.inv:
            rv = self._subshape_names.inv[name]
            return rv[0] if len(rv) == 1 else compound(rv)

        raise AttributeError(f"{name} is not an attribute of {self}")

    def __dir__(self):
        """
        Modified __dir__ for autocompletion.
        """

        return (
            list(self.__dict__)
            + list(ch.name for ch in self.children)
            + list(self._subshape_names.inv.keys())
        )

    def __getstate__(self):
        """
        Explicit getstate needed due to getattr.
        """

        return self.__dict__

    def __setstate__(self, d):
        """
        Explicit setstate needed due to getattr.
        """

        self.__dict__ = d

    def imprint(self, tol: float = 0.0, glue: GlueLiteral = "partial") -> Self:
        """
        Imprint assembly in-place.

        NB: this function will transform all non-Shape obj (e.g. Workplane) fields into
        Shape obj fields.
        """

        hist = History()

        objs = []
        names = []
        locs = []

        for obj, name, loc, _ in self:
            objs.append(obj.moved(loc))
            names.append(name)
            locs.append(loc)

        imprint(*objs, tol=tol, glue=glue, history=hist)
        op = hist[-1]

        for obj, name, loc in zip(objs, names, locs):

            obj_imp = op.modified(obj, True)

            # NB: loc.inverted() and not undoMoved() due to how imprinting bool op works
            subassy = self.objects[name]
            subassy.obj = obj_imp.moved(loc.inverted())

            # update all subshape dicts
            for subx_dict in (
                subassy._subshape_names,
                subassy._subshape_colors,
                subassy._subshape_layers,
            ):
                # key substitutions might be one-to-many
                key_subs: dict[Shape, tuple[Shape, ...]] = {}

                # collect pending substitutions
                for k in subx_dict:
                    k_moved = k.moved(loc)
                    modified = op.modified(k_moved, True)

                    # when subshape is split, compound is returned
                    if isinstance(modified, Compound):
                        key_subs[k] = tuple(modified.moved(loc.inverted()))
                    else:
                        key_subs[k] = (modified.moved(loc.inverted()),)

                # perform the substitutions
                for k, k_new in key_subs.items():
                    val = subx_dict.pop(k)

                    for el in k_new:
                        subx_dict[el] = val  # type: ignore

        self.imprinted = True
        self.imprintingMode = glue

        self._update_children_imprint(glue)

        return self

    def _update_children_imprint(self, glue: GlueLiteral):
        """
        Helper for updating imprinted/imprintingMode of children
        """

        for ch in self.children:
            if ch.imprinted == False:
                ch.imprinted = True
                ch.imprintingMode = glue

            ch._update_children_imprint(glue)


# lazy: importing these here would load vtk with cadquery
def __getattr__(name):
    if name in (
        "exportAssembly",
        "exportCAF",
        "exportVTKJS",
        "exportVRML",
        "exportGLTF",
    ):
        warn(
            f"Importing {name} from cadquery.assembly is deprecated; "
            "use Assembly.export instead",
            DeprecationWarning,
            stacklevel=2,
        )
        from .occ_impl.exporters import assembly

        return getattr(assembly, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
