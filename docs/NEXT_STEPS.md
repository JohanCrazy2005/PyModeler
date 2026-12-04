# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (next run)
- [ ] Further Boolean edge cases (non-manifold recovery, multi-body results).
- [ ] Richer toolpath strategies / stock-driven job creation from selected parts.
- [ ] Sheet-metal unfold refinements (multi-body / true unfold beyond linear chains).
- [ ] Optional: stock visualization overlay in toolpath preview / 3D viewport.
- [ ] Optional geometry kernel evaluation (if pure-Python limits become blocking).
- [ ] Restore full Sweep / Loft / Pattern mesh generation (currently stubs; Boolean integration already prepared).

## Next priorities
1. Boolean robustness edge cases.
2. CAM enhancements: stock-driven job creation, richer strategies.
3. Full Sweep / Loft / Pattern mesh generation.
4. Geometry kernel evaluation if pure-Python mesh ops become limiting.
5. Sheet-metal unfold refinements.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
