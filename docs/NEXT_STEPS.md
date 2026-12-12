# Next Steps

Last updated after adding Contour Flange support for opening a closed face loop at a user-chosen break edge.

## Just Completed
- extract_face_loop_polyline now accepts optional break_edge (0-based). When open_path=True it rotates the vertex sequence so the open polyline starts immediately after the chosen edge and ends at that edge's start vertex.
- ContourFlangeDialog gains a "Break edge (face load)" spinbox (default -1 = original order). "Load from selected Face" uses the value so a closed face loop can be auto-opened at the desired edge.
- New test covers rotation, wrap-around, out-of-range ignore, and closed-path behavior.
- Main branch remains importable; Contour Flange face-loop extraction tests pass.

## Immediate Next Priorities
1. Optional: persist open non-modal dialogs across feature selection changes or offer a "pin" option.
2. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
3. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
4. Optional: further expression polish (hover docs, unit preference display, error highlighting).
5. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
6. Optional: map a selected viewport edge to the corresponding face-edge index automatically when loading a Contour Flange from a face.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
