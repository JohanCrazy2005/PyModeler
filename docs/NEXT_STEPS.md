# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (next run)
- [ ] Full Loft mesh generation with multi-section resampling, start_offset alignment, and optional guide rails (currently basic/stub).
- [ ] Pattern mesh quality improvements (true oriented instances along path, better circular/rectangular).
- [ ] Optional geometry kernel evaluation (if pure-Python limits become blocking).
- [ ] Further Boolean edge cases (non-manifold recovery, multi-body results).
- [ ] Richer toolpath strategies / stock-driven job creation from selected parts.
- [ ] Sheet-metal unfold refinements (multi-body / true unfold beyond linear chains).
- [ ] Optional: stock visualization overlay in toolpath preview / 3D viewport.

## Next priorities
1. Restore/improve Loft real mesh quality (resampling, guide rails, multi-profile).
2. Pattern orientation and quality improvements.
3. CAM enhancements: stock-driven job creation, richer strategies.
4. Boolean robustness edge cases.
5. Geometry kernel evaluation if pure-Python mesh ops become limiting.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.

