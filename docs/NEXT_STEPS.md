# Next Steps (Living Document)

This file is updated by every automation run.

## Critical Process (every run)
1. Read GOAL.md, CHECKLIST.md, PLAN.md, and this file.
2. **Research first** when entering a new area: look on the web at how Fusion 360, Onshape, and Mozaik implement the relevant features. Document findings in `docs/research/`.
3. Only after research: plan the concrete next implementation steps.
4. Implement small, tested increments. Update schemas, tests, and living docs. Push.

## Immediate Priority

**Phase 5 foundations continuing.**

### Done this run
- Sheet-metal richer flat-pattern helpers:
  - Added `bend_deduction` (outside-to-outside: 2*(R+T)*tan(θ/2) - BA).
  - Added `compute_flat_length_from_outside` for shop-style outside flange dimensions.
  - Added `generate_flat_pattern_polyline` producing simple 2D points + segment annotations (flange / bend zones) for linear chains.
  - Research notes updated in `docs/research/sheet-metal.md`.
  - Fully tested (deduction formula, outside-length total, polyline structure and length consistency).
  - Checklist Phase 5 sheet-metal item extended.

### Next concrete tasks (Phase 5)
1. Optional: tangent constraint residual (line-circle or circle-circle).
2. Optional: further linear dimension line alignment to actual measured segment direction.
3. Optional: more complex QtSvg icons if desired.
4. Optional: Boolean-path openings that also generate rim walls (currently openings use the wall-stitch path which already has rims).
5. Optional: true arc approximation in flat-pattern polyline (instead of linear BA stub).

## Recently Completed
- Sheet-metal bend deduction + outside-length + polyline helpers
- Constraint solver midpoint + collinear + residual reporting
- Sheet-metal minimal flat-length helper
- Pure-Python faceted STEP export stub
- Better radial leaders for radius/diameter dimensions
- Dimension line between extensions (standard CAD style)
- Dimension leaders with arrowheads + extension lines
- Dimension leader line visualization on canvas
- Ordinate badge alignment snapping (axis-aligned + group mate)
- Shell openings produce rim walls + restored full ShellFeature
- Ordinate group move-together + origin indicator on canvas
- True vector SVG-style glyphs for constraint badges
- Canvas badge polish (drag-to-reposition + in-place dimension edit)
- Manufacturing drawing polish (ordinate group UI + tighter entity association)
- Shell constant-thickness Boolean offset + openings
- Viewport picking further polish (multi-select, box, select-other, mode keys, highlight)
- Canvas badge related selection + hover highlight + dimension edit + full canvas restore
- Canvas badge polish (toggle, hover, double-click dimension edit)
- Canvas constraint + dimension badges
- Canvas multi-select + box select + restored working canvas

## Notes for next agent
- Prefer small, complete, tested increments. Never break main.
- Always validate against JSON schemas in schemas/.
- Keep PyQt6, JSON Schemas, cross-platform public Python libs only.
- Put generated artifacts under output/ when appropriate.
- Pre-existing failures (materials schema drift, FeatureHistory.get_extrude_features, Part.get_body, occasional selection helper in sketch editor test) are known; do not expand scope to fix all of them unless the chosen task depends on them.
- Canvas UI tests: use `QT_QPA_PLATFORM=offscreen` and ensure libEGL/libGL present on Linux CI.
- Known broad test failures outside the touched modules are pre-existing.
- Shell Boolean path requires `trimesh` + `manifold3d`; without them wall-stitch still works.
- Note: `src/pymodeler/render/viewport.py` currently contains a placeholder string on main; do not let that block canvas work.
- STEP export is a faceted stub only; do not claim analytic B-Rep fidelity.
- Flat-length / deduction / polyline helpers are linear-chain stubs only; do not claim full unfold / multi-body flat pattern.
- Constraint solver residual reporting is a diagnostic aid (per-constraint norms); DOF is a rough count, not Jacobian rank.

Keep PLAN, CHECKLIST, and NEXT_STEPS synchronized after every significant run.

Last updated: 2026-11-28 (sheet-metal bend deduction + outside-length + polyline helpers)
