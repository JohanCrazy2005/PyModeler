# Next Steps

Last updated after adding unit-aware dimension text formatting to shop drawings.

## Just Completed
- Shop-drawing DXF linear dimensions now include explicit unit suffixes via text overrides (e.g. "50 mm" or "1 in").
- New helper `_format_dim_text` applies sensible precision (integer/1-decimal for mm, up to 3 decimals stripped for inches).
- Tests verify the formatted text appears in the exported DXF for both mm and inches.
- Main branch stays runnable; existing unit scaling of geometry remains unchanged.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: richer shop drawings (true section views, hidden-line removal, assembly views).
5. Optional: further joinery polish (bulk import, rule templates, etc.).
6. Optional: further unit polish (tooltips, remaining labels).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
