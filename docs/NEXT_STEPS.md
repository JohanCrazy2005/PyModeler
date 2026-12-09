# Next Steps

Last updated after enabling edit/suppress/rename of sketch placeholders from the feature tree.

## Just Completed
- Sketch placeholders (type="sketch") can now be renamed via the property panel
- Individual suppress / unsuppress available from the feature tree context menu
- FeatureHistory gained get_active_count / set_rollback and respects per-feature "suppressed" flag
- Visual [suppressed] indicator works for both rollback and individual suppress
- Core unit tests cover rename and suppress behavior
- Main branch remains runnable

## Immediate Next Priorities
1. Full flange / edge-flange features once geometry kernel decision is locked (mesh + optional manifold3d remains the strategy).
2. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
3. Further CAM polish (e.g. lead arc side selection, multi-profile support).
4. Open sketch editor directly from a sketch placeholder in the feature tree.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
