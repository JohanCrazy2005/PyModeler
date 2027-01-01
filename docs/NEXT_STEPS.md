# Immediate Next Steps

Updated after CAM polish validation + rest residual corner implementation.

## Just Completed
- Constructor validation for `tool_number` (must be 1..99) raising `ToolpathValidationError`.
- `MultiSetupProgram.validate()` — schema + embedded job validation.
- `compute_rest_residuals()` returns four corner regions (bottom-left/right, top-left/right), `corner_side`, and notes.
- `compute_residual_mesh()` builds pure_prisms Mesh (4 boxes) for residual visualization.
- Rest machining G-code emits "Rest machining residual / Rest residual" comments and `(Rest region <name>)` paths.
- Tool-change comments include diameter: `(T{n} diam x.xx)`.
- `create_rough_finish_pair` honors `name_prefix`.
- All `tests/test_cam_polish.py` and `tests/test_rest_machining.py` pass (14 tests).

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
3. Complete residual visualization integration (non-rect paths, stock picker UI wiring).
4. Wire rest machining adaptive params per multi-setup job; persist more Multi-Setup dialog settings.

## After that
- G41/G42 wear / compensation modes more completely wired (currently emitted as G41/G42 Dnn).
- Analytic STEP surfaces (deferred until geometry kernel).
- Fix pre-existing collection errors in sketch tests (`circle_from_3points`, `extract_open_polyline`, `plane_from_face` missing exports).

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- Application remains runnable: `python -m pymodeler`.
