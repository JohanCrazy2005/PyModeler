# Next Steps

Last updated after adding multi-component (disconnected edge) support for joinery hole generation.

## Just Completed
- edge_geometries_from_selection groups selected mesh edges into connected components and returns a geometry dict for each usable open chain or closed loop.
- JoineryRulesDialog "Generate from Edge…" now processes every component and adds all resulting HoleFeatures to the active Part.
- New test covers two independent long edges. All joinery tests green.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further unit polish (remaining labels, status bar if more rates exposed).
5. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
6. Optional: deeper joinery integration (auto-suggest from selected faces / materials, apply rule to generate features from real selected edges).
7. Optional: multi-body joinery hole generation across different SceneObjects.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
