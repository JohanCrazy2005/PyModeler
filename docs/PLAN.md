# Development Plan

Aligned with GOAL.md (parametric CAD + design-to-manufacture, Fusion/Onshape/Mozaik inspired).

## Current phase
Phase 3 polish: FeatureTreeWidget + PropertyPanel wired into MainWindow for live editing and rollback; SketchEditor now opens from the feature-tree context menu; creation dialogs expanded with more parameters (including Revolve and Hole dialogs wired into the Create menu so users can build parametric parts end-to-end from the UI); edge-highlight shader path prepares the vertex buffer, issues glDrawArrays, and supports persistent VAO + MVP/edge_color uniform upload when a persistent context is current (QOpenGLWidget preferred base).

- Feature tree (left dock) and property panel (right dock) are live: selection fills the panel, property edits / rollback / suppress recompute the Part and update the scene.
- Create menu dialogs continue to produce schema-validated features and now refresh the tree. Sweep, Pattern, Loft, Extrude, Revolve, and Hole dialogs expose additional parameters.
- "Edit Sketch" context menu opens a modal SketchEditorDialog; changes refresh the part live.
- Edge shader: ViewportWidget prefers QOpenGLWidget; paintGL prepares unique-edge segments, binds a persistent VBO/VAO, uploads MVP and edge_color uniforms, and issues glDrawArrays when the context is current and highlight_edges is enabled.
- MainWindow is fully restored and runnable (View line-path preferences persist via QSettings; Manufacturing Stock Picker present).

## Near-term plan
1. Wire remaining feature types (Fillet, Chamfer, Shell) into the Create menu.
2. Optional deeper Boolean residual UI refinements.
3. True projected section geometry / analytic STEP surfaces once a geometry kernel is available.
4. Optional: further GL polish (geometry-shader constant-width lines, multi-pass edge colors for selection vs base).

## Architecture reminders
- All major modules validated against JSON Schemas in `schemas/`.
- PyQt6 for UI.
- Cross-platform public libraries only (numpy, scipy, trimesh, ezdxf, moderngl, jsonschema, …).
- Keep main branch always runnable; tests must pass before push.
- Research notes live in `docs/research/`.

Last updated: 2026-12-26 (wired Revolve/Hole dialogs + expanded Create menu).
