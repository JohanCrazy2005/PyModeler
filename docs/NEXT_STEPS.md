# Next Steps

Last updated after implementing sketch-on-plane workflow polish.

## Just Completed
- plane_from_face helper: derives origin + orthonormal x/y axes from any mesh face (uses centroid + face normal)
- create_sketch_on_plane factory
- MainWindow Sketch menu: "Create Sketch on XY Plane" and "Create Sketch on Selected Face"
- Selected-face path uses ViewportWidget.selected_face_indices + _active_mesh_world
- Modal SketchEditorWidget dialog opens for the new sketch so the user enters sketch mode immediately
- New tests/test_sketch_on_plane.py (3 cases) pass
- No schema changes required (plane already in sketch.schema.json)

## Immediate Next Priorities
1. Optional: support IJK format for the lead arcs themselves and variable sweep angles.
2. Geometry-kernel status reporter in UI (research already done).
3. Full flange / edge-flange features once geometry kernel decision is locked.
4. Persist the new sketch into the active Part / FeatureHistory so it survives the dialog.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
