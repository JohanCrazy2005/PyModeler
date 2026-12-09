# Next Steps

Last updated after adding IJK support and variable sweep for CAM lead arcs.

## Just Completed
- Sketch profile toolpaths now extract real line/arc segments (extract_profile_segments implemented)
- Lead-in / lead-out arcs support arc_format="IJK" (emits I/J center offsets) in addition to R
- Variable sweep angles are honored when computing lead arc geometry
- Added unit test covering IJK lead arcs and non-90 sweeps
- Existing lead and profile tests continue to pass
- Main branch remains runnable

## Immediate Next Priorities
1. Allow editing / suppressing / renaming sketch placeholders from the feature tree UI.
2. Full flange / edge-flange features once geometry kernel decision is locked (mesh + optional manifold3d remains the strategy).
3. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
4. Further CAM polish (e.g. lead arc side selection, multi-profile support).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
