# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (next run)
- [x] UI exposure for branched flat-pattern generation / preview (Manufacturing → Branched Flat Pattern… dialog with sample tree, generate, DXF text).  # done 2026-12-05
- [x] Optional geometry kernel evaluation (if pure-Python limits become blocking).  # done 2026-12-05: research note + status reporter; mesh+manifold recommended
- [ ] Further CAM polish (rest machining, rough/finish sequencing, better tool-change handling).
- [ ] Stock visualization refinements and multi-body sheet-metal UI polish.
- [ ] Interactive flat-pattern canvas preview (beyond text).

## Next priorities
1. Further CAM polish (rest machining, rough/finish sequencing, better tool-change handling).
2. Stock visualization refinements and multi-body sheet-metal UI polish.
3. Interactive flat-pattern canvas preview (beyond text).
4. Optional trueform Boolean engine preference if packaging remains stable.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
