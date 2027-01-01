# Development Plan

Aligned with GOAL.md (parametric CAD + design-to-manufacture, Fusion/Onshape/Mozaik inspired).

## Current phase
Phase 3 polish: FeatureTreeWidget + PropertyPanel wired into MainWindow; SketchEditor from feature-tree; creation dialogs wired into MainWindow Create menu; Joinery Rules + Nesting Preview + Shop Drawing Export + enhanced Multi-Setup Program wired into Manufacturing menu; edge-highlight shader; residual visualization; shop drawings with HLR, sections; joinery full CRUD; sketch profile CAM; zigzag + spiral/Archimedean + morph/facing pocket strategies (inlined into ToolpathJob.generate). Adaptive stepover densifies outer passes. Multi-Setup dialog now exposes strategy, G41/G42 compensation, and adaptive stepover.

## Near-term plan
0. Sketch profile toolpaths (done: offset + miter joins, climb/conventional compensation, lead-in/out, IJK, multi-profile).
0b. Rectangular pocket zigzag strategy (done; concentric default). Generate uses strategies directly in toolpath.py.
0c. Spiral / Archimedean pocket strategies (done: multi-loop spiral + polar approximation).
0d. Morph / facing pocket strategies (done: boundary-scaled spiral + overshoot facing).
0e. Adaptive stepover path geometry for zigzag/facing (done: variable local step near boundaries).
0f. Adaptive radial pitch for spiral / morph / archimedean (done: variable local pitch near outer boundary).
0g. Multi-Setup dialog strategy + compensation + adaptive controls (done).
1. True analytic section curves / STEP surfaces once a B-Rep geometry kernel is available (mesh + optional trimesh path is current practical limit).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
3. Multi-Setup Program dialog enhanced and wired into Manufacturing menu.

## Architecture reminders
- All major modules validated against JSON Schemas in `schemas/`.
- PyQt6 for UI.
- Cross-platform public libraries only (numpy, scipy, trimesh, ezdxf, moderngl, jsonschema, …).
- Keep main branch always runnable; tests must pass before push.
- Research notes live in `docs/research/`.

Last updated: 2027-01-01 (optional trimesh plane-slice for shop-drawing sections).
