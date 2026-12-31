# Immediate Next Steps

Updated after adding near-circular loop detection to projected section DXF export.

## Just Completed
- Projected sections now detect approximately circular closed loops (centroid + mean-radius fit with relative tolerance) and emit a true DXF CIRCLE entity on the SECTION layer instead of only a polyline.
- Area labels for those loops use exact π·r². Hatch boundary still uses the original polyline points for compatibility.
- New unit tests cover circle acceptance/rejection and a cylinder mid-section producing a CIRCLE of the expected radius.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining + optional hatch + area labels + circle detection remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing polish (toolpath improvements, multi-setup refinements beyond the dialog).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated).
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent.
- Shop-drawing sections support optional hatching of closed loops (ANSI31 on SECTION_HATCH), area labels, and now near-circular CIRCLE entities.
- Multi-setup dialog supports operation type, tool number, rest machining, clear, work offsets, coolant, G-code preview, and direct save to file.
- Application remains runnable: `python -m pymodeler` (or via run_app).
