# Immediate Next Steps

Updated after wiring `ShopDrawingExportDialog` into the Manufacturing menu of `MainWindow`.

## Just Completed
- Restored full `MainWindow` (Create + Manufacturing handlers) and wired Shop Drawing Export action + handler.
- Manufacturing menu now has Stock Picker, Joinery Rules, Nesting Preview, and Shop Drawing Export.
- Updated menu tests to assert the new action.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining + optional hatch remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing polish (toolpath improvements, multi-setup refinements).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated).
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent.
- Shop-drawing sections support optional hatching of closed loops (ANSI31 on SECTION_HATCH).
- Application remains runnable: `python -m pymodeler` (or via run_app).
