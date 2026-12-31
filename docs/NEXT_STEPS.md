# Immediate Next Steps

Updated after zigzag rectangular pocket strategy + profile_side wiring.

## Just Completed
- Rectangular `ToolpathJob` supports `strategy="zigzag"` (schema already allowed it): multi-pass raster fill driven by `stepover_fraction` and tool diameter.
- `strategy="concentric"` (default) keeps the previous single inset contour loop.
- Estimated path length for zigzag scales with pass count.
- `profile_side.py` helpers (`profile_signed_area`, `reverse_profile_segments`, `resolve_offset_side`) wired into `offset_profile_segments(..., side=...)`.
- Sketch-profile G-code accepts `side=` as an alias for existing `compensation=` (left/right/climb/conventional).
- New tests in `tests/test_zigzag_pocket.py`; related CAM/profile tests pass.

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (analytic surfaces once a geometry kernel is present).
- Additional manufacturing polish: spiral / archimedean pocket strategies, adaptive stepover path geometry (not just length estimate), G41/G42 wear modes in G-code emission.
- Optional: expose climb/conventional and strategy in Multi-Setup / toolpath UI dialogs.

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have a real path generator with miter joins and compensation/side selection.
- All major data still validated against JSON schemas in schemas/.
- Application remains runnable: `python -m pymodeler`.
