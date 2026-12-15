# Next Steps

Last updated after adding optional center lines to shop drawings.

## Just Completed
- Optional center lines (horizontal + vertical crosshairs) on orthographic views in shop-drawing DXF export (CENTER layer, slightly extended, toggleable via include_centerlines).
- Summary now reports has_centerlines.
- Tests cover presence/absence of center lines. All shop-drawing tests green.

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
