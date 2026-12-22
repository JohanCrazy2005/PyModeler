# Immediate Next Steps

Updated after full mesh draw path in ViewportWidget (materials + residual overlays).

## Highest priority
1. Optional trueform Boolean engine preference / packaging polish (already preferred in mesh_boolean when installed).
2. Wire the new mesh draw path into the live Manufacturing residual overlay action and any object material assignment UI.

## After that
- Continue small manufacturing polish items.
- Non-rectangular residual mesh via profile offset (compute_nonrect_residual_mesh still pending if desired).
- Basic lighting / selection highlighting on the new triangle draw path.

## Notes
- Full mesh draw path: `ViewportWidget.paintGL` / `initializeGL` / `_draw_lines` now exist. `_collect_draw_batches` (headless-safe) builds shaded-triangle batches from scene objects (looking up `object_materials` by name, default gray) and residual overlays (semi-transparent). Simple Lambert shading + alpha blending when a moderngl context is available; pure no-op otherwise. `get_draw_batch_summary()` exposes the batches for tests. Tests cover material + residual consumption and headless paintGL safety.
- Viewport materials: `hex_to_rgb` + `ViewportMaterial` convert schema Material hex colors (or explicit RGB) into a headless-safe material dict. `ViewportWidget.set_object_material(name, color=..., material=..., alpha=...)` stores per-object materials; `get_object_material` / `get_all_object_materials` / `clear_object_materials` for tests and UI. Residual overlays remain unchanged. Tests cover hex parsing, schema material conversion, assignment, and residual compatibility.
- Deeper residual integration: `extract_clearing_regions_from_mesh` splits a residual Mesh into bodies and returns 2D clearing rectangles (AABB projected, tool-radius inset). `attach_boolean_residual(job, stock, machined)` runs `compute_residual_against_stock`, stores residual_regions / volume / method in job.metadata. `ToolpathJob.generate()` prefers those Boolean residual regions when present and rest_machining is on; falls back to the classic four-corner squares otherwise. Tests cover region extraction and G-code emission.
- Viewport residual overlay polish: `ViewportWidget.set_residual_overlay(mesh, color, alpha, name)` stores a residual mesh together with a simple semi-transparent material (RGB + alpha). Default residual look is red at α≈0.35–0.4. `get_residual_overlay_state()` provides a headless-safe summary for tests/UI. `clear_residual_overlays()` removes them. The Manufacturing → “Show Residual Overlay…” action now registers the pure-Python residual mesh with a semi-transparent red overlay in addition to the existing SceneObject + stock corner boxes.
- Robust parametric transform: `apply_scale_to_sketch` now accepts `resolve=True` (default). After geometric non-uniform scale of unlocked points/radii and proportional numeric dimension update, it calls `sketch.solve()` when available so constraints are re-satisfied. Radii use geometric mean for better isotropic behavior. Tests cover constraint preservation after non-uniform scale.
- True residual volume analysis: `create_stock_box` + `compute_residual_against_stock` performs stock − machined Boolean cut (trimesh + optional manifold3d/trueform) with AABB volume-difference fallback. Returns mesh, volume, method, notes. Tests cover box creation, residual computation, and fallback path.
- Optional manifold3d Boolean kernel is already integrated (preferred when installed via trimesh.boolean); status reporter and tests exist. Marked complete.
- Residual overlay UI: Manufacturing → “Show Residual Overlay…” computes pure-Python four-corner prism residual mesh, adds it as a schema-validated SceneObject, sets viewport stock overlays for the four residual regions, and now also sets a semi-transparent residual mesh overlay.
- All major data still validated against JSON schemas in schemas/.
