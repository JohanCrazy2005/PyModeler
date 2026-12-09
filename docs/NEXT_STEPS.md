# Next Steps

Last updated after docking PropertyPanel for live feature editing.

## Just Completed
- Completed PropertyPanel.show_feature for Extrude, Revolve, Hole, Fillet, Chamfer, Shell, and sketch placeholders
- Implemented _apply that updates feature attributes, replaces the dict in FeatureHistory, revalidates, and emits properties_changed
- Docked PropertyPanel on the right side of MainWindow
- Wired feature_tree.feature_selected → property_panel.show_feature and properties_changed → tree refresh
- New unit tests cover sketch rename, extrude parameter edit, and dock presence
- Main branch remains runnable

## Immediate Next Priorities
1. Full flange / edge-flange features (mesh + optional manifold3d strategy is locked; start with base flange from sketch profile using existing extrude + sheet-metal rules).
2. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
3. Further CAM polish (e.g. lead arc side selection, multi-profile support).
4. Property panel polish for remaining feature types (Sweep, Loft, Pattern) and better parameter expression support.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
