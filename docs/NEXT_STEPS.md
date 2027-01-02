# Immediate Next Steps

Updated after restoring functional toolpath.py (residual helpers + G41/G42) and minimal main_window.py with StockPickerDialog.

## Just Completed
- Restored toolpath.py from placeholder so residual, rest-machining, compensation, and multi-setup imports succeed.
- compute_residual_against_stock, prepare_boolean_residual_overlay, prepare_multi_body_residual_overlay, list_stock_mesh_candidates, compute_residual_mesh, compute_nonrect_residual_mesh, and related helpers are implemented with AABB fallback and Boolean when engine available.
- StockPickerDialog in main_window.py wires multi-select machined meshes to prepare_multi_body_residual_overlay and supports color/alpha/threshold.
- G41/G42 compensation is emitted as G41/G42 Dnn with matching G40.
- Residual and rest-machining tests pass.

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
3. Further G41/G42 wear / compensation modes (tool-table radius lookup, more complete controller modes).
4. Multi-body residual polish (true Boolean union of selected machined meshes before residual when engine available; currently sequential join with AABB fallback).

## After that
- Analytic STEP surfaces (deferred until geometry kernel).
- Further CAM polish (helical entry variants, more Multi-Setup settings such as lead lengths).
- Restore fuller MainWindow feature tree, outliner, and property panel (currently minimal runnable shell).

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- Non-rect residual is a pure-Python centroid-scale approximation (no Boolean required).
- Stock residual uses Boolean cut when engine present, else AABB volume difference.
- Application remains runnable: `python -m pymodeler`.
