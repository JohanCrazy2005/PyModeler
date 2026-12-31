# Immediate Next Steps

Updated after improving profile offset joins (miter / bevel / round).

## Just Completed
- `offset_profile_segments(..., join="miter"|"bevel"|"round", closed=...)` now produces continuous corners:
  - **miter** (default): extends/trims consecutive offset lines to their intersection point.
  - **bevel**: legacy independent-segment offset (gaps at corners).
  - **round**: inserts a simple fillet arc of radius |offset| at corners.
- `generate_sketch_profile_gcode(..., join=...)` forwards the join style and respects profile closed flags.
- New unit tests verify exact corner continuity on a closed square and that bevel still leaves gaps.
- All 14 unit tests in `tests/test_sketch_profile_toolpath.py` pass.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining + optional hatch + area labels + circle detection + overall dims remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing polish (richer rectangular pocket strategies, adaptive stepover path geometry, G41/G42 wear modes).
- Climb vs conventional side selection for profile offsets (sign of offset relative to winding).

## Notes
- CAM generation remains a 2.5D stub for rectangular ToolpathJob; sketch profiles now have a real path generator with proper miter joins.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent.
- Application remains runnable: `python -m pymodeler` (or via run_app).
