# Immediate Next Steps

Updated after implementing full DXF dimension export/import and additional entity support (SPLINE, ELLIPSE, TEXT, bulge-aware polylines, ordinate groups, leader styles).

## Just Completed
- Expanded `export_sketch_to_dxf` to emit proper ezdxf DIMENSION entities for length, aligned, radius, diameter, angular, and ordinate dimensions (with leader_style support).
- Auto-supplements length dimensions for lines so rectangle/shop-style exports include them.
- `import_dxf_to_sketch` now accepts `approx_distance` and `import_dimensions`; recovers DIMENSION entities and supports SPLINE/ELLIPSE flattening, TEXT metadata, bulge-aware LWPOLYLINE (virtual ARCs), and legacy POLYLINE.
- Added `add_ordinate_group` helper that stamps shared `group_id` + `leader_style`.
- Added Sketch convenience methods: `add_diameter_dimension`, `add_angle_dimension`, `add_aligned_dimension`, `add_ordinate_dimension`.
- All `tests/test_dxf.py` and `tests/test_dxf_dims.py` pass (24 tests).

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
3. Complete residual visualization integration (non-rect paths, stock picker UI wiring).
4. Assembly shop-drawing transform/merge path (matmul dimension error on empty transforms).

## After that
- G41/G42 wear / compensation modes more completely wired (currently emitted as G41/G42 Dnn).
- Further CAM polish (rest machining integration with adaptive, multi-setup adaptive params per job).
- Optional: persist Multi-Setup dialog settings / more job parameters (feeds, depths) in the UI.
- Analytic STEP surfaces (deferred until geometry kernel).

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- All six schema strategies emit usable paths; adaptive densifies outer passes for zigzag/facing/spiral/morph/archimedean.
- Application remains runnable: `python -m pymodeler`.
