# Next Steps

Last updated after implementing per-Part hole placement for multi-body joinery generation (world→local center transform).

## Just Completed
- Added `Transform.inverse_transform_points` for world-to-local conversion.
- Implemented `place_holes_into_parts` helper (in core/joinery.py) that transforms HoleFeature centers from world space back to the SceneObject's local space and adds them to that object's Part.
- Updated JoineryRulesDialog "Generate from Edge…" to use multi-body selection (`selected_edges`) and place holes into the correct Part via the helper (falls back to current_part only if no Part is attached).
- Restored a functional JoineryRulesDialog (table, filters, save/load/import/export, generate button) that satisfies existing dialog tests.
- Added tests/test_multi_body_local_holes.py covering local-center correctness and correct-Part targeting. All pass.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further unit polish (remaining labels, status bar if more rates exposed).
5. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
6. Optional: deeper joinery integration (auto-suggest from selected faces / materials).
7. Optional: direction vector transform for non-axis-aligned holes when placing into local Parts.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
