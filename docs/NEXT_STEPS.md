# Immediate Next Steps

Updated after robust parametric transform (non-uniform scale + constraint re-solve).

## Highest priority
1. Viewport residual mesh rendering polish (semi-transparent overlay material for Boolean residual).
2. Deeper integration of residual volume into rest-machining toolpath generation (use Boolean residual regions when available).

## After that
- Optional trueform Boolean engine preference when packaging is stable.
- Continue small manufacturing polish items.

## Notes
- Robust parametric transform: `apply_scale_to_sketch` now accepts `resolve=True` (default). After geometric non-uniform scale of unlocked points/radii and proportional numeric dimension update, it calls `sketch.solve()` when available so constraints are re-satisfied. Radii use geometric mean for better isotropic behavior. Tests cover constraint preservation after non-uniform scale.
- True residual volume analysis: `create_stock_box` + `compute_residual_against_stock` performs stock − machined Boolean cut (trimesh + optional manifold3d/trueform) with AABB volume-difference fallback. Returns mesh, volume, method, notes. Tests cover box creation, residual computation, and fallback path.
- Optional manifold3d Boolean kernel is already integrated (preferred when installed via trimesh.boolean); status reporter and tests exist. Marked complete.
- Residual overlay UI: Manufacturing → “Show Residual Overlay…” computes pure-Python four-corner prism residual mesh, adds it as a schema-validated SceneObject, and sets viewport stock overlays for the four residual regions.
- All major data still validated against JSON schemas in schemas/.
