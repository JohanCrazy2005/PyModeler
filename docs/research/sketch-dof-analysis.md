# Sketch Degrees-of-Freedom (DOF) Analysis Research

## Fusion 360
- Sketch geometry color indicates constraint status:
  - Blue: under-constrained (still has degrees of freedom; can be dragged)
  - Black: fully constrained (size and position completely defined)
  - Red: over-constrained or failed
  - Green: fixed / locked
- Fully constrained sketches show a lock icon in the browser.
- A point has 2 DOF; a line has DOF from its endpoints (4) plus orientation/length, reduced by constraints and dimensions.
- Good practice is to fully constrain sketches before creating solid features.

## Onshape
- Blue: under-constrained
- Black: fully constrained
- Red: over-constrained / problem
- Status is computed by the constraint solver and shown in real time.
- Constraint Manager lists constraints with status.

## Implementation Notes for PyModeler
- Simple DOF counting heuristic (legacy):
  - Free point: 2 DOF
  - Fixed point: 0 DOF
  - Circle / Arc radius: +1 DOF (unless dimensioned)
  - Geometric constraints remove approximate DOF (horizontal/vertical/equal/parallel/perpendicular: 1; coincident: 2; fixed: 2)
  - Driving dimensions remove 1 DOF each
- Sketch is considered fully constrained when remaining DOF <= 0.
- Entity-level status:
  - "fully" if the entity (or its defining points) participates in enough locking constraints/dimensions or the whole sketch is fully constrained
  - "under" otherwise
  - "over" if remaining DOF < 0 (heuristic)
- Use status to color entities on the sketch canvas: blue for under, black for fully.

### Jacobian-rank analysis (current increment)
- After (or instead of pure count) evaluate the residual function’s numerical Jacobian via finite differences.
- Rank of Jacobian = number of independent constraints/equations at the current configuration.
- dof_from_rank = n_free_variables − rank.
- redundant_count = n_equations − rank ( > 0 indicates dependent or conflicting constraints).
- constraint_status:
  - "under" if dof_from_rank > 0
  - "fully" if dof_from_rank == 0 and redundant_count == 0
  - "over" if redundant_count > 0
- Reported in solve_sketch result dict alongside residual norms.
- Note: rank is configuration-dependent; singular poses can temporarily lower rank. For production use, sample near the solved point or use structural analysis. This is a practical starting point used by many numerical GCS solvers (see FreeCAD discussions, Light & Gossard criterion, etc.).

Sources: Autodesk Fusion Help (Fully define and constrain sketches), Onshape Help, community discussions, arXiv reviews on geometric constraint solving.
