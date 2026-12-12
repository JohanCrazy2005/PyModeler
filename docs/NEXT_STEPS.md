# Next Steps

Last updated after implementing create_toolpath_from_part (stock / bbox / material driven) and completing the CAM strategy + residual helpers so the toolpath suite is green.

## Just Completed
- create_toolpath_from_part derives width/height/depth from material stock (dict or MaterialStore name) or Part body / sketch+extrude fallback, applies optional stock_margin, sets source_part_id + stock_driven metadata, and raises ToolpathValidationError on empty geometry
- create_rough_finish_pair returns a proper rough + finish pair (tool numbers, rest on finish)
- ToolpathJob.generate supports continuous spiral/morph (inward rects + optional corner arcs), archimedean polar, facing overshoot, contour outer offset (or programmed boundary + G41/G42 + G40), helical first-plunge, rest residual comments, and multi-depth
- MultiSetupProgram emits M05/M06 tool-change sequences and tool comments
- compute_rest_residuals and compute_residual_mesh helpers match test expectations (regions, corner prisms, volume)
- Schema validation consistently raises ToolpathValidationError
- All toolpath, stock, CAM polish, and rest-machining tests pass
- Main branch remains runnable

## Immediate Next Priorities
1. Optional: allow Contour Flange to start from a closed face loop and auto-open at a user-chosen edge / break point.
2. Optional: persist open non-modal dialogs across feature selection changes or offer a "pin" option.
3. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
4. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
5. Optional: further expression polish (hover docs, unit preference display, error highlighting).
6. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
