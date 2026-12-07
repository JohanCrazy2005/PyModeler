# Next Steps

Last updated after implementing sheet-metal core.

## Just Completed
- Full pure-Python `sheet_metal.py`:
  - SheetMetalRuleStore + schema validation
  - bend_allowance / bend_deduction / flat-length helpers
  - linear-chain and branched flat-pattern generation (arcs + optional relief notches)
  - multi-body stacking
  - DXF text export
  - bend-table CSV
- Tests for branched patterns (including relief types) and core helpers all pass.
- Minimal toolpath stubs so the package remains importable.

## Immediate Next Priorities
1. **Toolpath data model** – implement schema-validated ToolpathJob and MultiSetupProgram
   (schemas already exist). Start with simple 2.5D contour from a closed sketch profile.
2. **Toolpath preview** – basic 2D/3D visualization of the generated path.
3. **Viewport robustness** – replace placeholder viewport.py with the real moderngl implementation
   (or confirm the existing render path is wired).
4. **Geometry kernel decision** – document options (CadQuery, OpenCASCADE via pythonocc, pure mesh)
   before attempting true flange or Boolean features on solids.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
