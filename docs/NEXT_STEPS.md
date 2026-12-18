# Next Steps

Last updated after restoring full Sketch model (was placeholder) and adding sample flat-preview mesh to viewport.

## Just Completed
- Restored complete functional `sketch.py` (entities, constraints incl. symmetric, dimensions, validation, create_rectangle_sketch, extract_simple_profiles, UI helper stubs). Schema updated with `symmetric` constraint type.
- Basic sketch tests and constraint solver tests all pass.
- Added Manufacturing menu action "Add Sample Flat Preview to Viewport" that creates a pure-Python flat-pattern box mesh (L-bracket sample) and adds it as a schema-validated SceneObject to the viewport scene.
- Main window now owns a Scene and wires it to the ViewportWidget.

## Immediate Next Priorities
1. Optional: further STEP polish (true analytic surfaces once a geometry kernel is present).
2. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
3. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
4. Optional: deeper joinery integration (auto-suggest material from selected faces / edge attributes).
5. Optional: true residual volume analysis against an explicit stock model (requires geometry kernel or stock mesh).
6. Optional: Full B-Rep sheet-metal unfold polish (preview mesh now placeable in viewport; next: optional CadQuery preview solid export).
7. Optional: Performance / large assembly handling.
8. Optional: continue expanding the full constraint solver (better redundancy reporting, UI visual feedback, additional geometric types).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
