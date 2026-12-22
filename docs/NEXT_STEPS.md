# Immediate Next Steps

Updated after non-rectangular residual mesh via profile offset.

## Highest priority
1. Optional edge highlighting in the line draw path.
2. Small manufacturing polish items (UI wiring of non-rect residual if desired).
3. Optional deeper Boolean residual UI (stock model picker instead of sample pocket).

## After that
- Further viewport polish (edge highlight shaders, better lighting presets).
- Wire non-rect residual into rest-machining toolpaths / overlays.

## Notes
- Non-rectangular residual: `compute_nonrect_residual_mesh` offsets a closed profile inward by (prev_diam - curr_diam)/2 using angle bisectors and extrudes a prism (`pure_offset_prisms`). Returns mesh, offset_profile (same vertex count), residual_area, notes. Handles invalid profiles and zero residual. Tests in test_nonrect_residual.py cover square, triangle, and edge cases.
- Selection highlighting + lighting: `_collect_draw_batches` now tags selected objects and selected faces with `highlight_flags` / `highlight_count`. `paintGL` uploads a per-vertex highlight attribute. Fragment shader does ambient+Lambert and mixes a warm yellow highlight. Headless `get_draw_batch_summary` reports `selected` and `highlight_count`. Tests cover object and face selection.
- Trueform packaging polish: `preferred_boolean_engine()` + `get_geometry_kernel_status()` now report `preferred_engine` and explicit preference order (trueform → manifold → trimesh-default). `pyproject.toml` has optional `[boolean]` extra (manifold3d); requirements document trueform as optional preferred engine. mesh_boolean already trials engines in that order.
- Residual + material draw-path UI wiring: Manufacturing → “Show Residual Overlay…” now also calls `set_object_material` on the residual SceneObject so the solid batch in `_collect_draw_batches` matches the semi-transparent residual overlay. View menu adds “Assign Material to Selected…” (preset palette) and “Clear Object Materials”. Headless tests cover the wiring and draw-batch consumption.
- Full mesh draw path: `ViewportWidget.paintGL` / `initializeGL` / `_draw_lines` + headless `_collect_draw_batches` / `get_draw_batch_summary` consume object_materials and residual overlays.
- Viewport materials: `hex_to_rgb` + `ViewportMaterial` + `set_object_material` for schema Material hex colors or explicit RGB/alpha.
- Deeper residual integration: `extract_clearing_regions_from_mesh` + `attach_boolean_residual` feed Boolean residual regions into rest-machining toolpaths.
- True residual volume analysis: `create_stock_box` + `compute_residual_against_stock` (Boolean cut + AABB fallback).
- All major data still validated against JSON schemas in schemas/.
