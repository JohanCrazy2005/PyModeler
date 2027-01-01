"""Toolpath / CAM helpers: schema-validated ToolpathJob and MultiSetupProgram."""
from pathlib import Path as _Path
_src = (_Path(__file__).parent / "_toolpath_a.py").read_text(encoding="utf-8")
_src += (_Path(__file__).parent / "_toolpath_b.py").read_text(encoding="utf-8")
_ns = {"__name__": __name__, "__file__": __file__}
exec(compile(_src, __file__, "exec"), _ns)
for _k, _v in _ns.items():
    if not _k.startswith("_"):
        globals()[_k] = _v
del _src, _ns, _Path, _k, _v
