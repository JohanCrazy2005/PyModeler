# Immediate Next Steps

Updated after adding section area computation and DXF annotations for closed section loops.

## Just Completed
- Added `_shoelace_area_2d` and `compute_section_areas` for projected closed section polylines.
- Shop-drawing DXF export now labels closed section areas (e.g. "A=4.00") on the SECTION layer.
- Area is meaningful when `section_view` is perpendicular to the section normal (mesh approximation remains).

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining + optional hatch + area labels remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing polish (toolpath improvements, multi-setup refinements beyond the dialog).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated).
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent.
- Shop-drawing sections support optional hatching of closed loops (ANSI31 on SECTION_HATCH) and now area labels.
- Multi-setup dialog supports operation type, tool number, rest machining, clear, work offsets, coolant, and G-code preview.
- Application remains runnable: `python -m pymodeler` (or via run_app).
