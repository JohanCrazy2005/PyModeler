# Next Steps

Last updated after completing MultiSetupProgram (work offsets, tool changes, coolant persistence).

## Just Completed
- MultiSetupProgram now fully implements schema-validated multi-setup CAM programs.
- Accepts (job, work_offset[, comment]); emits G54–G62, tool changes (M06), and proper program end.
- Coolant is managed across setups (M09 before tool change or at end if still active).
- to_dict / from_dict / validate / entries round-trip; empty and bad-offset raise.
- Tests updated and green. Main branch remains runnable.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
5. Optional: further joinery polish (bulk import, rule templates, etc.).
6. Optional: further unit polish (remaining labels, status bar if more rates exposed).
7. Optional: coolant mist/flood duration controls or per-setup coolant override UI.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
