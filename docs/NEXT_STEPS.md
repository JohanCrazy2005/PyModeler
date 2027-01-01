# Immediate Next Steps

Updated after extending adaptive stepover (variable radial pitch) to spiral, morph, and archimedean strategies.

## Just Completed
- Adaptive stepover now applies to spiral (concentric loops), archimedean, and morph strategies: smaller radial pitch / denser passes near the outer boundary when adaptive_stepover=True.
- emit_rectangular_fill implements variable local_step / local_pitch / local_dscale for those strategies.
- Extended tests/test_toolpath_adaptive.py with denser-G01 verification for spiral/morph/archimedean. All adaptive tests pass.

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- G41/G42 wear / compensation modes fully wired into emission (currently schema-supported).
- Optional: expose strategy + climb/conventional + adaptive in Multi-Setup / toolpath UI dialogs.
- Further CAM polish (rest machining integration with adaptive, multi-setup adaptive params).

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- All six schema strategies (concentric, zigzag, spiral, archimedean, morph, facing) emit usable paths; adaptive densifies outer passes for zigzag/facing/spiral/morph/archimedean.
- Application remains runnable: `python -m pymodeler`.
