from os import PathLike
from typing import IO, Union, Literal

ExportTarget = str | PathLike[str] | IO[bytes]
UnitLiterals = Literal["MM", "CM", "M", "KM", "INCH", "FT", "MI", "UM", "NM"]
STEPExportModeLiterals = Literal["default", "fused"]
Real = Union[int, float]
