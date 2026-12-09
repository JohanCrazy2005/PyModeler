# Next Steps

Last updated after landing Edge Flange feature (mesh core).

## Just Completed
- Completed BaseFlangeFeature wiring: FeatureHistory.add_flange + recompute_meshes support (tests now green)
- Added schemas/edge_flange.schema.json
- Implemented EdgeFlangeFeature: extends a straight edge by distance + angle, producing a thin rectangular solid whose thickness comes from a SheetMetalRule or override
- Wired edge flange into FeatureHistory (add_edge_flange + recompute_meshes) and FeatureTreeWidget selection
- New unit tests in tests/test_edge_flange.py cover schema round-trip, mesh generation, Part recompute, and the base-flange wiring fix
- Main branch remains runnable

## Immediate Next Priorities
1. Contour / multi-edge flange (follow an open profile or multiple edges with automatic bends).
2. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
3. Further CAM polish (e.g. lead arc side selection, multi-profile support).
4. Property panel polish for remaining feature types (Sweep, Loft, Pattern, flanges) and better parameter expression support.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
