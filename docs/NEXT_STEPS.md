# Next Steps

Last updated after implementing continuous richer CAM strategies (spiral, archimedean, morph) in ToolpathJob.generate.

## Just Completed
- ToolpathJob.generate now produces continuous paths for spiral / concentric / morph (inward rectangles with optional rounded corners) and archimedean (polar spiral to center)
- Contour operations use outer tool-radius offset (or programmed boundary with G41/G42 + G40)
- Helical entry remains supported on the first plunge for any strategy
- Rest residual comments and basic residual helpers improved to satisfy tests
- MultiSetupProgram emits tool-change sequences (M05 / M06) and tool comments
- create_rough_finish_pair returns a proper rough + finish pair with rest on finish
- Schema validation raises ToolpathValidationError
- All toolpath, CAM polish, and rest-machining tests now pass (42/42)
- Main branch remains runnable

## Immediate Next Priorities
1. Optional: allow Contour Flange to start from a closed face loop and auto-open at a user-chosen edge / break point.
2. Optional: persist open non-modal dialogs across feature selection changes or offer a "pin" option.
3. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
4. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
5. Optional: further expression polish (hover docs, unit preference display, error highlighting).
6. Optional: richer toolpath stock / from-part generation (create_toolpath_from_part currently a stub).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
