# Immediate Next Steps

Updated after zigzag rectangular pocket strategy wiring.

## Just Completed
- `pocket_strategies.py`: `emit_rectangular_fill` (concentric loop + zigzag raster) and `estimate_fill_length`.
- `ToolpathJob.generate` (via package init wiring) uses strategies for non-rest, non-helical jobs — `strategy="zigzag"` emits multi-pass fill driven by `stepover_fraction`.
- Schema already allowed `strategy` enum (`concentric`, `zigzag`, …); concentric remains the default single-loop path.
- Tests in `tests/test_zigzag_pocket.py` cover emit helpers, length estimate, and end-to-end G-code.

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Inline the generate wiring into `toolpath.py` (drop the package-init monkey-patch).
- Spiral / archimedean pocket strategies; adaptive stepover path geometry; G41/G42 wear modes in emission.
- Optional: expose strategy + climb/conventional in Multi-Setup / toolpath UI dialogs.

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- Application remains runnable: `python -m pymodeler`.
