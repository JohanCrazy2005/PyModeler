# Next Steps

Last updated after adding multi-body joinery hole generation (world-space centers across SceneObjects).

## Just Completed
- Viewport edge selection now tracks per-object edges (`selected_edges: dict[str, set[int]]`) and picks the closest hit among all visible SceneObjects.
- JoineryRulesDialog "Generate from Edge…" collects geometries from every object that has selected edges, transforms polyline/start/direction into world space, and generates HoleFeatures with world-space centers.
- Added test_multi_body_world_space_centers covering translated bodies.
- Fixed pre-existing invalid f-string in joinery_dialog.py.
- All joinery tests pass (19 green).

## Immediate Next Priorities
1. When adding generated holes from multi-body selection, place each hole into the Part belonging to its SceneObject (transform world center back to local) instead of always the active Part.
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
