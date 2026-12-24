# Immediate Next Steps

Updated after expanding ExtrudeDialog with operation, start offset, symmetric, and direction parameters, and restoring a functional MainWindow shell.

## Just Completed
- ExtrudeDialog: distance, start_offset, symmetric checkbox, operation (new/join/cut/intersect), direction vector (X/Y/Z spins, normalized).
- Create menu now includes Extrude…; handler wires values into ExtrudeFeature (schema-validated).
- Expanded test_creation_dialogs.py covers ExtrudeDialog.
- Restored functional MainWindow (was placeholder) with feature tree docks, View/Manufacturing/Create menus, PreferencesDialog, StockPickerDialog stub, and creation dialogs so existing tests remain compatible.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Wire the compiled edge shader into a real QOpenGLWidget paint path once a persistent context is present.
3. Optional: deeper Boolean residual UI refinements.
4. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- More path-point / guide-rail UI for Sweep and Loft when needed.
- Deeper joinery integration (auto-suggest material from selected faces / edge attributes).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
