# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (this run complete)
- [x] Restore and complete CAM toolpath generation with tool-radius compensation.
  Full ToolpathJob implementation restored (was stubbed): concentric / zigzag / spiral / archimedean / morph strategies,
  linear lead-in/out, corner-radius G03 arcs, multi-depth passes, schema validation, estimated length.
  Contour uses outward tool-radius offset; `offset_profile_segments` + `generate_sketch_profile_gcode` support
  parallel offset of line+arc profiles for sketch-driven toolpaths.
  All existing toolpath and sketch-profile tests pass.

## Next priorities
1. Adaptive stepover for pocket strategies (reduce engagement near walls) or true G41/G42 control compensation option.
2. Optional: true spline path for Sweep, pattern suppress list, two-direction rectangular, pattern-on-path, guide rails for Loft.
3. Improve Boolean robustness (better repair, fallback strategies, volume checks).
4. Add creation dialogs for other features (Extrude, Revolve, Hole, etc.) for consistency.
5. Toolpath preview in viewport and better continuous linking for spiral strategies.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
