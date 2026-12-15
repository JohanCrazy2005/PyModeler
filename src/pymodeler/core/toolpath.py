"""Toolpath / CAM helpers."""
from __future__ import annotations
from ._tp_part0 import _PART as _P0
from ._tp_part1 import _PART as _P1
from ._tp_part2 import _PART as _P2
from ._tp_part3 import _PART as _P3
from ._tp_part4 import _PART as _P4
from ._tp_part5 import _PART as _P5
from ._tp_part6 import _PART as _P6
from ._tp_part7 import _PART as _P7
exec(compile(_P0+_P1+_P2+_P3+_P4+_P5+_P6+_P7, __file__, "exec"), globals())
