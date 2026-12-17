# Next Steps

Last updated after improving STEP writer topology with EDGE_LOOP / EDGE_CURVE entities.

## Just Completed
- Enhanced the pure-Python faceted STEP exporter to emit proper EDGE_LOOP topology: LINE + EDGE_CURVE + ORIENTED_EDGE for each face edge instead of simple POLY_LOOP.
- This improves CAD importer recognition of the solid while remaining a kernel-free stub.
- Tests updated and passing (`test_step.py` asserts EDGE_LOOP / EDGE_CURVE / LINE presence and edge counts).
- CHECKLIST Phase 3 STEP item remains a stub; true analytic B-Rep still optional / future.

## Immediate Next Priorities
1. Optional: further STEP polish (shared edges across faces, true analytic surfaces) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further unit polish (remaining labels, status bar if more rates exposed).
5. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
6. Optional: deeper joinery integration (auto-suggest from selected faces / materials).
7. Optional: true residual volume analysis against an explicit stock model (requires geometry kernel or stock mesh).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
