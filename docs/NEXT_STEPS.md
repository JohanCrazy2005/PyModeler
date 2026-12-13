# Next Steps

Last updated after adding Joinery Rules viewer/suggester dialog (Manufacturing menu).

## Just Completed
- Added `src/pymodeler/ui/joinery_dialog.py`:
  - `JoineryRulesDialog` with material category / thickness / joint-type filters.
  - Table of matching rules (name, type, strength, thickness range, fastener, materials).
  - Uses `create_default_joinery_rules()` by default; suggestions ordered by strength.
- Wired into MainWindow Manufacturing menu as “Joinery Rules…”.
- Basic headless-friendly tests in `tests/test_joinery_dialog.py`.
- Main branch stays runnable.

## Immediate Next Priorities
1. Optional: apply display unit preference to more dialogs and dimension labels.
2. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
3. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
4. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
5. Optional: shop-drawing stubs / dimensioned 2D views from Part or Assembly.
6. Optional: persist user-edited joinery rules (save/load JSON).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
