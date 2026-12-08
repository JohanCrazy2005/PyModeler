# Next Steps

Last updated after wiring edge/face picking into the viewport mouse events.

## Just Completed
- ViewportWidget now supports selection_mode ("object" | "edge" | "face")
- Mouse press picks nearest edge or face along the view ray (Shift = additive)
- Drag performs basic box select; `~` cycles last-ray hits (select-other)
- Keys O/E/T switch modes
- get_entity_selection_string returns comma-separated indices for property panels
- Selected edges/faces highlighted in green when GL is available
- Pure pick_with_ray / box_select helpers remain headless-testable
- New tests in test_viewport_entity_picking.py pass alongside existing picking tests
- No schema changes required

## Immediate Next Priorities
1. **Camera orbit / pan / zoom** polish on the moderngl viewport (Phase 3).
2. Optional: support IJK format for the lead arcs themselves and variable sweep angles.
3. Geometry-kernel status is already researched (mesh + optional manifold3d remains the strategy); implement a small status reporter in UI if not present.
4. Transform gizmos that respect parametric intent.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
