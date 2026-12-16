# Next Steps

Last updated after adding UI preview of fastener positions in JoineryRulesDialog.

## Just Completed
- JoineryRulesDialog gains "Preview Positions…" button.
- Prompts for edge length (display-unit aware), shows ordered centres from the selected rule's spacing/edge_distance.
- Handles missing spacing, short edges, and unit conversion cleanly.
- No schema changes; existing helpers reused. Tests remain green.

## Immediate Next Priorities
1. Optional: auto-generate Hole features from a selected edge + joinery rule (using the position helper).
2. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
3. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
4. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
5. Optional: further unit polish (remaining labels, status bar if more rates exposed).
6. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
7. Optional: deeper joinery integration (auto-suggest from selected faces / materials, apply rule to generate features).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
