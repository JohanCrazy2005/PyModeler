# Immediate Next Steps

Updated after deeper Boolean residual UI (stock model picker helpers).

## Highest priority
1. Further viewport polish (edge highlight shaders, better lighting presets).
2. Wire non-rect residual into rest-machining toolpaths / overlays.
3. Optional stock picker dialog in main window (use list_stock_mesh_candidates + prepare_boolean_residual_overlay).

## After that
- Additional line-path visual options (edge thickness by selection, screen-space line width).

## Notes
- Deeper Boolean residual UI: Added `list_stock_mesh_candidates` (prefers name containing "stock") and `prepare_boolean_residual_overlay` which wraps `compute_residual_against_stock` and returns overlay-ready dict (mesh, volume, method, residual_color/alpha). Headless-safe. Tests in test_boolean_residual_ui.py.
- Non-rect residual UI wiring: Manufacturing → “Show Non-Rect Residual Overlay…” calls `compute_nonrect_residual_mesh` on a sample closed triangle profile, adds a schema-validated SceneObject, sets semi-transparent residual overlay (orange α=0.35), and assigns matching object material so the solid draw path consumes it. Headless-safe pattern matches the rectangular residual action. Tests in test_nonrect_residual.py cover the core function.
- Edge highlighting (line draw path): `get_line_batch_summary` / `_collect_line_batches` report `edge_count` and `highlight_edge_count`. When `highlight_edges` is True, selected objects highlight all edges; in edge mode the selected edge indices are used. `paintGL` remains headless-safe. Tests in test_viewport_edge_highlight.py.
- Non-rectangular residual: `compute_nonrect_residual_mesh` offsets a closed profile inward by (prev_diam - curr_diam)/2 using angle bisectors and extrudes a prism (`pure_offset_prisms`). Returns mesh, offset_profile (same vertex count), residual_area, notes. Handles invalid profiles and zero residual. Tests in test_nonrect_residual.py cover square, triangle, and edge cases.
- All major data still validated against JSON schemas in schemas/.
