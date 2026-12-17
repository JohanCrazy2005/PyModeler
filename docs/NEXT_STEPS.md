# Next Steps

Last updated after adding closed-loop (perimeter) support for joinery hole generation.

## Just Completed
- extract_polyline_from_mesh_edges and edge_geometry_from_selection now detect simple closed edge cycles and return a closed polyline + full perimeter length.
- generate_hole_features / _generate_holes_along_polyline accept closed=True and place HoleFeatures around the perimeter (including the closing segment).
- JoineryRulesDialog "Generate from Edge…" passes the closed flag.
- New test covers rectangular closed boundary. Tests green.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further unit polish (remaining labels, status bar if more rates exposed).
5. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
6. Optional: deeper joinery integration (auto-suggest from selected faces / materials, apply rule to generate features from real selected edges).
7. Optional: multi-body joinery hole generation.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
