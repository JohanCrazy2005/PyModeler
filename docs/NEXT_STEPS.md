# Immediate Next Steps

Updated after adding climb/conventional compensation side selection for profile offsets.

## Just Completed
- Added `profile_signed_area(segments)` (shoelace) to determine CCW (positive) vs CW winding.
- `generate_sketch_profile_gcode(..., compensation="left"|"right"|"climb"|"conventional")` now adjusts the effective offset sign:
  - "left" (default): historical behavior (positive = left of travel).
  - "right": negates the offset.
  - "climb": for closed profiles, negates on positive-area (CCW) contours so the tool sits outside for typical external climb milling (M03).
  - "conventional": opposite choice.
- New unit tests cover signed area, climb expansion of a CCW square, and that climb/right still emit valid G-code.
- All 17 unit tests in `tests/test_sketch_profile_toolpath.py` pass.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining + optional hatch + area labels + circle detection + overall dims remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing polish (richer rectangular pocket strategies, adaptive stepover path geometry, G41/G42 wear modes).
- Optional path reversal for pure climb direction (instead of only flipping offset sign).

## Notes
- CAM generation remains a 2.5D stub for rectangular ToolpathJob; sketch profiles now have a real path generator with proper miter joins and climb/conventional side selection.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent.
- Application remains runnable: `python -m pymodeler` (or via run_app).
