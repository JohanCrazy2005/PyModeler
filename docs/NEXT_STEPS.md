# Next Steps

Last updated after adding bulk import support to JoineryRules.

## Just Completed
- JoineryRules.import_rules(rules, overwrite=False, skip_invalid=False) accepts a list of rule dicts.
- Skips existing names by default; overwrite=True replaces them (preserving id when not supplied).
- skip_invalid continues past bad entries and records errors; otherwise raises and rolls back.
- Single schema validation at the end. Tests cover add/skip/overwrite/empty/invalid cases.
- All joinery tests pass; main remains runnable.

## Immediate Next Priorities
1. Optional: expose bulk import in the Joinery Rules dialog (load JSON list / paste).
2. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
3. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
4. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
5. Optional: further unit polish (remaining labels, status bar if more rates exposed).
6. Optional: use body mesh AABB more broadly where still falling back to sketch extents.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
