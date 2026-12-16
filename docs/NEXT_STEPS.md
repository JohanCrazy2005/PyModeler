# Next Steps

Last updated after exposing bulk import in the Joinery Rules dialog.

## Just Completed
- JoineryRulesDialog gains "Import Rules…" (JSON file of rule list) and "Paste JSON…" buttons.
- Both call a shared _do_bulk_import that prompts for overwrite vs skip and uses import_rules(skip_invalid=True).
- Summary dialog reports added / updated / skipped / errors.
- Dialog tests updated (and a helper-level bulk-import test added). Core joinery tests still green.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further unit polish (remaining labels, status bar if more rates exposed).
5. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
6. Optional: add export of current rules as a plain JSON list (for round-trip with import).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
