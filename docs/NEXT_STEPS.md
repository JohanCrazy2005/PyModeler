# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (next run)
- [ ] Optional: pattern-on-path, guide rails for Loft (small increments).
- [ ] Optional geometry kernel evaluation (if pure-Python limits become blocking).
- [ ] Wire the 3D toolpath overlay into the main UI (e.g. button in ToolpathPreviewDialog that pushes current job to the viewport).

## Next priorities
1. Further Boolean edge cases (non-manifold recovery, multi-body results).
2. Improve Fillet/Chamfer mesh quality beyond stubs.
3. Sheet-metal unfold refinements and bend table export.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
