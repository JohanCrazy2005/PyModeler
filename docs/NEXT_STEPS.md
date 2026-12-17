# Next Steps

Last updated after adding auto-thickness estimation from body AABB in the Joinery Rules dialog (plus display-unit support for the thickness filter).

## Just Completed
- Added pure helper `estimate_thickness_from_mesh` (min AABB dimension) in joinery core.
- JoineryRulesDialog thickness spin now respects display units (mm/in) via display_units helpers.
- New "Auto from selection" button estimates thickness (and optional material category) from the current Part body or viewport mesh and refreshes rule suggestions.
- Pure-Python tests for the estimator pass.

## Immediate Next Priorities
1. Optional: further STEP polish (shared edges across faces, true analytic surfaces) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further unit polish (remaining labels, status bar if more rates exposed).
5. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
6. Optional: deeper joinery integration (auto-suggest from selected faces / materials) — partially done via AABB thickness; faces/materials next.
7. Optional: true residual volume analysis against an explicit stock model (requires geometry kernel or stock mesh).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
