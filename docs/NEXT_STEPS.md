# Immediate Next Steps

Updated after fixing StockPickerDialog residual wiring (call signature + return type) and making prepare_boolean_residual_overlay actually compute residual.

## Just Completed
- StockPickerDialog now calls prepare_boolean_residual_overlay / compute_residual_against_stock correctly (single Mesh, dict return).
- Residual overlay dict is built from volume / method / mesh; threshold filtering works.
- compute_residual_against_stock uses Boolean op "cut" (matches mesh_boolean).
- prepare_boolean_residual_overlay computes real residual and supplies UI fields.
- list_stock_mesh_candidates prefers stock-named objects.
- Residual tests pass (AABB fallback when no Boolean engine).

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
3. G41/G42 wear / compensation modes more completely wired (currently emitted as G41/G42 Dnn).
4. Multi-body residual (union of selected machined meshes before residual) when Boolean engine is available.

## After that
- Analytic STEP surfaces (deferred until geometry kernel).
- Further CAM polish (helical entry variants, more Multi-Setup settings such as lead lengths).

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- Non-rect residual is a pure-Python centroid-scale approximation (no Boolean required).
- Stock residual uses Boolean cut when engine present, else AABB volume difference.
- Application remains runnable: `python -m pymodeler`.
