# Geometry Kernel Evaluation

Research notes for optional geometry kernel / solid modeling backend. Last updated: 2026-12-05.

## Current PyModeler Approach
- Mesh-based (schema-validated `Mesh` with vertices/faces).
- Features (Extrude, Revolve, Sweep, Loft, Pattern, Fillet, Chamfer, Shell, Hole) generate meshes.
- Booleans via `mesh_boolean` in `core/boolean.py`:
  - Uses `trimesh` + optional `manifold3d` engine (preferred when installed).
  - Lightweight multi-pass repair, volume checks, multi-body split, fallback concatenation for join.
  - `manifold3d` is already listed as optional in `requirements.txt`.

Pure-Python mesh ops are sufficient for many manufacturing-oriented workflows (cut lists, basic CAM, flat patterns, nesting) but become limiting for:
- Exact B-Rep fidelity (analytic surfaces, precise STEP).
- Robust fillets/chamfers on complex topology.
- High-quality shelling / offset.
- Guaranteed manifold results under degenerate inputs.

## Options Evaluated

### 1. Stay mesh + enhance Boolean engine (recommended short-term)
- **manifold3d** (`pip install manifold3d`): Guaranteed-manifold triangle mesh Booleans. Already integrated optionally in `boolean.py`. Fast, cross-platform, pure-Python API on top of C++.
- **trueform** (`pip install trueform`): Newer exact arrangement-based mesh Booleans; benchmarks show higher speed and robustness on large meshes. NumPy in/out. Easy drop-in candidate for future engine preference.
- **meshlib**: Another high-performance option with Python bindings.
- Pros: Minimal dependency change, keeps current architecture, improves robustness of Join/Cut/Intersect used by FeatureHistory.
- Cons: Still tessellated; no analytic curves/surfaces; STEP remains faceted stub.

### 2. Full B-Rep kernel (OpenCASCADE family)
- **CadQuery** / **build123d**: Python APIs over OCCT (via OCP). True solids, fillets, exact STEP export, mature.
- **pythonocc-core** / **pyOCCT** / **Mod3D**: Lower-level OCCT bindings.
- **cascadio**: Minimal STEP → mesh conversion.
- Pros: Real CAD kernel capabilities matching Fusion/Onshape.
- Cons: Heavy C++ dependency (large wheels, build complexity, not pure Python). Conflicts with "only cross-platform public Python libraries" preference for core path; better as optional later plugin or separate exporter.

### 3. Emerging pure-language kernels
- **cadcore** (Rust): Pure-Rust B-Rep, analytic surfaces, STEP AP203. No Python bindings yet.
- **NVIDIA usd-brep / SMLib**: Open-sourced industrial NURBS kernel with Python bindings (smlibpy). Interesting but heavier and newer.
- **planex2d**: Excellent exact 2D, can feed 3D kernels.

### Recommendation
- **Immediate**: Keep mesh core. Document and prefer `manifold3d` (already optional). Add status reporter so UI/CLI can surface "install manifold3d for robust Booleans".
- **Next polish**: Optionally prefer trueform if benchmarks continue to favor it and packaging is stable.
- **Long-term (if pure-Python limits block manufacturing accuracy)**: Optional CadQuery/build123d bridge for high-fidelity export or specific features (e.g., true shell, analytic STEP). Do not make it a hard dependency.
- No pure-Python B-Rep of production quality exists today; mesh + robust Boolean engine is the practical path.

## Implementation this increment
- Research note (this file).
- `get_geometry_kernel_status()` helper that reports available backends (trimesh, manifold3d, etc.).
- Tests for the status reporter.
- Checklist / NEXT_STEPS / PLAN updated: evaluation complete; pure-Python mesh + optional manifold remains the strategy.

## References
- manifold3d / elalish/manifold
- trimesh boolean engines
- trueform / polydera benchmarks
- CadQuery, build123d, pythonocc documentation
- NVIDIA usd-brep / SMLib open-source notes
