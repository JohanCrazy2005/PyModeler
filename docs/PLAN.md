# Development Plan

Aligned with GOAL.md (parametric CAD + design-to-manufacture, Fusion/Onshape/Mozaik inspired).

## Current phase
Phase 3 polish: FeatureTreeWidget + PropertyPanel wired into MainWindow for live editing and rollback; SketchEditor now opens from the feature-tree context menu; creation dialogs expanded with more parameters (including Sweep control-point helper); edge-highlight shader path prepares the vertex buffer, issues glDrawArrays, and supports persistent VAO + MVP/edge_color uniform upload when a persistent context is current (QOpenGLWidget preferred base).

- Feature tree (left dock) and property panel (right dock) are live: selection fills the panel, property edits / rollback / suppress recompute the Part and update the scene.
- Create menu dialogs continue to produce schema-validated features and now refresh the tree. Sweep, Pattern, Loft, and Extrude dialogs expose additional parameters (twist, pattern type, operations, start offset, symmetric, direction, control-point editor, closed-path option).
- "Edit Sketch" context menu opens a modal SketchEditorDialog; changes refresh the part live.
- Edge shader: ViewportWidget prefers QOpenGLWidget; paintGL prepares unique-edge segments, binds a persistent VBO/VAO, uploads MVP and edge_color uniforms, and issues glDrawArrays when the context is current and highlight_edges is enabled.
- MainWindow is fully restored and runnable (View line-path preferences persist via QSettings; Manufacturing Stock Picker present).

