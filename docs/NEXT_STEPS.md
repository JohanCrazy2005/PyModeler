# Immediate Next Steps

Updated after deeper Boolean residual UI refinements (threshold filter, volume label, color/alpha) in StockPickerDialog.

## Just Completed
- StockPickerDialog now exposes min residual volume threshold, live volume label, and proper color/alpha mapping.
- Overlay result includes residual_threshold, filtered flag, residual_color, residual_alpha.
- MainWindow status bar reports volume, method, threshold, and filtered state; residual mesh is applied to viewport when present.
- Tests cover threshold filtering, color mapping, and existing residual helpers.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: deeper joinery integration (auto-suggest material from selected faces / edge attributes).

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- More path-point / guide-rail UI for Sweep and Loft when needed.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
