# Immediate Next Steps

Updated after climb / conventional side selection for profile offsets.

## Just Completed
- Profile offset and sketch-profile G-code now accept `side="left"|"right"|"climb"|"conventional"`.
- Closed profiles under climb/conventional are normalized to CCW winding before the offset is applied.
- `climb` keeps left-of-travel meaning of the offset sign; `conventional` flips to right-of-travel.
- Helpers: `profile_signed_area`, `reverse_profile_segments`, `resolve_offset_side` in `sketch_profile_cam.py`.
- Unit tests cover winding detection, climb on CW input, conventional vs left/right, and G-code path divergence.
- All 20 unit tests in `tests/test_sketch_profile_toolpath.py` pass.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining + optional hatch + area labels + circle detection + overall dims remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing polish (richer rectangular pocket strategies, adaptive stepover path geometry, G41/G42 wear modes).
- Optional: expose climb/conventional in the Multi-Setup / toolpath UI dialogs.

## Notes
- CAM generation remains a 2.5D stub for rectangular ToolpathJob; sketch profiles now have a real path generator with miter joins and climb/conventional side selection.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent.
- Application remains runnable: `python -m pymodeler` (or via run_app).
