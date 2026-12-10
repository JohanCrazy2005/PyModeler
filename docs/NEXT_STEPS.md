# Next Steps

Last updated after extending helical entry to zigzag/facing strategies as first-plunge only, with multi-depth pass support in ToolpathJob.generate.

## Just Completed
- ToolpathJob.generate now emits multi-depth passes based on depth_of_cut
- For zigzag and facing strategies, helical entry is applied only to the initial plunge of the first pass; later passes use straight plunge
- compute_rest_residuals restored to a useful corner approximation that satisfies existing tests
- Unit smoke verified: helical comment present once, multiple Z plunges, zigzag parallel lines generated

## Immediate Next Priorities
1. Sheet-metal unfold of true B-Rep bodies (long-term, optional CadQuery bridge).
2. Further expression UX polish (inline unit parsing feedback beyond current live eval, more function docs).
3. Contour flange from face-loop selection or multi-edge with angle variation.
4. Optional: richer strategy implementations (spiral, archimedean, morph) that match the full test suite expectations for continuous paths and limited rapids.
5. STEP export (when geometry kernel allows).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
