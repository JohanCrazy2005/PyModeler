# Next Steps

Last updated after making create_toolpath_from_part prefer the real recomputed Part body mesh AABB.

## Just Completed
- _bbox_from_part now first calls part.recompute() / uses part.body and computes width/height/depth from the solid mesh vertices when available.
- Falls back to the previous sketch-point + extrude-distance logic only when no body mesh exists.
- create_toolpath_from_part records bbox_source ("body_mesh" or "sketch_fallback") in metadata.
- New test verifies preference for the real body mesh; all stock toolpath tests pass.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further joinery polish (bulk import, rule templates, etc.).
5. Optional: further unit polish (remaining labels, status bar if more rates exposed).
6. Optional: use body mesh AABB more broadly (shop drawings, cut lists, nesting stock, etc.).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
