# Sheet Metal / Panel Basics

Research notes for Phase 4 sheet-metal and panel thinking. Last updated: 2026-11-28.

## Fusion 360 / Autodesk Fusion
- Dedicated **Sheet Metal** workspace / tab.
- **Sheet Metal Rules** are foundational: material thickness, bend radius, K-factor (or bend tables), corner reliefs (rectangular / tear / round).
- Primary creation tools:
  - **Base Flange** – from closed sketch profile (starting face).
  - **Edge Flange** – extends an edge by distance + angle with automatic bend.
  - **Contour Flange** – follows open profile (multiple bends in one feature).
  - Hem, Lofted Flange, Bend, Rip, Unfold / Flat Pattern.
- Flat pattern generation is first-class (DXF export for laser/waterjet/CNC).
- Rules can be edited; changes propagate parametrically.
- Bend allowance uses K-factor: BA = (π/180) × angle × (R + K × T).
- **Unfold** (temporary, for editing across bends) is distinct from **Flat Pattern** (derived manufacturing representation with final reliefs and bend lines).

## Onshape
- **Sheet Metal Model** feature starts a sheet-metal context (Convert / Extrude / Thicken).
- Simultaneous folded + flat pattern + sheet-metal table views (real-time).
- Parameters: thickness, bend radius, K-factor, corner reliefs, min gap.
- Tools: Flange, Hem, Tab, Bend, Jog, Loft, Form (library of punches/embosses).
- Flat pattern lives inside the Part Studio (no external file).
- Supports multi-part sheet-metal models and top-down design.

## Mozaik (manufacturing / panel focus)
- Strong panel / sheet orientation (cabinets, wood panels, also metal).
- Nesting is central: Optimizer places parts on sheets (true-shape or rectangular), with trim, grain, flip-sheet machining, onion-skin / tabs for small parts.
- Cut lists + nesting drive G-code.
- Material / stock library drives sheet size, thickness, grain, CNC eligibility.
- Flip-sheet and 6th-face machining for parts that need work on both sides.

## Key physical parameters (all three tools)
- **Thickness (T)** – constant gauge.
- **Inside bend radius (R)** – set by tooling.
- **K-factor** – neutral-axis location as fraction of thickness (typically 0.33–0.50). Lower for tight R/T.
- Bend allowance / deduction for accurate flat-pattern length.
- Corner reliefs to prevent tearing.

## Nesting concepts (early)
- Rectangular or true-shape packing of flat patterns / panels onto stock sheets.
- Inputs: part outlines (or bounding boxes), sheet size, kerf/trim, grain direction, quantities.
- Outputs: sheet layouts, yield %, remnant handling.
- Mozaik-style: per-cabinet sequencing, flip-sheet support.

## PyModeler design decisions (this increment)
- New schema-validated **SheetMetalRule** (and SheetMetalRuleStore) capturing thickness, inside bend radius, K-factor, optional relief type and unit.
- Helper `bend_allowance(thickness, radius, k_factor, angle_deg)` implementing the standard formula.
- Helper `bend_deduction(...)` = 2*(R+T)*tan(θ/2) - BA for outside-dimension workflows.
- Starter rules (mild steel, aluminum) via `create_default_sheet_metal_rules()`.
- Minimal flat-pattern helper `compute_flat_length(...)` that sums straight flange lengths + bend allowances for a linear chain (stub for early manufacturing estimates; assumes flange lengths are between bend tangent points).
- `compute_flat_length_from_outside(...)` that subtracts bend deductions from outside flange lengths.
- `generate_flat_pattern_polyline(...)` producing a simple 2D point list + segment annotations (flange / bend zones) for linear chains (linear approximation of bend arcs for early visualization / DXF stubs).
- `generate_flat_pattern_with_arcs(...)` richer representation: true circular-arc sampling of each bend zone along the neutral axis (radius = R + K·T, arc length = BA, subtended angle = bend angle). Configurable sample count; optional simple rectangular relief notches at bend starts for multi-flange visualization.
- No full flange feature, multi-body unfold, or graphical flat pattern yet (later increments).
- Nesting remains a future stub (schema + simple rectangular packer planned next).
- Aligns with existing MaterialStore (sheet materials can reference a rule later).

## References
- Autodesk Fusion Sheet Metal help (flanges, rules, flat pattern, Unfold vs Flat Pattern)
- Onshape Sheet Metal Model / tools documentation (simultaneous folded + flat views)
- Mozaik nesting / Optimizer guides
- Standard bend-allowance formula: BA = (π/180) × A × (R + K × T)
- Bend deduction: BD = 2 × (R + T) × tan(θ/2) − BA

Last updated: 2026-11-30 (true arc sampling for bend zones + optional relief notches)

## Bend table export (2026-12-03)
- `generate_bend_table(thickness, radius, k_factor, angles)` produces BA/BD rows for common angles (default 30/45/60/90/120/135).
- `bend_table_to_csv` serializes to CSV (optional file write) with header comment for rule name.
- `generate_bend_table_for_rule` convenience from stored rule dict.
- Aligns with Fusion/Onshape bend tables used for shop reference and flat-pattern accuracy checks.
Last updated: 2026-12-03 (bend table generation + CSV export)

