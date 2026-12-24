# Immediate Next Steps

Updated after opening SketchEditor from the feature-tree context menu.

## Just Completed
- FeatureTree "Edit Sketch" context menu now launches a modal SketchEditorDialog hosting SketchEditorWidget.
- Looks up the sketch by id from current_part.sketches; graceful message if missing.
- Live Part.recompute / scene refresh while the editor emits sketch_changed; final refresh on close.
- Test in test_main_window_feature_tree.py covers the open path (monkeypatched exec for headless).

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Wire the compiled edge shader into a real QOpenGLWidget paint path once a persistent context is present.
3. Optional: deeper Boolean residual UI refinements.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Expand creation dialogs with more parameters (twist, path points, operations, etc.).
- Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass.
