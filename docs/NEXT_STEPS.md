# Next Steps

Last updated after adding JoineryRules manufacturing helper (schema + defaults + material-aware suggestions).

## Just Completed
- Added `schemas/joinery.schema.json` defining JoineryRules store and individual rule shape (joint_type, thickness range, fastener sizes, preferred materials, strength rating).
- Implemented `src/pymodeler/core/joinery.py`:
  - `JoineryRules` class with schema validation, add/remove, get by id/name.
  - `create_default_joinery_rules()` with practical starter set (dowel, dado, rabbet, confirmat, cam-lock, pocket screw, biscuit).
  - `suggest()` and `suggest_for_material()` for material-category / thickness filtering ordered by strength.
- Exported from `pymodeler.core`.
- Full test suite in `tests/test_joinery.py` (6 tests, all green).
- Main branch stays runnable.

## Immediate Next Priorities
1. Optional: wire a simple Joinery Rules viewer / suggester into the UI (Manufacturing menu or PropertyPanel for selected Part material).
2. Optional: apply display unit preference to more dialogs and dimension labels.
3. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
4. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
5. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
6. Optional: shop-drawing stubs / dimensioned 2D views from Part or Assembly.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
