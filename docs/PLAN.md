# PyModeler Development Plan

High-level plan aligned with GOAL.md. Updated as living documents evolve.

## Completed Phases (see CHECKLIST for details)
- Phase 0–5 largely complete: foundation, sketching + constraints + solver, Extrude/Revolve/Hole/Fillet/Chamfer/Shell, parts/assemblies/mates/configurations, manufacturing helpers (cutlist/BOM/nesting/toolpaths/G-code/DXF/STEP stubs), viewport + picking + gizmo, sheet metal rules + flat pattern, constraint solver improvements.

## Current Focus
- Expand parametric solid features beyond Extrude/Revolve: Sweep and Loft (basic now done + improved resampling), then Patterns.
- Continue polishing UI interaction and manufacturing outputs.
- Keep data models strictly schema-driven.

## Near-term Roadmap
1. Sweep (done): profile along straight, polyline, arc, or cubic spline path; twist + oriented frames.
2. Loft (done + improved): multi-section loft with arc-length resampling and start_offset for better alignment.
3. Pattern (done): linear and circular patterns of features.
4. Boolean application for Sweep/Loft/Pattern (done in FeatureHistory).
5. Interactive creation UI for new features (property panels done; creation dialogs done).
6. Better solid representation or improved mesh Booleans.
7. CAM enhancements (compensation, strategies). Toolpath generator restored with radius offset.
8. Optional geometry kernel evaluation (if pure-Python limits become blocking).

## Guiding Principles
- Research first for major areas (docs/research/).
- JSON Schema for every major module.
- PyQt6 UI.
- Cross-platform public libraries only.
- Tested increments that leave main runnable.

Last updated: 2026-12-03 (sheet-metal bend table generation + CSV export)
- 3D toolpath overlay can now be pushed from ToolpathPreviewDialog and cleared from the main window.
- Manufacturing menu added with Toolpath Preview and Clear Overlay actions.
- Bend table helpers: generate_bend_table / bend_table_to_csv for shop reference (common angles BA/BD).
