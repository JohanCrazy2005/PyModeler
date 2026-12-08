# Next Steps

Last updated after implementing transform gizmos that respect parametric intent.

## Just Completed
- Pure geometry helpers: generate_ring_points, generate_arrow_base_points
- hit_test_gizmo_axis (translate shafts + rotate rings via plane intersection)
- ViewportWidget._hit_gizmo and _apply_gizmo_drag now functional and local-axis aware
- On drag, free transform is updated; if SceneObject.metadata["parametric_part"] holds a Part,
  the corresponding apply_translation / apply_rotation / apply_scale helpers are called
  so sketch points, plane origin/axes, and dimensions stay in sync with the gizmo
- Constraint-aware locking (fixed / coincident) is preserved by the existing helpers
- New test tests/test_gizmo_parametric.py verifies sketch movement
- Existing gizmo hit/geometry and parametric_transform tests pass
- No schema changes required

## Immediate Next Priorities
1. Sketch-on-plane workflow polish (create sketch on selected face/plane, enter sketch mode).
2. Optional: support IJK format for the lead arcs themselves and variable sweep angles.
3. Geometry-kernel status reporter in UI (research already done).
4. Full flange / edge-flange features once geometry kernel decision is locked.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
