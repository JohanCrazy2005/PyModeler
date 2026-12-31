# Immediate Next Steps

Updated after implementing adaptive stepover path geometry for zigzag and facing strategies.

## Just Completed
- Adaptive stepover now affects actual path generation (not only estimated_length): zigzag and facing use smaller local steps near outer boundaries when adaptive_stepover=True.
- emit_rectangular_fill accepts adaptive_stepover / adaptive_outer_factor; ToolpathJob.generate passes them through.
- Extended tests/test_toolpath_adaptive.py; denser G01 count verified for zigzag. All pocket tests pass.

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Extend adaptive stepover to spiral / morph / archimedean strategies (variable radial pitch).
- G41/G42 wear / compensation modes fully wired into emission (currently schema-supported).
- Optional: expose strategy + climb/conventional + adaptive in Multi-Setup / toolpath UI dialogs.

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- All six schema strategies (concentric, zigzag, spiral, archimedean, morph, facing) emit usable paths; adaptive densifies outer passes for zigzag/facing.
- Application remains runnable: `python -m pymodeler`.
