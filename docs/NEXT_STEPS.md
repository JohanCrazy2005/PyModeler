# Next Steps

Last updated after adding multi-edge chain (polyline path-length) support for joinery hole generation.

## Just Completed
- edge_geometry_from_selection now returns path length (sum of segments) + full polyline for open chains.
- generate_hole_features accepts optional polyline and places HoleFeatures along cumulative path distance (not the chord).
- JoineryRulesDialog "Generate from Edge…" passes the polyline so L-shaped / multi-edge selections place fasteners correctly.
- New test covers L-chain placement. Tests green.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further unit polish (remaining labels, status bar if more rates exposed).
5. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
6. Optional: deeper joinery integration (auto-suggest from selected faces / materials, apply rule to generate features from real selected edges).
7. Optional: closed-loop / multi-body joinery hole generation.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
