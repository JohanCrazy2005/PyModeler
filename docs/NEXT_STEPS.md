# Immediate Next Steps

Updated after inlining pocket strategy into ToolpathJob.generate.

## Just Completed
- Inlined rectangular pocket strategy wiring directly into `ToolpathJob.generate` in `toolpath.py`.
- Dropped the package-init monkey-patch from `core/__init__.py`.
- Non-rest jobs now always use `emit_rectangular_fill` / `estimate_fill_length` (zigzag or concentric) after entry (plunge or helical).
- Tests continue to pass (including `tests/test_zigzag_pocket.py`).

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Spiral / archimedean pocket strategies; adaptive stepover path geometry; G41/G42 wear modes in emission.
- Optional: expose strategy + climb/conventional in Multi-Setup / toolpath UI dialogs.

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- Application remains runnable: `python -m pymodeler`.
