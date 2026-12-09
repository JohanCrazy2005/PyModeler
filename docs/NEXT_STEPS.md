# Next Steps

Last updated after landing sketch-derived open polyline extraction for Contour Flange.

## Just Completed
- Added extract_open_polyline(sketch) that chains non-construction lines into a world-space 3D polyline (plane transform included)
- Contour Flange dialog now has a "Load from latest Sketch" button that populates points from the active part's most recent sketch
- Unit tests cover simple chains, offset planes, rejection of closed profiles, and single-line cases
- Main branch remains runnable; new and existing contour flange tests pass

## Immediate Next Priorities
1. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
2. Further CAM polish (e.g. lead arc side selection, multi-profile support).
3. Better parameter expression support (autocomplete, unit suffixes in property fields).
4. Contour flange from selected sketch entities or face edges (beyond latest-sketch convenience).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
