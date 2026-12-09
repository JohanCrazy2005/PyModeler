# Next Steps

Last updated after wiring "Edit Sketch" from feature tree placeholders and restoring wiped core files.

## Just Completed
- Restored FeatureHistory and FeatureTreeWidget that had been wiped by a prior bad commit
- FeatureHistory now correctly supports get_active_count, set_rollback, and per-feature "suppressed" flag
- Feature tree context menu includes Edit Sketch, Suppress/Unsuppress, and Rename for placeholders
- Main window docks a FeatureTreeWidget and opens the sketch editor on request
- Sketch creation refreshes the tree
- Main branch remains runnable

## Immediate Next Priorities
1. Full flange / edge-flange features once geometry kernel decision is locked (mesh + optional manifold3d remains the strategy).
2. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
3. Further CAM polish (e.g. lead arc side selection, multi-profile support).
4. Property panel support for sketch placeholders (rename already works via tree).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
