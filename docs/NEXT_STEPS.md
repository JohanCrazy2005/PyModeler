# Next Steps

Last updated after restoring full ToolpathJob / MultiSetupProgram implementation.

## Just Completed
- Restored complete pure-Python `toolpath.py`:
  - Schema-validated ToolpathJob with pocket/contour operations
  - Strategies: concentric, zigzag, spiral, archimedean, morph, facing
  - Lead-in/out, corner-radius arcs (G02/G03), cutter compensation (G41/G42)
  - Adaptive stepover, rest-machining residual paths + mesh prisms
  - MultiSetupProgram with work offsets (G54+) and tool changes (M06)
  - create_toolpath_from_part (bbox or material stock), rough/finish pair helper
  - Sketch profile G-code generation + parse_gcode_paths for preview
- All existing toolpath / CAM / rest-machining / multi-setup tests pass.

## Immediate Next Priorities
1. **Toolpath preview wiring** – confirm ToolpathPreviewWidget / Dialog fully drive the restored job (strategy + parameter changes regenerate G-code live).
2. **Viewport 3D toolpath overlay** – make sure parse_gcode_paths feeds the moderngl viewport cleanly.
3. **G-code export polish** – optional post-processor stubs, better length estimation, lead-in arcs for sketch profiles.
4. **Geometry kernel decision** – document options (CadQuery, OpenCASCADE via pythonocc, pure mesh) before true flange / solid Booleans.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
