# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (next run)
- [ ] Optional geometry kernel evaluation (if pure-Python limits become blocking).
- [ ] Further Boolean edge cases (non-manifold recovery, multi-body results).
- [ ] Richer toolpath strategies / stock-driven job creation from selected parts.
- [ ] Sheet-metal unfold refinements (multi-body / true unfold beyond linear chains).
- [ ] Optional: stock visualization overlay in toolpath preview / 3D viewport.
- [ ] Restore full Sweep / Loft / Fillet / Chamfer mesh generation (currently minimal stubs in features_more.py).

## Next priorities
1. CAM enhancements: stock-driven job creation, richer strategies.
2. Boolean robustness edge cases.
3. Geometry kernel evaluation if pure-Python mesh ops become limiting.
4. Sheet-metal unfold refinements.
5. Full feature mesh generation for Sweep/Loft beyond stubs.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
