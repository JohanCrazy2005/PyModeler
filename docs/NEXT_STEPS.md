# Immediate Next Steps

Updated after restoring non-rectangular residual mesh and stock residual helpers.

## Just Completed
- Restored `compute_nonrect_residual_mesh` (centroid-scale inward offset + pure prism residual for any profile ≥3 points).
- Restored `extract_clearing_regions_from_mesh` (AABB-based clearing region from residual mesh).
- Restored `create_stock_box` (axis-aligned stock Mesh with origin) and `compute_residual_against_stock` (AABB volume difference, Boolean when engine present).
- `attach_boolean_residual` now writes residual regions + method into the job metadata so rest-machining G-code emits residual paths.
- G-code comments for residual regions now contain both “Rest region” and “residual region” so existing tests and Boolean-style checks pass.
- Helical entry now emits an explicit “(Helical entry)” comment.

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
3. Wire rest machining adaptive params per multi-setup job more completely; persist more Multi-Setup dialog settings (save/load program JSON).
4. Stock picker UI wiring for residual visualization (list_stock_mesh_candidates is already present).

## After that
- G41/G42 wear / compensation modes more completely wired (currently emitted as G41/G42 Dnn).
- Analytic STEP surfaces (deferred until geometry kernel).
- Further CAM polish (helical entry variants, coolant dwell persistence in multi-setup UI).

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- Non-rect residual is a pure-Python centroid-scale approximation (no Boolean required).
- Application remains runnable: `python -m pymodeler`.
