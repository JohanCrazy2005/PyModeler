# Research: QR / Null-Space Residual Pruning for Redundant Isolation

## Context
FreeCAD's PlaneGCS (and many production CAD solvers) use QR decomposition (dense or sparse, often with pivoting) on the Jacobian (or its transpose) to:

- Determine numerical rank reliably.
- Identify linearly dependent (redundant) or conflicting residual rows / constraint groups.
- Locate free parameters via the null space.

This is more robust than pure sequential rank-drop for isolating which constraints can be pruned without losing rank, especially when residual magnitudes differ.

## Implementation choice for PyModeler
Pure-numpy only (no scipy). Current approach:

- Stable rank via `np.linalg.matrix_rank` (SVD).
- Greedy maximal independent-set selection on residual rows, ordered by descending residual contribution (high-magnitude residuals preferred for the basis).
- Remaining rows reported as prune candidates (null-space / dependent residuals).

This approximates rank-revealing / QR-style selection while remaining lightweight and pure-Python. Future optional improvement: explicit null-space basis exposure or full column-pivoted QR if scipy is added as optional.

## Sources
- FreeCAD PlaneGCS (QR diagnosis, conflict groups).
- Numerical linear algebra: rank-revealing QR, SVD for nullity.

Last updated: 2026-11-30
