# Next Steps

Last updated after adding feed-rate display unit conversion in toolpath preview.

## Just Completed
- ToolpathPreviewDialog feed spinbox now respects display unit preference:
  - Shows mm/min or in/min with appropriate suffix and decimals
  - Converts on the fly (internal ToolpathJob.feed always remains mm/min)
  - Tooltip explains the conversion
- Existing length controls (depth of cut, helix radius/pitch, estimated length) already unit-aware
- Main branch remains runnable; no schema changes

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
5. Optional: further joinery polish (bulk import, rule templates, etc.).
6. Optional: further unit polish (remaining labels, status bar feed rates if exposed, plunge feed).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
