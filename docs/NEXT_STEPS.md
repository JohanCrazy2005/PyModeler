# Immediate Next Steps

Updated after implementing StockPickerDialog for residual overlay visualization (multi-body support, color/alpha/threshold filtering) and wiring it into the Manufacturing menu.

## Just Completed
- StockPickerDialog: selects stock + machined bodies from scene (or fallback), computes residual via compute_residual_against_stock, applies colored/alpha overlay to viewport with volume label + wireframe.
- Supports multi-body sequential residual, residual color presets (Orange/Red/Blue), alpha, and min-volume threshold filtering (sets volume=0 + filtered flag when below).
- MainWindow.parts list for multi-part readiness; _open_stock_picker opens the dialog and updates viewport residual overlay.
- Fixed residual Boolean call to use "cut" (was invalid "difference").
- Tests in test_stock_picker.py cover dialog listing, multi-body, color/alpha, threshold, and MainWindow menu/action + parts list.

## Highest priority
1. True projected section geometry once a geometry kernel is present.
2. Optional: richer shop drawings (true section geometry, improved HLR / silhouettes, assembly views).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
5. Fix pre-existing sketch-canvas RenderHint and nested-hole profile extraction failures if they block CI.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