## Multi-body flat patterns (2026-12-05)
- `generate_multi_body_flat_patterns(bodies, ...)` accepts a list of independent linear-chain bodies.
- Each body is unfolded with existing arc or polyline helpers, then vertically laid out with a configurable margin so patterns do not overlap.
- Returns individual patterns (shifted), combined points, total length, and layout metadata (origins, bboxes).
- `export_multi_body_flat_patterns_to_dxf` writes all bodies into one DXF file on a shared layer.
- First refinement beyond single linear chains; branched / tree-structured unfold (multiple outgoing bends from one flange) remains future work.
Last updated: 2026-12-05 (multi-body independent linear chains + layout + combined DXF)

## Branched / tree-structured unfold (2026-12-05)
- `generate_branched_flat_pattern(tree, ...)` accepts a nested tree of flanges and outgoing bends.
- Tree schema (`schemas/branched_sheet_metal.schema.json`) validates structure: length >= 0, bend angles in [-180, 180], recursive children.
- Supports Y-junctions (multiple children from one flange end) and deeper trees.
- Bend zones use the same neutral-axis circular-arc sampling (radius = R + K·T) as linear chains; optional lateral_offset and relief notches.
- Total length sums every flange + every bend allowance (no double-counting).
- `export_branched_flat_pattern_to_dxf` writes the collected polylines + arcs.
- Pure-Python, schema-driven; approximate at true shared junctions (later geometry kernel can refine).
Last updated: 2026-12-05 (branched / tree-structured sheet-metal unfold)

## Relief notches on branched flat patterns (2026-12-07)
- `generate_branched_flat_pattern` now accepts optional `relief_width` and `relief_depth`.
- When both > 0, a closed rectangular notch polyline is emitted at each bend start (centered on the parent flange end, perpendicular to flange direction, depth back along the flange).
- Notches are added to both the `polylines` list (for DXF/export) and a dedicated `notches` list.
- Total flat length is unchanged (notches are cut geometry, not length adjustments).
- Approximates Fusion/Onshape-style corner reliefs used so flat patterns cut cleanly without tearing at bends.
- Pure-Python, no schema change required (parameters are generation options, not tree data).
Last updated: 2026-12-07 (optional rectangular relief notches)

## Additional corner relief types (2026-12-07)
- `generate_branched_flat_pattern` now accepts `relief_type` (default "rectangular").
- Supported values align with the existing `sheet_metal_rule.schema.json` enum: rectangular, round, tear, none, square, obround.
- "rectangular" / "square": closed rectangular notch (previous behavior).
- "round" / "obround": pure-Python sampled semicircle notch centered on the bend start (bulging back along the parent flange).
- "tear" / "none": no notch emitted (material tears or no extra cut).
- Notches still appear in both `polylines` (for DXF) and the dedicated `notches` list.
- Total flat length unchanged.
- Tests cover round, tear, none, and square.
- Research sources: Fusion 360 Sheet Metal Rules (Round / Straight / Tear bend relief; Round / Square / Tear / Trim-to-bend / Linear-weld / Arc-weld 2-bend corner relief), Onshape Corner Break (fillet/chamfer), SendCutSend bend vs corner relief guidance.
Last updated: 2026-12-07 (additional corner relief types: round, tear, none, square)

## Optional CadQuery bridge (2026-12-11)
- New module `core/sheet_metal_brep.py` provides `get_cadquery_status()` and `unfold_simple_plate_stub()`.
- When CadQuery is installed it builds a trivial plate solid and reports volume; otherwise returns a clear fallback to the pure-Python mesh helpers.
- Geometry kernel status reporter and Help menu now surface CadQuery availability.
- Full multi-bend B-Rep unfold remains future work.

## Optional CadQuery linear-chain bridge (2026-12-11)
- `unfold_linear_chain(flange_lengths, bend_angles_deg, ...)` always returns the correct flat length via pure-Python `compute_flat_length`.
- When CadQuery is installed it also builds a flat plate solid of that developed length × width × thickness and reports volume.
- Never raises on missing dependency; length is usable even without CadQuery.
- Concrete step toward multi-bend B-Rep: length is real; solid is still flat (true folded bends remain future work).

## Folded solid approximation + CadQuery API surface (2026-12-11)
- New function `build_folded_linear_chain_approximation` in `sheet_metal_brep.py`.
- Always returns correct flat length (pure-Python).
- When CadQuery is present, builds an approximate folded solid by unioning successive rectangular flange boxes positioned/rotated according to bend angles (sharp corners; bend radius only in length).
- Documents the exact CadQuery API surface still needed for a true constant-thickness swept solid with rounded bends:
  - Workplane.moveTo / lineTo / radiusArc / threePointArc to build a centerline path wire (neutral axis arcs).
  - Workplane.rect(thickness, width) for the constant profile.
  - .sweep(path, isFrenet=True) to generate the solid.
  - Optional cylindrical bend booleans or fillet for higher fidelity.
- Never raises; volume only when CadQuery is available.
- Next step: implement the path + sweep version when CadQuery is present.
