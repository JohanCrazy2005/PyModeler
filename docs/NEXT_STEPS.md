# Immediate Next Steps

Updated after adding morph and facing rectangular pocket strategies.

## Just Completed
- Implemented facing (zigzag with overshoot for full coverage) and morph (polar spiral scaled to rectangular boundary, linear radial pitch) strategies in `pocket_strategies.py`.
- `emit_rectangular_fill` and `estimate_fill_length` now handle "facing" and "morph".
- Schema already listed these strategies; ToolpathJob.generate uses them directly.
- Added `tests/test_morph_facing_pocket.py`; all pocket tests pass.

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Adaptive stepover path geometry (variable stepover based on curvature or remaining stock).
- G41/G42 wear / compensation modes fully wired into emission (currently schema-supported).
- Optional: expose strategy + climb/conventional in Multi-Setup / toolpath UI dialogs.

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- All six schema strategies (concentric, zigzag, spiral, archimedean, morph, facing) now emit usable paths.
- Application remains runnable: `python -m pymodeler`.
