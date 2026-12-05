# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (next run)
- [ ] Stock visualization overlay in toolpath preview / 3D viewport.
- [ ] Optional geometry kernel evaluation (if pure-Python limits become blocking).
- [ ] Further sheet-metal: branched / tree-structured unfold (beyond independent linear bodies).
- [x] Sheet-metal multi-body flat patterns (independent linear chains laid out with margin + combined DXF).  # done 2026-12-05

## Next priorities
1. Stock visualization overlay in toolpath preview / 3D viewport.
2. Branched / tree-structured sheet-metal unfold (Y-junctions, multiple outgoing bends).
3. Geometry kernel evaluation if pure-Python mesh ops become limiting.
4. Further CAM polish (adaptive for facing, multi-part jobs).

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
