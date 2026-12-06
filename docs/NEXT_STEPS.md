# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (next run)
- [x] Stock visualization refinements (semi-transparent filled faces + wireframe edges in 3D viewport) and multi-body sheet-metal UI polish (QPainter canvas preview in BranchedFlatPatternDialog).  # done 2026-12-06
- [x] Interactive flat-pattern canvas preview further polish (zoom/pan, arc rendering/highlighting, dimension labels on flanges, fit-view, mouse wheel + drag).  # done 2026-12-06
- [ ] Optional trueform Boolean engine preference if packaging remains stable.
- [ ] Basic rest-machining residual calculation (finish only leftover stock from prior tool).

## Next priorities
1. Basic rest-machining residual calculation.
2. Optional trueform Boolean engine preference if packaging remains stable.
3. Additional stock visualization options (dimension labels in 3D, multi-body stock).
4. Further CAM polish or sheet-metal relief/notch improvements.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
