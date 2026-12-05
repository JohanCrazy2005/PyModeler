# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (next run)
- [ ] Optional geometry kernel evaluation (if pure-Python limits become blocking).
- [x] Multi-part / multi-setup CAM jobs (combine multiple ToolpathJobs into a single program with shared setup).  # done 2026-12-05
- [x] Adaptive stepover for facing strategy (reduced engagement near stock edges).  # done 2026-12-05
- [x] Branched / tree-structured sheet-metal unfold (Y-junctions, multiple outgoing bends).  # done 2026-12-05
- [x] Stock visualization overlay in toolpath preview / 3D viewport.  # done 2026-12-05
- [x] Sheet-metal multi-body flat patterns (independent linear chains laid out with margin + combined DXF).  # done 2026-12-05

## Next priorities
1. Geometry kernel evaluation if pure-Python mesh ops become limiting.
2. UI exposure for multi-setup program creation / preview.
3. UI exposure for branched flat-pattern generation / preview.
4. Further CAM polish (rest machining, rough/finish sequencing, better tool-change handling).

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
