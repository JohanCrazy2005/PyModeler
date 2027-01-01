# Immediate Next Steps

Updated after restoring the truncated `toolpath.py` (stock/residual helpers + MultiSetup offsets + G41/G42 emission) and wiring overall AABB linear DIMENSION entities into part shop-drawing DXF export.

## Just Completed
- Restored full `src/pymodeler/core/toolpath.py` from the last known-good adaptive revision and re-applied controller-side G41/G42 + G40 emission.
- Package imports cleanly again: `create_stock_box`, `create_toolpath_from_part`, residual overlay helpers, offset-aware `MultiSetupProgram`.
- `export_part_shop_drawing_dxf(..., include_overall_dims=True)` creates a DIMENSIONS layer and two linear DIMENSION entities (width + height).
- CAM and part shop-drawing tests related to the above pass.

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
3. Repair remaining collection-time import gaps (PreferencesDialog, Camera, hex_to_rgb, hit_test_nearest_edge, DXF module stubs) so the full pytest suite collects cleanly.

## After that
- G41/G42 wear / compensation modes more completely wired (currently emitted as G41/G42 Dnn).
- Further CAM polish (rest machining integration with adaptive, multi-setup adaptive params per job).
- Assembly shop-drawing transform/merge path (matmul dimension error on empty transforms).
- Optional: persist Multi-Setup dialog settings / more job parameters (feeds, depths) in the UI.

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- All six schema strategies emit usable paths; adaptive densifies outer passes for zigzag/facing/spiral/morph/archimedean.
- Application remains runnable: `python -m pymodeler`.
