# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (next run)
- [ ] Improve Fillet/Chamfer mesh quality beyond stubs (true edge bevels).
- [ ] Optional geometry kernel evaluation (if pure-Python limits become blocking).
- [ ] Further Boolean edge cases (non-manifold recovery, multi-body results).
- [ ] Richer toolpath strategies / stock-driven job creation from selected parts.
- [ ] Sheet-metal unfold refinements (multi-body / true unfold beyond linear chains).
- [ ] Optional: stock visualization overlay in toolpath preview / 3D viewport.
- [ ] Sweep feature real mesh generation (currently stub).

## Next priorities
1. Fillet/Chamfer real mesh quality.
2. Sweep real profile-along-path mesh.
3. CAM enhancements: stock-driven job creation, richer strategies.
4. Boolean robustness edge cases.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
