# Immediate Next Steps

Updated after true residual volume analysis against explicit stock.

## Highest priority
1. More robust parametric transform (non-uniform scale, constraint re-solve after scale).
2. Viewport residual mesh rendering polish (semi-transparent overlay material for Boolean residual).

## After that
- Optional trueform Boolean engine preference when packaging is stable.
- Deeper integration of residual volume into rest-machining toolpath generation (use Boolean residual regions when available).

## Notes
- True residual volume analysis: `create_stock_box` + `compute_residual_against_stock` performs stock − machined Boolean cut (trimesh + optional manifold3d/trueform) with AABB volume-difference fallback. Returns mesh, volume, method, notes. Tests cover box creation, residual computation, and fallback path.
- Optional manifold3d Boolean kernel is already integrated (preferred when installed via trimesh.boolean); status reporter and tests exist. Marked complete.
- Residual overlay UI: Manufacturing → “Show Residual Overlay…” computes pure-Python four-corner prism mesh, adds it as a schema-validated SceneObject, and sets viewport stock overlays for the four residual regions.
- All major data still validated against JSON schemas in schemas/.
