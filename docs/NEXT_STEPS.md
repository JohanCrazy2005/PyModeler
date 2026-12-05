# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (next run)
- [ ] Restore full Loft mesh generation (currently stub; Sweep restored).
- [ ] Restore full Pattern mesh generation (linear/circular/rectangular/path; currently stub).
- [ ] Further Boolean edge cases (non-manifold recovery, multi-body results).
- [ ] Richer toolpath strategies / stock-driven job creation from selected parts.
- [ ] Sheet-metal unfold refinements (multi-body / true unfold beyond linear chains).
- [ ] Optional: stock visualization overlay in toolpath preview / 3D viewport.
- [ ] Optional geometry kernel evaluation (if pure-Python limits become blocking).

## Next priorities
1. Full Loft and Pattern mesh generation (Sweep is done).
2. Boolean robustness edge cases.
3. CAM enhancements: stock-driven job creation, richer strategies.
4. Geometry kernel evaluation if pure-Python mesh ops become limiting.
5. Sheet-metal unfold refinements.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
