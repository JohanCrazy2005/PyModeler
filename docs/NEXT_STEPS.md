# Immediate Next Steps

Updated after wiring FeatureTreeWidget + PropertyPanel into MainWindow.

## Just Completed
- FeatureTreeWidget docked on the left and PropertyPanel on the right of MainWindow.
- Signals connected: feature selection populates the property panel; rollback / suppress / rename / property edits trigger Part.recompute() and scene refresh.
- Creation dialogs (Extrude / Sweep / Loft / Pattern) re-bind and refresh the feature tree after adding features.
- Tests in test_main_window_feature_tree.py cover dock presence, binding to current_part, and basic rollback (offscreen Qt).

## Highest priority
1. Optional: open SketchEditor from the feature-tree context menu (open_sketch_requested is currently a status-bar stub).
2. Optional: true projected section geometry once a geometry kernel is present.
3. Wire the compiled edge shader into a real QOpenGLWidget paint path once a persistent context is present.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Optional deeper Boolean residual UI refinements.
- Expand creation dialogs with more parameters (twist, path points, operations, etc.).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass.
