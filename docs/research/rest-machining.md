# Rest-Machining Residual Calculation Research

## Sources
- Autodesk Fusion 360 Help: Rest Roughing a 2D Pocket – enable Rest Machining and supply the previous tool diameter so the new operation only machines material the prior larger tool could not reach (primarily corners and narrow regions).
- Fusion Stock tab “From preceding setup” + Continue Rest Machining for transferring remaining stock between setups.
- FreeCAD CAM / Path workbench discussions and residual-area prototypes: compute the difference between the target pocket and the area already swept by previous toolpaths.
- Siemens SINUMERIK residual material detection: residual is calculated from the previous milling cutter diameter; finishing allowance is excluded.
- Planex2d pocket example: residual area after a tool sweep is the four corner regions ≈ 4 * r² * (1 - π/4).

## Key Concepts
1. **Purpose**: Avoid machining air. A finish or smaller-tool operation should only cut the leftover stock from a prior larger tool.
2. **Simple 2D rectangular case** (current PyModeler scope):
   - Previous tool of radius R_prev leaves uncut material in the four corners of a rectangular pocket.
   - The exact residual per corner is a square of side R_prev minus a quarter-circle of radius R_prev.
   - Residual area per corner = R_prev² * (1 - π/4); total residual area = 4 * that.
   - A smaller current tool (R_curr < R_prev) can clean those corners.
3. **Practical stub**:
   - Provide `compute_rest_residuals(width, height, previous_tool_diameter, current_tool_diameter)` that returns:
     - residual area estimate
     - four corner regions described as small rectangles or circular-segment approximations that a rest operation can target.
   - Optional flags on ToolpathJob: `rest_machining` (bool) and `previous_tool_diameter`.
4. **Limitations of early stub**:
   - No full stock simulation or Boolean residual mesh.
   - No island/boss handling yet.
   - Suitable for rectangular pockets only.

## Implementation Plan (this increment)
- Research note (this file).
- Extend `toolpath.schema.json` with optional `rest_machining` (boolean) and `previous_tool_diameter` (number ≥ 0).
- Pure function `compute_rest_residuals(...)` in `toolpath.py`.
- Unit tests covering area formula, zero residual when tools equal, and corner region output.
- Wire the fields into `ToolpathJob` so they round-trip and validate.
- Update CHECKLIST / PLAN / NEXT_STEPS.

Last researched: 2026-12-06

## Increment 2026-12-06 (residual-only toolpaths)
- When `rest_machining=True` and a previous tool diameter is set, `ToolpathJob.generate()` now skips the full rectangular pocket path and emits small square clearing paths for each of the four residual corner regions returned by `compute_rest_residuals`.
- Residual area is still based on the previous tool radius (square-minus-quarter-circle). If the current tool is not smaller, residual is reported as zero and no corner paths are emitted.
- trueform is now preferred over manifold3d in `mesh_boolean` when the optional package is installed.


## Increment 2026-12-07 (residual mesh)
- Added `compute_residual_mesh(width, height, depth, previous_tool_diameter, current_tool_diameter)` that returns a pure-Python Mesh of four prismatic corner volumes representing the uncut residual material.
- Always produces a schema-valid Mesh (32 vertices, 24 faces for four boxes) when residual exists; falls back to None when tools are equal.
- Optional Boolean path is noted when engines are importable (true stock-box minus swept volume for future non-rectangular profiles).
- Unit tests verify vertex/face counts, volume estimate, and validation.
