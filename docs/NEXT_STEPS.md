# Next Steps

Last updated after exposing helical entry controls in ToolpathPreviewDialog and fully restoring ToolpathJob helical generation.

## Just Completed
- Restored full `toolpath.py` (was accidentally reduced to a placeholder on main) and re-applied helical entry support end-to-end
- ToolpathJob schema fields: `helical_entry`, `helix_radius`, `helix_pitch`, `lead_arc_cmd`
- `_emit_helical_plunge` emits multi-turn G02/G03 arcs with decreasing Z; integrated into pocket/contour plunge paths
- ToolpathPreviewDialog now exposes Helical entry checkbox, helix radius/pitch spins, and Lead/helix arc (G02/G03) combo; live regenerate
- Unit tests: helical emission, round-trip, default-disabled, and UI control wiring
- All 29 toolpath tests + helical UI test green; main stays runnable

## Immediate Next Priorities
1. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
2. Further expression UX polish (inline unit parsing feedback beyond current live eval, more function docs).
3. Contour flange from face-loop selection or multi-edge with angle variation.
4. Optional: helical first-plunge only for zigzag/facing strategies (currently concentrated on concentric/contour).
5. STEP export (when geometry kernel allows).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
