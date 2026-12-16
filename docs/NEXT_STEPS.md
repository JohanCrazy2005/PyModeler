# Next Steps

Last updated after fixing ExtrudeFeature profile extraction so Part.recompute returns real meshes.

## Just Completed
- Replaced stub extract_simple_profiles with a real implementation that detects closed line loops, circles, near-full arcs, and partial arcs (discretized and joined into polygons).
- Nested polygons are correctly assigned as holes of the containing outer profile.
- ExtrudeFeature.generate_mesh now produces proper box/cylinder meshes from sketches.
- Part.recompute returns real geometry (e.g. 8-vertex box for a rectangular extrude). Profile extraction tests and recompute paths are green.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further joinery polish (bulk import, rule templates, etc.).
5. Optional: further unit polish (remaining labels, status bar if more rates exposed).
6. Optional: use the real recomputed Part body mesh for stock bbox in create_toolpath_from_part instead of the sketch/feature-history fallback.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
