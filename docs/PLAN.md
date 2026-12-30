# Development Plan

Aligned with GOAL.md (parametric CAD + design-to-manufacture, Fusion/Onshape/Mozaik inspired).

## Current phase
Phase 3 polish: FeatureTreeWidget + PropertyPanel wired into MainWindow for live editing and rollback; SketchEditor now opens from the feature-tree context menu; creation dialogs expanded with more parameters (including Revolve, Hole, Fillet, Chamfer, Shell); edge-highlight shader path; residual visualization via StockPickerDialog (multi-body residual overlay with color/alpha/threshold).

- Feature tree (left dock) and property panel (right dock) are live: selection fills the panel, property edits / rollback / suppress recompute the Part and update the scene.
- Create menu dialogs produce schema-validated features and refresh the tree.
- "Edit Sketch" context menu opens a modal SketchEditorDialog; changes refresh the part live.
- Edge shader: ViewportWidget prefers QOpenGLWidget; paintGL prepares unique-edge segments, binds a persistent VBO/VAO, uploads MVP and edge_color uniforms, and issues glDrawArrays when the context is current and highlight_edges is enabled.
- Manufacturing menu Stock Picker opens StockPickerDialog: selects stock + machined bodies, computes residual (Boolean cut or AABB fallback), applies colored translucent wireframe overlay to the viewport.
- MainWindow is fully restored and runnable (View line-path preferences persist via QSettings).
- Shop drawings now include orthographic edge projections, silhouette outlines, simple + occlusion-aware HLR (depth-band refinement), multi-view DXF export (extra OCCLUSION_* layers), and chained section polylines (still mesh-based).
- Silhouette edges and simple HLR (visible = front-facing face edges) are now computed from face normals and edge adjacency instead of stubs.
- Assembly shop drawings support world-space transformed instances (merged for HLR), optional exploded views, and per-instance DXF layers (INST_* layers for orthographic edges, silhouettes, and occlusion).
- Title block supports configurable size/position, optional vector logo, and optional raster image logo (ezdxf IMAGE).
- Shop-drawing sections use a proper mesh plane intersection and endpoint chaining; closed loops are emitted as LWPOLYLINE on the SECTION layer when a section plane is supplied.
- Joinery Rules dialog now supports full CRUD for rules (Add / Edit / Remove / Duplicate) with schema validation.
- Shop-drawing sections support optional hatching of closed loops (ANSI31 pattern on SECTION_HATCH layer).

## Near-term plan
1. True projected section geometry / analytic STEP surfaces once a geometry kernel is available.
2. Optional: further per-instance refinements (overall AABB dims now present for both parts and assembly instances).
3. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## Architecture reminders
- All major modules validated against JSON Schemas in `schemas/`.
- PyQt6 for UI.
- Cross-platform public libraries only (numpy, scipy, trimesh, ezdxf, moderngl, jsonschema, …).
- Keep main branch always runnable; tests must pass before push.
- Research notes live in `docs/research/`.

Last updated: 2026-12-30 (section hatch in shop drawings).
