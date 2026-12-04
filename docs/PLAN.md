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
3. Pattern (done + path): linear, circular, rectangular, and basic path-sampled patterns of features.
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

Last updated: 2026-12-03 (Path-pattern arc segments)
- PatternFeature path type now supports explicit path_segments (mixed line + circular arc).
- Schema extended with path_segments array (line points or arc center/radius/angles/normal).
- Sampling is arc-length based; orient_to_path still applies to tangents.
- Existing path_points (polyline/spline) behavior unchanged.
