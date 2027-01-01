# Immediate Next Steps

Updated after fixing assembly shop-drawing transform application (matmul dimension error on empty/identity transforms).

## Just Completed
- Fixed `_collect_transformed_meshes` in `io/shop_drawing.py` to correctly apply `Transform` (location/rotation/scale) via `transform_points()` or a proper `matrix()` call.
- Empty/identity transforms now produce the expected unshifted geometry instead of raising a matmul dimension error.
- Fallback path uses `location` (not the non-existent `translation` attribute).
- Existing `tests/test_assembly_shop_drawing.py` continue to cover the path; identity and translated instances are now reliable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
3. Complete residual visualization integration (non-rect paths, stock picker UI wiring).
4. Further CAM polish (rest machining integration with adaptive, multi-setup adaptive params per job).

## After that
- G41/G42 wear / compensation modes more completely wired (currently emitted as G41/G42 Dnn).
- Optional: persist Multi-Setup dialog settings / more job parameters (feeds, depths) in the UI.
- Analytic STEP surfaces (deferred until geometry kernel).

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- All six schema strategies emit usable paths; adaptive densifies outer passes for zigzag/facing/spiral/morph/archimedean.
- Application remains runnable: `python -m pymodeler`.
