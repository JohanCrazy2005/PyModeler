# Next Steps

Last updated after adding export of joinery rules as a plain JSON list.

## Just Completed
- JoineryRules.export_rules_list() returns a plain list of rule dicts.
- JoineryRulesDialog gains "Export Rules…" button that writes that list to a JSON file.
- Round-trip with Import Rules… / Paste JSON… is supported (ids preserved).
- Tests for the helper and dialog attribute updated. Core joinery tests green.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further unit polish (remaining labels, status bar if more rates exposed).
5. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
6. Optional: deeper joinery integration (auto-suggest from selected faces / materials, apply rule to generate features).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
