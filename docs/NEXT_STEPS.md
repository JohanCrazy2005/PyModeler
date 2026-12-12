# Next Steps

Last updated after adding automatic mapping of a selected viewport edge to the Contour Flange break-edge index.

## Just Completed
- Added find_face_edge_index() that maps a unique mesh edge index (viewport selection order) to the sequential 0-based edge index on a given face.
- ContourFlangeDialog._load_from_face now auto-detects a selected edge belonging to the chosen face and sets the Break edge spinbox accordingly before extracting the open polyline.
- New unit test covers correct mapping, non-belonging edges, and invalid indices.
- Main branch remains importable; face-loop and mapping helpers verified.

## Immediate Next Priorities
1. Optional: persist open non-modal dialogs across feature selection changes or offer a "pin" option.
2. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
3. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
4. Optional: further expression polish (hover docs, unit preference display, error highlighting).
5. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
