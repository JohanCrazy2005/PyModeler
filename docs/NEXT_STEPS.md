# Immediate Next Steps

Updated after deeper joinery integration (auto-suggest material category + edge length from selection).

## Just Completed
- Added infer_joinery_context, estimate_edge_length, and infer_material_category helpers in core/joinery.py.
- JoineryRulesDialog "Auto from selection" now uses the new context: prefers faces for thickness, extracts material category from Part / SceneObject metadata (with MaterialStore lookup), and reports selected edge length.
- New tests in tests/test_joinery_infer.py cover edge length, material inference, and full context.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: use selected edge length to further filter or rank joinery rules (spacing suitability).

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- More path-point / guide-rail UI for Sweep and Loft when needed.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
