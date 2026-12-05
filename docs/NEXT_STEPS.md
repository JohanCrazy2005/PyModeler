# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (next run)
- [ ] Sheet-metal unfold refinements (multi-body / true unfold beyond linear chains).
- [ ] Optional: stock visualization overlay in toolpath preview / 3D viewport.
- [ ] Optional geometry kernel evaluation (if pure-Python limits become blocking).
- [x] Richer toolpath strategies / stock-driven job creation from selected parts.  # done 2026-12-05 (facing strategy + create_toolpath_from_part)

## Next priorities
1. Sheet-metal unfold refinements (multi-body / true unfold).
2. Stock visualization overlay in toolpath preview / 3D viewport.
3. Geometry kernel evaluation if pure-Python mesh ops become limiting.
4. Further CAM polish (adaptive for facing, multi-part jobs).

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
