# Next Steps

Last updated after adding Joinery Rules library (schema + store + material-aware suggestion stub).

## Just Completed
- schemas/joinery_rule.schema.json for JoineryRuleStore (dado, dowel, screw, tenon, rabbet, biscuit, other).
- src/pymodeler/core/joinery.py: JoineryRuleStore, create_default_joinery_rules, suggest_joinery (matches by material category or falls back to all when unknown).
- Exported from core package; tests/test_joinery.py (6 tests, all green).
- Main branch stays runnable.

## Immediate Next Priorities
1. Optional: UI exposure for joinery rules (dialog or PropertyPanel list + apply suggestion to selected parts).
2. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
3. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
4. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
5. Optional: more manufacturing helpers (shop drawing stubs, joinery placement geometry).
6. Optional: apply display unit preference to more dialogs and dimension labels.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
