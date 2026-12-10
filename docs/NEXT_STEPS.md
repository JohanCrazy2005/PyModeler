# Next Steps

Last updated after landing selected-entity and mesh-edge support for Contour Flange.

## Just Completed
- extract_open_polyline now accepts optional entity_ids to restrict to selected sketch lines
- extract_polyline_from_mesh_edges chains selected unique mesh edges into an open polyline
- ContourFlangeDialog has sketch combo + "Load from selected Sketch" and "Load from selected Edges" buttons
- Unit tests cover selected-entity filtering and single-edge mesh extraction
- Main branch remains runnable

## Immediate Next Priorities
1. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
2. Richer expression UX (inline unit parsing feedback, function argument hints).
3. Further CAM polish (e.g. lead arc direction G02/G03 choice, helical entry).
4. Contour flange from face-loop selection or multi-edge with angle variation.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
