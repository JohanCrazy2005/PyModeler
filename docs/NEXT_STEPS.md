# Next Steps

Last updated after adding viewport edge selection → generate holes directly from a joinery rule.

## Just Completed
- edge_geometry_from_selection helper extracts length/start/direction from selected mesh edge(s).
- JoineryRulesDialog gains "Generate Holes…" (manual length) and "Generate from Edge…" (viewport selection) buttons.
- Both paths call generate_hole_features and add HoleFeatures to the active Part feature history when available.
- Tests cover the geometry extraction + hole generation path. Tests green.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further unit polish (remaining labels, status bar if more rates exposed).
5. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
6. Optional: deeper joinery integration (auto-suggest from selected faces / materials, apply rule to generate features from real selected edges).
7. Optional: multi-edge chain support for hole generation (currently single edge / simple open chain).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
