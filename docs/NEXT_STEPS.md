# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (next run)
- [ ] Full Sweep / Loft / Pattern mesh generation (restore and expand beyond basic translations; arc/spline paths, guide rails, resampling).
- [ ] Optional geometry kernel evaluation (if pure-Python limits become blocking).
- [ ] Further Boolean edge cases (non-manifold recovery, multi-body results).
- [ ] Richer toolpath strategies / stock-driven job creation from selected parts.
- [ ] Sheet-metal unfold refinements (multi-body / true unfold beyond linear chains).
- [ ] Optional: stock visualization overlay in toolpath preview / 3D viewport.

## Next priorities
1. Restore/improve Sweep, Loft, and Pattern real mesh quality (arc paths, resampling, guide rails).
2. CAM enhancements: stock-driven job creation, richer strategies.
3. Boolean robustness edge cases.
4. Geometry kernel evaluation if pure-Python mesh ops become limiting.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
