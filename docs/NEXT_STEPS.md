# Immediate Next Steps

Updated after wiring residual overlay materials into the draw path and trueform packaging polish.

## Highest priority
1. Basic lighting / selection highlighting on the new triangle draw path (simple Lambert already present; add selected-face/edge tint).
2. Optional non-rectangular residual mesh via profile offset (`compute_nonrect_residual_mesh` still pending if desired).

## After that
- Continue small manufacturing polish items.
- Richer shop drawings (true section geometry, hidden-line removal).
- Deeper joinery integration (auto-suggest material from selected faces / edge attributes).

## Notes
- Residual overlay UI now fully wires the mesh draw path: Manufacturing → “Show Residual Overlay…” adds the schema-validated SceneObject, sets the semi-transparent residual overlay, **and** assigns the matching object material via `set_object_material` so `_collect_draw_batches` consumes both the overlay batch and the material-colored object batch. Tests updated to verify material attachment.
- Trueform Boolean packaging polish: `pyproject.toml` optional-dependencies now includes a `booleans` extra (`manifold3d`, `trueform`). `requirements.txt` documents the preferred install. `get_geometry_kernel_status` prefers trueform in `recommended_action` when present. Fixed broken import in MainWindow (was looking for non-existent `geometry_kernel` module; now correctly imports from `boolean`).
- Full mesh draw path: `ViewportWidget.paintGL` / `initializeGL` / `_draw_lines` exist. `_collect_draw_batches` (headless-safe) builds shaded-triangle batches from scene objects (looking up `object_materials` by name, default gray) and residual overlays (semi-transparent). Simple Lambert shading + alpha blending when a moderngl context is available; pure no-op otherwise. `get_draw_batch_summary()` exposes the batches for tests.
- Viewport materials: `hex_to_rgb` + `ViewportMaterial` convert schema Material hex colors (or explicit RGB) into a headless-safe material dict. `ViewportWidget.set_object_material(...)` stores per-object materials.
- All major data still validated against JSON schemas in schemas/.
