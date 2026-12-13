# Next Steps

Last updated after adding save/load persistence + simple add/remove for Joinery Rules.

## Just Completed
- JoineryRules gains `save_to_file` / `load_from_file` (JSON, schema-validated).
- JoineryRulesDialog now has Add Rule…, Remove Selected, Save…, Load…, Reset to Defaults buttons.
- Selected rules can be removed; new rules added via simple prompts.
- Tests for round-trip save/load and dialog instantiation updated; all green.
- Main branch stays runnable.

## Immediate Next Priorities
1. Optional: apply display unit preference to more dialogs and dimension labels.
2. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
3. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
4. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
5. Optional: shop-drawing stubs / dimensioned 2D views from Part or Assembly.
6. Optional: richer in-dialog editing of individual joinery rule fields (instead of add/remove only).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
