# Next Steps

Last updated after restoring sketch.py (accidental wipe recovery) and confirming multi-component edge support.

## Just Completed
- Restored full sketch.py (including edge_geometry_from_selection and helpers) that had been wiped in a prior commit.
- edge_geometries_from_selection correctly groups selected edges into connected components.
- JoineryRulesDialog "Generate from Edge…" processes every component and adds all resulting HoleFeatures.
- All joinery tests pass (18 green), including the multi-component case.

## Immediate Next Priorities
1. Multi-body joinery hole generation: support edges selected across different SceneObjects (world-space centers).
2. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
3. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
4. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
5. Optional: further unit polish (remaining labels, status bar if more rates exposed).
6. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
7. Optional: deeper joinery integration (auto-suggest from selected faces / materials).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
