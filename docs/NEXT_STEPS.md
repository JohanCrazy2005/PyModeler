# Next Steps

Last updated after landing lead-arc G02/G03 choice and live expression feedback in PropertyPanel.

## Just Completed
- generate_sketch_profile_gcode and _compute_lead_arc now accept lead_arc_cmd ("G02" or "G03"); default remains G03 for compatibility
- Rotation sign of the free end of the lead arc flips for clockwise (G02) arcs
- PropertyPanel shows live evaluation result, error, or function argument hint on expression fields (distance/offset)
- Unit tests cover G02 lead arcs and default G03 behavior
- Main branch remains runnable

## Immediate Next Priorities
1. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
2. Further expression UX polish (inline unit parsing feedback beyond current live eval, more function docs).
3. Further CAM polish (helical entry, lead arc direction exposed in UI/job schema).
4. Contour flange from face-loop selection or multi-edge with angle variation.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
