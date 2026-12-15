# Next Steps

Last updated after adding optional coolant dwell (G4) to ToolpathJob.

## Just Completed
- ToolpathJob gains optional coolant_dwell (seconds, default 0).
- When coolant is flood/mist and dwell > 0, G-code emits G4 Pxxx immediately after M07/M08.
- Schema updated; round-trip + G-code tests added and green.
- ToolpathPreviewDialog exposes a Coolant dwell spinbox.
- Main branch remains runnable.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
5. Optional: further joinery polish (bulk import, rule templates, etc.).
6. Optional: further unit polish (remaining labels, status bar if more rates exposed).
7. Optional: coolant mist/flood duration controls or per-setup coolant override UI (selection + dwell now available).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
