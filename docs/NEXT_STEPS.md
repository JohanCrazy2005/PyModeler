# Next Steps

Last updated after adding face-based thickness estimation for Joinery Rules auto-suggest.

## Just Completed
- Added pure helper `estimate_thickness_from_faces` that uses the AABB of vertices belonging to the given face indices.
- Single planar faces (min dim ~0) automatically fall back to the whole-mesh AABB estimate.
- JoineryRulesDialog "Auto from selection" now prefers selected faces when the viewport is in face mode and has a selection; otherwise uses the body/mesh AABB.
- Pure-Python tests cover both-sides, single-face fallback, and empty selection.

## Immediate Next Priorities
1. Optional: further STEP polish (shared edges across faces, true analytic surfaces) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further unit polish (remaining labels, status bar if more rates exposed).
5. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
6. Optional: deeper joinery integration (auto-suggest material from selected faces / edge attributes).
7. Optional: true residual volume analysis against an explicit stock model (requires geometry kernel or stock mesh).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
