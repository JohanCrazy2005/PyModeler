# Next Steps

Last updated after wiring sketches into FeatureHistory via placeholder features.

## Just Completed
- Adding a sketch to a Part now automatically inserts a lightweight "sketch" placeholder feature into FeatureHistory
- Placeholder appears in the timeline / feature tree (name + type) and survives Part round-trip
- recompute_meshes explicitly skips sketch placeholders (no geometry effect)
- Added unit test covering placeholder creation and persistence
- Main branch remains runnable

## Immediate Next Priorities
1. Optional: support IJK format for the lead arcs themselves and variable sweep angles (CAM polish).
2. Full flange / edge-flange features once geometry kernel decision is locked (mesh + optional manifold3d remains the strategy).
3. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
4. Allow editing / suppressing / renaming sketch placeholders from the feature tree UI.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
