# Next Steps

Last updated after landing helical entry support in ToolpathJob (schema + generate).

## Just Completed
- ToolpathJob schema and class now accept helical_entry, helix_radius, helix_pitch, and lead_arc_cmd
- When helical_entry is true and helix_radius > 0, generate() emits a multi-turn circular helical plunge (G02/G03 arcs with decreasing Z) before the main path
- lead_arc_cmd selects the arc direction for the helix (default G03)
- Unit tests cover helical emission, round-trip, and default-disabled behavior
- Main branch remains runnable; all existing toolpath tests pass

## Immediate Next Priorities
1. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
2. Further expression UX polish (inline unit parsing feedback beyond current live eval, more function docs).
3. Expose helical entry and lead_arc_cmd in PropertyPanel / Create dialogs for CAM jobs.
4. Contour flange from face-loop selection or multi-edge with angle variation.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
