# Immediate Next Steps

Updated after wiring `MultiSetupDialog` into the Manufacturing menu of `MainWindow`.

## Just Completed
- Wired Multi-Setup Program action + handler into Manufacturing menu (`show_multi_setup_dialog`).
- Manufacturing menu now has Stock Picker, Joinery Rules, Nesting Preview, Shop Drawing Export, and Multi-Setup Program.
- Updated menu tests to assert the new action.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining + optional hatch remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing polish (toolpath improvements, multi-setup refinements beyond the dialog).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated).
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent.
- Shop-drawing sections support optional hatching of closed loops (ANSI31 on SECTION_HATCH).
- Multi-setup dialog supports sample jobs, work offsets, coolant, and G-code preview.
- Application remains runnable: `python -m pymodeler` (or via run_app).
