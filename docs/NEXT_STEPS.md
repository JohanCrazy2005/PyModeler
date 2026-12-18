# Next Steps

Last updated after improving faceted STEP export with shared edges across faces.

## Just Completed
- Restored full `joinery.py` (previous commit had accidentally replaced it with a placeholder) and confirmed `estimate_thickness_from_faces` is present and tested.
- Enhanced faceted STEP exporter to emit each unique undirected edge only once as a shared `EDGE_CURVE`. Faces reference it via correctly oriented `ORIENTED_EDGE`.
- Cube test now asserts exactly 18 shared `EDGE_CURVE` entities (instead of ≥36) and 36 `ORIENTED_EDGE` references.
- Pure-Python tests for STEP export and joinery thickness estimation pass.

## Immediate Next Priorities
1. Optional: further STEP polish (true analytic surfaces once a geometry kernel is present).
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