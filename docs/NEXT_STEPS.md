# Immediate Next Steps

Updated after implementing sketch-driven profile toolpaths (lines + arcs, offset, tangent lead-in/out, R/IJK arcs, multi-profile).

## Just Completed
- `extract_profile_segments(sketch)` builds ordered line/arc segment lists from closed loops and arc+line connectivity.
- `offset_profile_segments(segments, offset)` applies a simple parallel offset (line normals + arc radius adjust).
- `generate_sketch_profile_gcode(...)` emits 2.5D profile G-code with:
  - optional tool-radius-style offset
  - optional tangent lead-in / lead-out arcs (`lead_in_radius` / `lead_out_radius` + sweep)
  - selectable lead arc direction (`lead_arc_cmd` G02/G03)
  - arc format R (default) or IJK
  - multi-profile support (separate plunge/retract per closed loop)
- All 11 unit tests in `tests/test_sketch_profile_toolpath.py` pass.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining + optional hatch + area labels + circle detection + overall dims remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing polish (richer rectangular pocket strategies, adaptive stepover path geometry, G41/G42 wear modes).
- Improve offset joins (fillet/miter at segment corners) and climb/conventional side selection for profile offsets.

## Notes
- CAM generation remains a 2.5D stub for rectangular ToolpathJob; sketch profiles now have a real path generator.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent.
- Application remains runnable: `python -m pymodeler` (or via run_app).
