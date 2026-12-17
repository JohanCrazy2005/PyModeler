- 2026-12-17: Closed-loop support for joinery hole generation (perimeter placement on simple closed edge cycles). Tests green.

- 2026-12-16: Multi-edge chain support for joinery hole generation (polyline path-length placement). Tests green.

- 2026-12-16: JoineryRulesDialog gains Generate from Edge… (viewport selection → edge_geometry_from_selection + generate_hole_features). Tests green.

- 2026-12-16: JoineryRulesDialog gains Preview Positions… button (edge-length prompt, display-unit aware centres from spacing/edge_distance). Tests green.

- 2026-12-16: JoineryRules gains fastener position helpers (compute_fastener_positions + suggest_fastener_positions). Tests green.

- 2026-12-16: JoineryRules gains export_rules_list + dialog Export Rules… button (plain JSON list for round-trip import). Tests green.

- 2026-12-16: JoineryRulesDialog exposes bulk import (Import Rules… JSON list file + Paste JSON… with overwrite/skip prompt and summary). Tests green.

- 2026-12-16: JoineryRules gains import_rules bulk helper (add/overwrite/skip by name, optional skip_invalid, single validation + rollback). Tests green.

# Plan

- 2026-12-16: create_toolpath_from_part now prefers the recomputed Part body mesh AABB for stock dimensions (falls back to sketch extents). Tests green.

- 2026-12-16: Fixed extract_simple_profiles so ExtrudeFeature.generate_mesh and Part.recompute return real meshes from closed profiles (polygons, circles, arcs, nested holes). Tests green.

- 2026-12-15: Added optional center lines to shop-drawing orthographic views (CENTER layer). Tests green.
- 2026-12-15: Added optional isometric view to shop-drawing export (30-degree edge projection). Tests green.
- 2026-12-15: Stock-driven CAM helpers completed: create_toolpath_from_part (material/bbox/feature-history), facing overshoot, adaptive stepover, create_rough_finish_pair, MultiSetup tool changes, multi-profile sketch G-code. Tests green.

- 2026-12-15: Restored full ToolpathJob + ToolpathPreviewDialog after accidental wipe; origin_x/origin_y offsets fully wired and tested.
- 2026-12-15: ToolpathJob gains origin_x/origin_y; generate offsets all XY. UI spinboxes + tests green.
- 2026-12-15: ToolpathJob gains optional coolant_dwell; emits G4 Pxxx after M07/M08 when >0. Schema + UI spinbox + tests green.
- 2026-12-15: MultiSetupDialog gains coolant combo so sample jobs can use none/flood/mist; list shows coolant. Tests green.
- 2026-12-15: Completed MultiSetupProgram (work offsets G54-G62, tool-change handling, coolant persistence across setups, full schema round-trip). Tests green.
- 2026-12-15: Toolpath gains coolant mode (none/flood/mist). G-code emits M08/M07 + M09. UI combo + tests green.

- 2026-12-14: Toolpath preview now exposes spindle speed (RPM) and safe-Z (display-unit aware). G-code emits S + M03. Tests green.

High-level roadmap. Details live in CHECKLIST and NEXT_STEPS.

## Guiding principles
- Schema-first data models under schemas/
- Small, tested increments; never break main
- PyQt6 UI, cross-platform pure Python where possible
- Research notes under docs/research/ before large features

## Current focus
Phase 4 CAM polish and sheet-metal manufacturing helpers; keep parametric core stable.

## Near-term sequence
1. Keep helical entry and lead-arc UI polished; ensure ToolpathJob stays schema-validatable and tests green.
2. B-Rep sheet-metal unfold (optional CadQuery: flat length + flat plate + flange-box folded approx; true path+sweep refined with exact arcs + volume check).
3. Continue research-first for any new major feature area.
- 2026-12-17: Restored sketch.py after accidental wipe; multi-component edge geometries confirmed. Tests green.
