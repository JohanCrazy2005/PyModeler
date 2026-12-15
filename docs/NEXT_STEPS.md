# Next Steps

Last updated after fleshing out stock-driven CAM helpers and restoring full ToolpathJob strategies.

## Just Completed
- Full `create_toolpath_from_part`: material width/length/thickness wins; bbox from mesh or feature-history (sketch extents + extrude distance) fallback; stock_margin; tool_diameter + kwargs.
- `create_rough_finish_pair` with tool numbers 1/2, rest_machining on finish, MultiSetup-ready.
- Facing strategy with tool-radius overshoot (negative stock-side coordinates).
- Adaptive stepover densifies outer/inner passes (concentric / zigzag / facing / spiral-like).
- MultiSetupProgram accepts (job,), (job, offset), (job, offset, comment); emits M06 tool changes, G54–G62, estimated_length.
- Sketch-profile G-code: multi-profile plunges, lead-in/out arcs, lead_arc_cmd G02/G03, R/IJK formats.
- CAM unit tests green (stock, adaptive, polish, toolpath, sketch-profile, gcode export).

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further joinery polish (bulk import, rule templates, etc.).
5. Optional: further unit polish (remaining labels, status bar if more rates exposed).
6. Optional: fix ExtrudeFeature.generate_mesh profile typing so Part.recompute returns real meshes for stock bbox (currently feature-history fallback covers tests).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
