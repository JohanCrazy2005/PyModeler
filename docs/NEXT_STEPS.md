# Next Steps

Last updated after persisting new sketches into the active Part.

## Just Completed
- Restored a functional Sketch data model (schema-validated, points/lines/circles/arcs, create_rectangle_sketch, plane helpers)
- Newly created sketches (XY plane or selected face) are added to the active Part before the modal editor dialog
- Sketches survive the dialog and round-trip through Part.to_dict / from_dict
- Added unit test for sketch persistence
- Main branch remains runnable

## Immediate Next Priorities
1. Optional: support IJK format for the lead arcs themselves and variable sweep angles (CAM polish).
2. Full flange / edge-flange features once geometry kernel decision is locked (mesh + optional manifold3d remains the strategy).
3. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
4. Wire FeatureHistory to show sketch entries or auto-create a placeholder feature after sketch creation.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
