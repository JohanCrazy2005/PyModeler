# Next Steps

Last updated after adding direction-vector transform support when placing joinery holes into local Parts.

## Just Completed
- Added `Transform.inverse_transform_vectors` (inverse linear part only) for world→local direction conversion.
- Extended `place_holes_into_parts` so that HoleFeature.direction vectors are also transformed into the SceneObject's local frame (normalized to preserve original magnitude).
- Added `test_place_holes_transforms_direction_for_rotated_body` covering a 90° Z-rotation case. All local-placement tests pass.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further unit polish (remaining labels, status bar if more rates exposed).
5. Optional: use body mesh AABB more broadly where still falling back to sketch extents.
6. Optional: deeper joinery integration (auto-suggest from selected faces / materials).
7. Optional: residual analysis / rest machining polish for CAM.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
