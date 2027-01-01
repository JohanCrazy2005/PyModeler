# Immediate Next Steps

Updated after implementing residual mesh computation, non-rect offset residual, stock Boolean residual, and rest-machining G-code integration.

## Just Completed
- Implemented `compute_rest_residuals` (four corner squares, residual_area, corner_side = previous_tool/2).
- Implemented `compute_residual_mesh` (pure-Python four corner prisms Mesh named ResidualCorners, volume_estimate).
- Implemented `compute_nonrect_residual_mesh` (centroid-scale inward offset + prism Mesh, pure_offset_prisms method).
- Implemented `create_stock_box` (AABB-correct stock Mesh) and `compute_residual_against_stock` (AABB fallback + optional trimesh Boolean).
- Implemented `extract_clearing_regions_from_mesh` and `attach_boolean_residual` so residual meshes feed rest-machining jobs.
- Rest-machining G-code now emits “Rest residual region” / “Rest region” comments with corner names and residual-only paths.
- Tests covering residual visualization, non-rect residual, stock residual, and toolpath integration all pass.

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
3. Stock picker UI wiring in residual visualization (connect Multi-Setup / Toolpath dialogs to list_stock_mesh_candidates + overlay).
4. Further CAM polish (rest machining + adaptive stepover combined, multi-setup adaptive params per job).

## After that
- G41/G42 wear / compensation modes more completely wired (currently emitted as G41/G42 Dnn).
- Optional: persist Multi-Setup dialog settings / more job parameters (feeds, depths) in the UI.
- Analytic STEP surfaces (deferred until geometry kernel).

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- Residual computation is pure-Python (prisms / offset) with optional Boolean when trimesh engines are present.
- Application remains runnable: `python -m pymodeler`.
