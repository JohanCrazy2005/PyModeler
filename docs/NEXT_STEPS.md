# Immediate Next Steps

Updated after fixing collection-time import gaps (Camera, hex_to_rgb, ViewportMaterial, hit-test re-exports, gizmo helpers, DXF export stubs, residual mesh stubs).

## Just Completed
- Added Camera (orbit/pan/zoom/get_eye), hex_to_rgb, ViewportMaterial to viewport.py.
- Re-exported hit_test_nearest_edge / hit_test_nearest_face / hit_test_*_along_ray and improved hit_test_gizmo_axis.
- Added generate_ring_points / generate_arrow_base_points.
- ViewportWidget now has camera, toolpath/stock overlays, project_world_to_screen, and richer set_object_material.
- Implemented basic export_sketch_to_dxf / export_profiles_to_dxf / import_dxf_to_sketch (plus add_ordinate_group stub).
- Added compute_residual_mesh / compute_nonrect_residual_mesh stubs in toolpath.py.
- Fixed broken tests/test_feature_tree.py placeholder.
- Core non-Qt tests for these modules now pass; remaining collection failures are environment Qt/libEGL only.

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
3. Flesh out full DXF dimension/import paths (angular, ordinate, bulge-aware polylines, spline/ellipse) to match remaining test expectations.
4. Complete residual visualization integration (non-rect paths, stock picker UI wiring).

## After that
- G41/G42 wear / compensation modes more completely wired (currently emitted as G41/G42 Dnn).
- Further CAM polish (rest machining integration with adaptive, multi-setup adaptive params per job).
- Assembly shop-drawing transform/merge path (matmul dimension error on empty transforms).
- Optional: persist Multi-Setup dialog settings / more job parameters (feeds, depths) in the UI.

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- All six schema strategies emit usable paths; adaptive densifies outer passes for zigzag/facing/spiral/morph/archimedean.
- Application remains runnable: `python -m pymodeler`.
