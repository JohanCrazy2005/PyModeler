# Next Steps

Last updated after noting helical entry fields are in the schema; class-level generate support and UI exposure remain the next concrete increments.

## Just Completed
- Helical entry parameters (helical_entry, helix_radius, helix_pitch, lead_arc_cmd) added to toolpath.schema.json
- Living documents updated to reflect Phase 4 CAM progress

## Immediate Next Priorities
1. Complete helical entry support inside ToolpathJob.__init__ / generate(): when helical_entry=true and helix_radius>0 emit multi-turn G02/G03 helical plunge (decreasing Z) before the main path; honor lead_arc_cmd and helix_pitch. Add unit tests for emission, round-trip, and disabled default.
2. Expose helical entry, helix_radius, helix_pitch and lead_arc_cmd in PropertyPanel and Create/CAM dialogs.
3. Further expression UX polish (inline unit parsing feedback, more function docs).
4. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
5. Contour flange from face-loop selection or multi-edge with angle variation.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
