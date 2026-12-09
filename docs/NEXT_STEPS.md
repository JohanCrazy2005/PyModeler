# Next Steps

Last updated after adding PropertyPanel support for sketch placeholders.

## Just Completed
- PropertyPanel now accepts sketch placeholder dicts (type="sketch")
- Displays name + sketch_id; other fields disabled
- Apply renames the placeholder in FeatureHistory and revalidates
- New unit test covers display and rename
- Main branch remains runnable

## Immediate Next Priorities
1. Full flange / edge-flange features once geometry kernel decision is locked (mesh + optional manifold3d remains the strategy).
2. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
3. Further CAM polish (e.g. lead arc side selection, multi-profile support).
4. Wire PropertyPanel into the main window dock for live editing.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
