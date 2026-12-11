# Next Steps

Last updated after expanding CadQuery bridge with linear-chain flat-length + optional solid plate.

## Just Completed
- Expanded optional CadQuery bridge (`sheet_metal_brep.py`) with `unfold_linear_chain`
- Always computes real flat length via pure-Python bend allowance (multi-bend linear chain)
- When CadQuery is present, builds a flat plate solid of the developed length and reports volume
- Unit tests cover correct flat length (independent of CadQuery) and never-raise behavior
- Main branch remains runnable

## Immediate Next Priorities
1. Document the exact CadQuery API surface still needed for true folded multi-bend B-Rep solids (or implement a simple bent solid approximation).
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
