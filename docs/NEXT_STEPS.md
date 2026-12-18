# Next Steps

Last updated after adding pure-Python flat-pattern preview mesh to Sheet Metal B-Rep status.

## Just Completed
- Added `make_flat_preview_mesh()` in sheet_metal_brep.py: always-available rectangular box mesh of the unfolded flat length × width × thickness.
- Help → “Sheet Metal B-Rep Status…” now reports preview mesh vertex/face counts and dimensions for the sample chain.
- New tests verify mesh schema validity, bounding box, and capability list. All green.

## Immediate Next Priorities
1. Optional: further STEP polish (true analytic surfaces once a geometry kernel is present).
2. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
3. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
4. Optional: deeper joinery integration (auto-suggest material from selected faces / edge attributes).
5. Optional: true residual volume analysis against an explicit stock model (requires geometry kernel or stock mesh).
6. Optional: Full B-Rep sheet-metal unfold polish (preview mesh done; next: optional CadQuery preview solid export or UI mesh viewport).
7. Optional: Performance / large assembly handling.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
