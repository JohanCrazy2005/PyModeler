# Next Steps

Last updated after landing parameter autocomplete in PropertyPanel.

## Just Completed
- PropertyPanel expression fields (distance, offset, direction) now have QCompleter populated with current parameter names, math functions, constants, and common unit suffixes
- Placeholders updated to mention unit suffixes (e.g. 10 mm, 30 deg)
- Unit test verifies completer contents include parameters, functions, and units
- Main branch remains runnable

## Immediate Next Priorities
1. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
2. Further CAM polish (e.g. lead arc side selection, multi-profile support).
3. Contour flange from selected sketch entities or face edges (beyond latest-sketch convenience).
4. Richer expression UX (inline unit parsing feedback, function argument hints).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
