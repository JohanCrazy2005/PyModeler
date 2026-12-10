# Next Steps

Last updated after landing multi-profile support for sketch contour toolpaths.

## Just Completed
- extract_profile_segments now groups connected line/arc segments into separate profiles
- generate_sketch_profile_gcode processes every profile, retracting to safe Z between them
- Optional lead_side ("left"/"right") parameter controls lead-arc approach side
- Unit test verifies two disconnected squares produce two plunges and both sets of coordinates
- Main branch remains runnable

## Immediate Next Priorities
1. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
2. Contour flange from selected sketch entities or face edges (beyond latest-sketch convenience).
3. Richer expression UX (inline unit parsing feedback, function argument hints).
4. Further CAM polish (e.g. lead arc direction G02/G03 choice, helical entry).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
