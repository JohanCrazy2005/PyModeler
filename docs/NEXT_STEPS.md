# Next Steps

Last updated after adding fastener position suggestion helpers to JoineryRules.

## Just Completed
- compute_fastener_positions(length, spacing, edge_distance) returns ordered centre positions along an edge.
- JoineryRules.suggest_fastener_positions(length, rule_id= or rule=) uses a rule's spacing/edge_distance.
- Handles short edges, missing spacing, and zero edge distance correctly.
- Tests for both helpers added; joinery suite green.

## Immediate Next Priorities
1. Optional: UI exposure of fastener positions (preview markers or auto-generate Hole features from a selected edge + rule).
2. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
3. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
4. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
5. Optional: further unit polish (remaining labels, status bar if more rates exposed).
6. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
7. Optional: deeper joinery integration (auto-suggest from selected faces / materials, apply rule to generate features).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
