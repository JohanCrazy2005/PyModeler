# Next Steps

Last updated after adding auto-generation of Hole features from a joinery rule + edge.

## Just Completed
- JoineryRules.generate_hole_features: builds HoleFeature list from edge length/start/direction + rule (diameter, depth, positions).
- JoineryRulesDialog gains "Generate Holes…" button.
- Prompts for edge length (display-unit aware) and through-all choice; adds holes to active Part feature history when parent has current_part.
- Handles missing data cleanly. Tests green.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further unit polish (remaining labels, status bar if more rates exposed).
5. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
6. Optional: deeper joinery integration (auto-suggest from selected faces / materials, apply rule to generate features from real selected edges).
7. Optional: viewport edge selection → generate holes directly (pick edge, choose rule).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
