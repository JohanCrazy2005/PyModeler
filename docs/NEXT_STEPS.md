# Next Steps

Last updated after improving sketch profile lead-in/out to true tangent arcs.

## Just Completed
- generate_sketch_profile_gcode now emits proper tangent lead-in and lead-out arcs
  - approach move to computed start of lead-in arc
  - G03 R-format arc that ends tangent to the first segment
  - matching lead-out arc after the profile
- Helpers _segment_start_direction and _compute_lead_arc added
- Existing tests in test_sketch_profile_toolpath.py all pass (including lead-in/out and IJK format)
- No schema changes required

## Immediate Next Priorities
1. **Geometry kernel decision** – document options (CadQuery, OpenCASCADE via pythonocc, pure mesh) before true flange / solid Booleans.
2. **Robust edge / face picking** – Phase 3 item still open (pure helpers exist; wire into viewport mouse).
3. **Camera orbit / pan / zoom** polish on the moderngl viewport.
4. Optional: support IJK format for the lead arcs themselves and variable sweep angles.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
