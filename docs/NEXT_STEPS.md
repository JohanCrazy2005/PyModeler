# Next Steps

Last updated after exposing Sheet Metal B-Rep status in the Help menu.

## Just Completed
- Added Help → “Sheet Metal B-Rep Status…” menu item.
- Dialog shows CadQuery availability, capabilities list, and a sample linear-chain (50 + 90° + 40 mm) flat length / expected volume / sweep result.
- Pure-Python path always works; sweep reported only when CadQuery is present.
- New tests cover status keys and sample safety. All sheet-metal B-Rep tests green.

## Immediate Next Priorities
1. Optional: further STEP polish (true analytic surfaces once a geometry kernel is present).
2. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
3. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
4. Optional: deeper joinery integration (auto-suggest material from selected faces / edge attributes).
5. Optional: true residual volume analysis against an explicit stock model (requires geometry kernel or stock mesh).
6. Optional: Full B-Rep sheet-metal unfold polish / UI exposure of CadQuery path results (status now shown; next: optional preview mesh).
7. Optional: Performance / large assembly handling.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