## Recently completed
- Restored complete MainWindow shell (feature tree/property docks, create/view/manufacturing menus, SketchEditorDialog) so the application remains runnable.
- Closed guide-rail option for Loft (schema, feature sampling, dialog checkbox, MainWindow creation now functional).\n- Control-point editing helper in SweepDialog (points list + Add/Remove/Clear + status). Wired to existing path_points text field; tests updated.
- Spline-specific controls in SweepDialog (spline_segments spinbox shown when path_type=spline). Wired through to SweepFeature. Tests updated.
- Arc-specific controls in SweepDialog (center, radius, start/sweep angle, axis, segments shown when path_type=arc; path points hidden). Wired through to SweepFeature. Tests updated.
- Path-point / guide-rail UI for Sweep and Loft dialogs (text fields that parse into path_points / guide_rails; wired through MainWindow creation methods). Tests updated.
- Restored and completed shop-drawing DXF exporter (`export_part_shop_drawing` + `shop_drawing_summary`) with optional simple hidden-line removal. Tests in test_shop_drawing.py.
- Explanatory tooltips on JoineryRulesDialog # Fit and Score columns (headers + per-cell formula breakdown). Tests in test_joinery_dialog.py.
- Suitability score column in JoineryRulesDialog: table now shows Score (same ranking used by suggest: n_fasteners * 100 + strength when edge length known). Tests in test_joinery_dialog.py.
- Fastener-fit column in JoineryRulesDialog: table now shows # Fit (number of fasteners that place on the remembered edge length) using compute_fastener_positions. Test in test_joinery_dialog.py.
- Edge-length ranking for joinery suggestions: JoineryRules.suggest now accepts edge_length and ranks/filters rules by how many fasteners fit (spacing + edge_distance). Dialog remembers the length from Auto from selection. Test in test_joinery_infer.py.
- Deeper joinery integration: infer_joinery_context / estimate_edge_length / infer_material_category; JoineryRulesDialog Auto button now surfaces material category and selected edge length. Tests in test_joinery_infer.py.
- Real open-polyline, face-loop, and unique-edge chaining extractors (extract_open_polyline, extract_face_loop_polyline, extract_polyline_from_mesh_edges, find_face_edge_index). Tests in test_extract_open_polyline.py now pass. extract_profile_segments returns actual segments.
- Persistent edge VAO across frames + MVP / edge_color uniform upload on the edge-highlight path. Tests in test_viewport_edge_mvp.py.
- Wire compiled edge shader into QOpenGLWidget paint path: edge vertex collection + paintGL preparation, QOpenGLWidget preferred base, tests updated.
- Expand ExtrudeDialog with operation, start_offset, symmetric, and direction. Restore functional MainWindow shell (was placeholder). Tests updated.
- Expand creation dialogs with more parameters (Sweep: twist + operation; Pattern: pattern_type + angle; Loft: start_offset + operation). Tests updated.
- Open SketchEditor from feature-tree context menu (modal SketchEditorDialog, live recompute on sketch_changed, test).
- Wire FeatureTreeWidget + PropertyPanel into MainWindow (docks, signal connections, recompute on change, tests in test_main_window_feature_tree.py).
- Feature creation dialogs (SweepDialog, LoftDialog, PatternDialog) + Create menu + parametric rebuild into Part/scene.
- Residual wireframe toggle in Manufacturing menu (UI action + QSettings).
- Richer shop-drawing section views (hatching + dimensioned labels).
- Deeper residual visualization (volume labels, wireframe preference).
- Preferences dialog with line-width spinboxes (View menu).
- QSettings persistence for the View menu line-width / highlight preferences (load on startup, save on change). Tests cover restore.
- Wire line-width / highlight options into MainWindow View menu (checkable actions for screen-space line width, edge thickness by selection, and highlight edges, plus width dialogs. Tests in test_main_window_line_path.py. Status bar feedback. Draw-path and line-path contracts unchanged.
- Line-path visual options (edge thickness by selection, configurable highlight width, screen-space preference).
- Optional stock picker dialog in MainWindow (Manufacturing menu; uses list_stock_mesh_candidates + prepare_boolean_residual_overlay). Tests in test_stock_picker.py. Restored functional MainWindow (was placeholder).
- Wire non-rect residual into rest-machining toolpaths / overlays.
- Viewport lighting presets + headless draw-path completeness.
- Deeper Boolean residual UI helpers (stock picker).
- UI wiring of non-rectangular residual overlay.
- Optional edge highlighting in the line draw path.
- Non-rectangular residual mesh: `compute_nonrect_residual_mesh` does inward profile offset (angle bisectors) + prism extrusion for arbitrary closed profiles. Tests cover square, triangle, and edge cases.
- Basic lighting + selection highlighting: ambient+Lambert shader, per-vertex highlight attribute for selected objects/faces, headless summary reports selected/highlight_count. Tests in test_viewport_draw_path.py.
- Trueform packaging polish: preferred_boolean_engine + preferred_engine in kernel status; optional [boolean] extra.
- Residual overlay action wires set_object_material into the mesh draw path; View → Assign Material presets.
- Full mesh draw path: ViewportWidget.paintGL / initializeGL / _draw_lines + headless `_collect_draw_batches` / `get_draw_batch_summary` that consume object_materials and residual overlays (simple shaded triangles + alpha).
- Viewport material assignment: hex_to_rgb + ViewportMaterial + set_object_material so schema Material colors and explicit RGB/alpha can be attached to scene objects (headless-safe).
- Deeper residual volume integration into rest-machining toolpaths: `extract_clearing_regions_from_mesh` + `attach_boolean_residual` so `ToolpathJob.generate()` prefers Boolean residual body AABBs when available.
- Viewport residual mesh rendering polish: semi-transparent overlay material (color + alpha) stored on ViewportWidget and applied by the residual overlay action.
- Robust parametric transform: non-uniform scale of unlocked sketch entities + automatic constraint re-solve via `sketch.solve()`.
- True residual volume analysis against explicit stock: `create_stock_box` + `compute_residual_against_stock` (Boolean cut with AABB fallback).
- Residual mesh overlay UI: Manufacturing menu action computes four-corner prism residual mesh, adds schema-validated SceneObject, and sets viewport stock overlays.
- Optional manifold3d Boolean kernel already integrated (preferred engine when present); status reporter + tests.
- Residual-aware rest machining: `compute_rest_residuals` + `compute_residual_mesh` (corner prisms), residual-only G-code paths in ToolpathJob.generate(), MultiSetupProgram tool-change comments + round-trip gcode restore.
- Parametric transform helpers wired into viewport gizmo.
- Implemented a real scipy least_squares constraint solver with Jacobian-rank DOF analysis.
- Stronger assembly mates (fastened, planar, cylindrical).
- Manufacturing drawing polish.

## Near-term plan
1. Optional deeper Boolean residual UI refinements.
2. True projected section geometry / analytic STEP surfaces once a geometry kernel is available.
3. Optional: further GL polish (geometry-shader constant-width lines, multi-pass edge colors for selection vs base).

## Architecture reminders
- All major modules validated against JSON Schemas in `schemas/`.
- PyQt6 for UI.
- Cross-platform public libraries only (numpy, scipy, trimesh, ezdxf, moderngl, jsonschema, …).
- Keep main branch always runnable; tests must pass before push.
- Research notes live in `docs/research/`.

Last updated: 2026-12-26 (added closed guide-rail option to LoftFeature + LoftDialog; functional loft creation in MainWindow).
