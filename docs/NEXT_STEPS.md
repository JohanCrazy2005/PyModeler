# Immediate Next Steps

Updated after viewport residual mesh rendering polish (semi-transparent overlay material).

## Highest priority
1. Deeper integration of residual volume into rest-machining toolpath generation (use Boolean residual regions when available).
2. Optional trueform Boolean engine preference when packaging is stable.

## After that
- Continue small manufacturing polish items.
- Further viewport rendering improvements (full mesh draw path with materials).

## Notes
- Viewport residual overlay polish: `ViewportWidget.set_residual_overlay(mesh, color, alpha, name)` stores a residual mesh together with a simple semi-transparent material (RGB + alpha). Default residual look is red at α≈0.35–0.4. `get_residual_overlay_state()` provides a headless-safe summary for tests/UI. `clear_residual_overlays()` removes them. The Manufacturing → “Show Residual Overlay…” action now registers the pure-Python residual mesh with a semi-transparent red overlay in addition to the existing SceneObject + stock corner boxes.
- Robust parametric transform: `apply_scale_to_sketch` now accepts `resolve=True` (default). After geometric non-uniform scale of unlocked points/radii and proportional numeric dimension update, it calls `sketch.solve()` when available so constraints are re-satisfied. Radii use geometric mean for better isotropic behavior. Tests cover constraint preservation after non-uniform scale.
- True residual volume analysis: `create_stock_box` + `compute_residual_against_stock` performs stock − machined Boolean cut (trimesh + optional manifold3d/trueform) with AABB volume-difference fallback. Returns mesh, volume, method, notes. Tests cover box creation, residual computation, and fallback path.
- Optional manifold3d Boolean kernel is already integrated (preferred when installed via trimesh.boolean); status reporter and tests exist. Marked complete.
- Residual overlay UI: Manufacturing → “Show Residual Overlay…” computes pure-Python four-corner prism residual mesh, adds it as a schema-validated SceneObject, sets viewport stock overlays for the four residual regions, and now also sets a semi-transparent residual mesh overlay.
- All major data still validated against JSON schemas in schemas/.
