# PyModeler Plan

Living high-level plan. See CHECKLIST.md for detailed status and NEXT_STEPS.md for immediate tasks.

## Current Focus (Phase 4/6 polish)
- Sweep / Loft / Pattern mesh generation fully restored.
- FeatureHistory recompute generates Sweep, Loft, and Pattern meshes.
- CAM: richer strategies (including facing) + stock-driven job creation from Parts now available.
- Adaptive stepover now applies to facing strategy (denser coverage near stock edges).
- Stock visualization overlay in 2D toolpath preview (filled amber stock rect + label) and 3D viewport (amber wireframe box).
- Sheet-metal: multi-body flat patterns for independent linear chains (with layout + combined DXF).
- Sheet-metal: branched / tree-structured unfold (Y-junctions, multiple outgoing bends, schema-validated tree, arc sampling + DXF).
- CAM: multi-setup / multi-part programs (combine several ToolpathJobs with distinct work offsets into a single posted program).
- Multi-setup UI dialog available under Manufacturing menu.
- Geometry kernel evaluation complete: pure-Python mesh + optional manifold3d (or trueform) is the recommended path; full B-Rep deferred.
- CAM polish: ToolpathJob now carries tool_number; MultiSetupProgram emits proper tool-change sequences; create_rough_finish_pair helper available.
- Stock visualization: 3D viewport overlay now draws semi-transparent filled faces plus wireframe edges.
- Sheet-metal: BranchedFlatPatternDialog includes an interactive QPainter canvas with zoom/pan (wheel + drag), arc highlighting, flange length dimension labels, and fit-view controls.
- CAM: basic rest-machining residual calculation for rectangular pockets (compute_rest_residuals + optional ToolpathJob fields).
- CAM polish completion: MultiSetupProgram accepts flexible entry tuples, emits M06 Tn, and create_rough_finish_pair sets rest_machining on the finish job.
- Stock visualization: 3D viewport overlay supports multi-body stock boxes and optional dimension leader lines with ticks.
- CAM: rest-machining jobs now generate residual-only corner clearing paths instead of full pockets when rest_machining is enabled.
- Boolean: trueform is preferred over manifold3d when the optional package is installed.
- Stock visualization: lightweight text label data (width/height/depth) now generated for 3D stock overlays.
- CAM: residual mesh helper (pure-Python four-corner prism Mesh) for richer rest-machining stock simulation.
- Stock visualization: dimension labels now projected and painted as a QPainter overlay in the 3D viewport (approximate perspective, headless-safe projection helpers).
- CAM: non-rectangular residual mesh via profile offset + swept-volume Boolean (with pure-Python corner fallback).
- Sheet-metal: optional rectangular relief notches at bend starts on branched flat patterns (for manufacturable cut geometry).
- Sheet-metal: additional corner relief types (round, tear, none, square) on branched flat patterns, schema-aligned with sheet_metal_rule.relief_type.
- CAM: residual visualization overlays in the 3D viewport (set_residual_overlays stores corner boxes; paintEvent draws semi-transparent magenta top-face polygons using approximate projection; wired into ToolpathPreviewDialog for rest-machining jobs).

## Phases
- Phase 0–3: Foundation, sketching, parts/assemblies, viewport — complete.
- Phase 4: Advanced features (Hole/Fillet/Chamfer/Shell, sheet metal, nesting, drawings, STEP) — largely complete.
- Phase 5–6: Constraint solver, mates, Sweep/Loft/Pattern, CAM — Sweep, Loft, Pattern, and basic CAM helpers restored.

Progress is incremental. Always validate against schemas/ and keep main green.

Last updated: 2026-12-07 (residual visualization overlays)
