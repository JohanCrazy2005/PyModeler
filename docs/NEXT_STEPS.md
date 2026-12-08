# Next Steps

Last updated after adding Geometry Kernel Status reporter to the Help menu.

## Just Completed
- Help menu → "Geometry Kernel Status…" dialog that calls get_geometry_kernel_status()
- Shows core (mesh), trimesh / manifold3d / trueform availability, recommended action, and strategy notes
- No schema changes; existing helper and tests reused
- Main branch remains runnable

## Immediate Next Priorities
1. Persist newly created sketches (XY or face) into the active Part / FeatureHistory so they survive the modal dialog.
2. Optional: support IJK format for the lead arcs themselves and variable sweep angles (CAM polish).
3. Full flange / edge-flange features once geometry kernel decision is locked (mesh + optional manifold3d remains the strategy).
4. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
