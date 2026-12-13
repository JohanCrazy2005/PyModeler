# Next Steps

Last updated after adding in-dialog editing of individual Joinery Rules.

## Just Completed
- JoineryRules gains `update_rule` method (validates after partial field updates).
- JoineryRulesDialog now has an Edit Selected… button that opens a form for name, type, thicknesses, fasteners, strength, materials, etc.
- Tests for update (including name-conflict) added; all green.
- Main branch stays runnable.

## Immediate Next Priorities
1. Optional: apply display unit preference to more dialogs and dimension labels.
2. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
3. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
4. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
5. Optional: shop-drawing stubs / dimensioned 2D views from Part or Assembly.
6. Optional: further joinery polish (duplicate rule, bulk import, etc.).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
