# Immediate Next Steps

Updated after deeper residual volume integration into rest-machining toolpaths (Boolean regions).

## Highest priority
1. Optional trueform Boolean engine preference when packaging is stable (already preferred in mesh_boolean when installed).
2. Further viewport rendering improvements (full mesh draw path with materials).

## After that
- Continue small manufacturing polish items.
- Non-rectangular residual mesh via profile offset (compute_nonrect_residual_mesh still pending if desired).

## Notes
- Deeper residual integration: `extract_clearing_regions_from_mesh` splits a residual Mesh into bodies and returns 2D clearing rectangles (AABB projected, tool-radius inset). `attach_boolean_residual(job, stock, machined)` runs `compute_residual_against_stock`, stores residual_regions / volume / method in job.metadata. `ToolpathJob.generate()` prefers those Boolean residual regions when present and rest_machining is on; falls back to the classic four-corner squares otherwise. Tests cover region extraction and G-code emission.
- Viewport residual overlay polish: `ViewportWidget.set_residual_overlay(mesh, color, alpha, name)` stores a residual mesh together with a simple semi-transparent material (RGB + alpha). Default residual look is red at α≈0.35–0.4. `get_residual_overlay_state()` provides a headless-safe summary for tests/UI. `clear_residual_overlays()` removes them. The Manufacturing → “Show Residual Overlay…” action now registers the pure-Python residual mesh with a semi-transparent red overlay in addition to the existing SceneObject + stock corner boxes.
- Robust parametric transform: `apply_scale_to_sketch` now accepts `resolve=True` (default). After geometric non-uniform scale of unlocked points/radii and proportional numeric dimension update, it calls `sketch.solve()` when available so constraints are re-satisfied. Radii use geometric mean for better isotropic behavior. Tests cover constraint preservation after non-uniform scale.
- True residual volume analysis: `create_stock_box` + `compute_residual_against_stock` performs stock − machined Boolean cut (trimesh + optional manifold3d/trueform) with AABB volume-difference fallback. Returns mesh, volume, method, notes. Tests cover box creation, residual computation, and fallback path.
- Optional manifold3d Boolean kernel is already integrated (preferred when installed via trimesh.boolean); status reporter and tests exist. Marked complete.
- Residual overlay UI: Manufacturing → “Show Residual Overlay…” computes pure-Python four-corner prism residual mesh, adds it as a schema-validated SceneObject, sets viewport stock overlays for the four residual regions, and now also sets a semi-transparent residual mesh overlay.
- All major data still validated against JSON schemas in schemas/.
