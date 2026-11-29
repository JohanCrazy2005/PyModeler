# Research: Lightweight 2D Constraint Solver Stub

## Fusion 360 / Onshape
- Both use **variational geometric constraint solvers**.
- Constraints (horizontal, vertical, equal, parallel, perpendicular, coincident, tangent, midpoint, collinear, etc.) and driving dimensions are turned into a system of nonlinear equations.
- The solver adjusts free point coordinates (and radii, angles) to minimize residuals while preferring solutions close to the current geometry (least-movement principle).
- Fully constrained sketches have zero remaining degrees of freedom; under-constrained stay blue, over-constrained turn red.
- Real-time feedback during dragging. Residual / DOF reporting helps diagnose under- and over-constrained sketches (Onshape Constraint Manager highlights conflicts).

## FreeCAD PlaneGCS
- Open-source reference implementation (used by FreeCAD Sketcher).
- Numeric methods: DogLeg, Levenberg-Marquardt, BFGS, SQP.
- Supports points, lines, circles, arcs + full set of constraints.
- Python bindings available (planegcs package).

## Lightweight Python approaches
- scipy.optimize.least_squares (or minimize) is the standard pure-Python starting point.
- Residuals:
  - Horizontal line: dy = 0
  - Vertical line: dx = 0
  - Equal length: |len_a - len_b| = 0
  - Coincident points: dx = 0, dy = 0
  - Parallel: cross product of direction vectors = 0
  - Perpendicular: dot product = 0
  - Midpoint: point coordinates equal average of line ends
  - Collinear: cross product of first direction with connecting vector ≈ 0 + parallel directions
  - Tangent line–circle: |distance(center, infinite line) − radius| = 0
  - Tangent circle–circle (external): |distance(centers) − (r1+r2)| = 0
  - Tangent circle–circle (internal): |distance(centers) − |r1-r2|| = 0 (selected via constraint parameters.internal=true)
  - Concentric: center1.xy − center2.xy = 0
- Fixed points are removed from the free variable vector.
- Driving dimensions become equality residuals (or soft with high weight).

## PyModeler stub plan / status
- Pure scipy + numpy implementation (no C++ dependency).
- Handles common constraints present in the schema: horizontal, vertical, equal, coincident, parallel, perpendicular, fixed, **midpoint**, **collinear**, **tangent** (line–circle and circle–circle external/internal), **concentric** (shared center).
- Method `Sketch.solve(max_nfev=100, parameters=None)` that updates point coordinates in-place.
- Returns success flag + residual norm + **per-constraint residual norms** + rough `dof_estimate` (free vars − residual count).
- Driving dimensions (numeric values or string ParameterStore refs) as hard residuals: length, distance, radius, diameter, angle (two lines, degrees).
- Free radii of circles/arcs are variables (bounded >= 0).
- Free arc start_angle and end_angle are variables (unbounded).
- Driving dimension type "angle" on a single arc entity drives the absolute sweep (end_angle − start_angle).
- Parameter evaluation: string dimension values resolved via ParameterStore.evaluate / evaluate_expression.
- Jacobian-rank based under/over/fully constrained detection (numerical finite-difference Jacobian + matrix rank).
- Later: better under/over detection via Jacobian rank (done), Jacobian sparsity, internal/external tangent option (done), arc angles as free variables (done), arc endpoint coincidence residuals (done).

This keeps the main branch pure Python + public libs and gives a concrete foundation for further constraint propagation after transforms.

Last updated: 2026-11-29 (arc endpoint coincidence residuals)

## Update 2026-11-29 (arc endpoint coincidence)
- Coincident residual now supports point↔arc-endpoint and arc-endpoint↔arc-endpoint.
- Endpoint selection via constraint parameters.endpoint / a_end / b_end ("start" or "end", default "end").
- Uses free start_angle / end_angle / radius so free angles participate in point constraints.
- Optional at_end flag on line–arc tangent residual forces the endpoint onto the infinite line.
