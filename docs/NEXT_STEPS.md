# Next Steps

Last updated after adding optional CadQuery B-Rep sheet-metal unfold stub.

## Just Completed
- Optional CadQuery bridge (`sheet_metal_brep.py`) with status reporter and simple plate stub
- Geometry kernel status now reports CadQuery availability
- Help → Geometry Kernel Status shows the new backend
- Unit tests cover the stub (never raises; clear fallback when missing)
- Main branch remains runnable

## Immediate Next Priorities
1. Expand the CadQuery bridge toward a real multi-bend unfold (or document the exact API surface needed).
2. Further expression UX polish (inline unit parsing feedback beyond current live eval, more function docs).
3. Optional: richer strategy implementations (spiral, archimedean, morph) that match the full test suite expectations for continuous paths and limited rapids.
4. Optional: allow Contour Flange to start from a closed face loop and auto-open at a user-chosen edge / break point.
5. Optional: persist open non-modal dialogs across feature selection changes or offer a "pin" option.
6. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
