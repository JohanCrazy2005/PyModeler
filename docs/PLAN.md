- 2026-12-15: ToolpathJob gains optional coolant_dwell; emits G4 Pxxx after M07/M08 when >0. Schema + UI spinbox + tests green.
- 2026-12-15: MultiSetupDialog gains coolant combo so sample jobs can use none/flood/mist; list shows coolant. Tests green.
- 2026-12-15: Completed MultiSetupProgram (work offsets G54-G62, tool-change handling, coolant persistence across setups, full schema round-trip). Tests green.
- 2026-12-15: Toolpath gains coolant mode (none/flood/mist). G-code emits M08/M07 + M09. UI combo + tests green.

- 2026-12-14: Toolpath preview now exposes spindle speed (RPM) and safe-Z (display-unit aware). G-code emits S + M03. Tests green.

- 2026-12-14: Toolpath preview now exposes plunge feed rate with display-unit conversion (mm/min ↔ in/min). Simple parse_gcode_paths helper added for 2D segments. Tests green.

- 2026-12-14: Toolpath preview feed rate now respects display units (mm/min or in/min conversion, suffix, tooltip). Internal storage remains mm/min. Tests remain green.

- 2026-12-14: Shop drawings gain optional simple section view stub (AABB cut rectangle, light hatching, cutting-plane arrows, SECTION A-A label). Tests green.

- 2026-12-14: Shop drawings gain display-unit-aware scale bar (ticks, labels, unit caption; default 50 mm / 2 in, clamped). Implementation completed to match existing tests/docs. Tests green.

- 2026-12-14: File > Export STEP… now prefers current Part body, then viewport mesh, then sample cube; confirmation shows vertex/face counts + display-unit preference. Helper + tests added; green.\
\
- 2026-12-14: File > Export STEP… wired to faceted writer (active mesh or sample cube). Tests remain green.

- 2026-12-14: Faceted STEP writer gains explicit SI_UNIT(.MILLI.,.METRE.) + GEOMETRIC_REPRESENTATION_CONTEXT (units context). Tests updated; green.

- 2026-12-14: Faceted STEP writer gains units note ("Units: millimeters") in FILE_DESCRIPTION + working export_mesh_to_step_str helper. Tests green.
- 2026-12-14: Shop-drawing DXF linear dimensions now show unit-aware text overrides (e.g. "50 mm" / "1 in"). Tests green.
- 2026-12-13: Shop-drawing DXF export respects display units (mm/in scaling of geometry + notes). Tests green.
- 2026-12-13: Shop-drawing DXF gains optional projected mesh edges (orthographic wireframe LINEs on views). Tests green.
- 2026-12-13: Shop-drawing DXF gains optional basic title block (part, date, scale, drawn-by, units). Tests green.
- 2026-12-13: Shop-drawing stub landed (export_part_shop_drawing: three orthographic views + overall dims as DXF; Manufacturing menu). Tests green.
- 2026-12-13: Display unit preference (mm/in) extended to ContourFlangeDialog, ToolpathPreviewDialog lengths, JoineryRulesDialog (filter + table + edit form), and MainWindow status bar. Helpers + tests added.
- 2026-12-13: Joinery Rules gain duplicate support (duplicate_rule + dialog button + unique copy names). Tests green.
- 2026-12-13: Joinery Rules gain in-dialog field editing via Edit Selected form + update_rule method. Tests green.
- 2026-12-13: Joinery Rules gain save/load JSON persistence + Add/Remove/Reset actions in the dialog. Tests green.
- 2026-12-13: Joinery Rules viewer/suggester dialog (filters + table) wired into Manufacturing menu. Tests green.
- 2026-12-13: JoineryRules manufacturing helper (schema + default panel/furniture rules + material/thickness suggestion API). Tests green.
- 2026-12-12: Display unit preference (mm/in) now reflected in MainWindow status bar and ContourFlangeDialog distance spinbox (suffix + conversion).
- 2026-12-12: PropertyPanel display unit preference (mm/in) now persists across sessions via QSettings.
- 2026-12-12: PropertyPanel gains mm/in display unit preference toggle; expression feedback shows inch equivalent when selected.
- 2026-12-12: PropertyPanel expression fields gain detailed hover tooltips and red-border error highlighting for invalid expressions.
- 2026-12-12: Contour Flange face load now auto-maps a selected viewport edge to the break_edge index via find_face_edge_index.
- 2026-12-12: Contour Flange face-loop extraction gains optional break_edge so a closed face can be opened at a user-chosen edge.
- 2026-12-12: Implemented create_toolpath_from_part (material / bbox / margin) + completed continuous CAM strategies, residual helpers, and MultiSetup tool changes. Toolpath suite green.
- 2026-12-12: Continuous richer CAM strategies (spiral / archimedean / morph) + contour outer offset + MultiSetup tool-change + rough/finish pair. All toolpath tests green.
- 2026-12-12: Expression UX polish — PropertyPanel shows unit-conversion feedback (mm/deg base) + expanded function hints.
- 2026-12-11: Refined multi-bend sweep path (exact arc end-points via polar math) + volume verification in optional CadQuery bridge.
# PyModeler Plan
- 2026-12-11: Added true constant-thickness path + sweep folded solid (radiusArc + rect profile + sweep) when CadQuery available.
- 2026-12-11: Added folded solid approximation (successive flange boxes) + documented CadQuery API surface needed for true sweep.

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
4. Helical first-plunge for zigzag/facing landed; richer continuous strategies (spiral/morph) or contour flange face-loop next.
5. Contour flange flat-pattern preview dialog landed (Manufacturing menu).
6. Joinery rules library + UI suggester landed.

- 2026-12-11: Expanded CadQuery bridge with unfold_linear_chain (real flat length via bend allowance + optional flat plate solid).
- 2026-12-11: Optional CadQuery B-Rep sheet-metal unfold stub + status reporting.
- 2026-12-11: File menu exposes faceted STEP export (active mesh or sample cube) via pure-Python writer.
- 2026-12-11: Contour flange flat-pattern dialog from PropertyPanel is non-modal and auto-refreshes on property apply.
- 2026-12-11: PropertyPanel gains Preview Contour Flat Pattern button that opens the dialog with the selected contour flange (applies live parameters first).
- 2026-12-11: Contour flange flat-pattern interactive preview dialog added (Manufacturing menu; zoom/pan canvas, reliefs, sample + latest-feature load).
- 2026-12-10: Helical entry fully restored and exposed in ToolpathPreviewDialog (checkbox + radius/pitch + G02/G03).
- 2026-12-10: Extended helical first-plunge only to zigzag/facing strategies with multi-depth pass support in generate().
- 2026-12-10: ContourFlangeFeature gains optional per-segment angles_deg for non-uniform bend angles.
- 2026-12-10: Contour Flange dialog loads polyline from selected face boundary via extract_face_loop_polyline.
- 2026-12-10: ContourFlangeFeature.generate_flat_pattern now includes corner bend allowances (via bend_allowance) and optional rectangular relief notches.
- 2026-12-10: ContourFlangeFeature.generate_flat_pattern produces a rectangular developed strip (segment-length sum × distance).
