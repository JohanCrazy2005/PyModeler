# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (next run)
- [ ] Restore full Fillet / Chamfer mesh generation (call Mesh.bevel_edges from the feature classes; currently minimal stubs).
- [ ] Further Boolean edge cases (non-manifold recovery, multi-body results).
- [ ] Richer toolpath strategies / stock-driven job creation from selected parts.
- [ ] Sheet-metal unfold refinements (multi-body / true unfold beyond linear chains).
- [ ] Optional: stock visualization overlay in toolpath preview / 3D viewport.
- [ ] Optional geometry kernel evaluation (if pure-Python limits become blocking).

## Next priorities
1. Fillet / Chamfer features using true edge bevels.
2. CAM enhancements: stock-driven job creation, richer strategies.
3. Boolean robustness edge cases.
4. Geometry kernel evaluation if pure-Python mesh ops become limiting.
5. Sheet-metal unfold refinements.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
