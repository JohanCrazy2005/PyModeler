# Development Plan

Aligned with GOAL.md (parametric CAD + design-to-manufacture, Fusion/Onshape/Mozaik inspired).

## Current phase
Phase 3 polish: FeatureTreeWidget + PropertyPanel wired into MainWindow; SketchEditor from feature-tree; creation dialogs wired into MainWindow Create menu; Joinery Rules + Nesting Preview + Shop Drawing Export + enhanced Multi-Setup Program wired into Manufacturing menu (Extrude/Revolve/Sweep/Loft/Pattern/Hole/Fillet/Chamfer/Shell); edge-highlight shader; residual visualization via StockPickerDialog; shop drawings with HLR, sections, optional hatch; joinery full CRUD.

## Near-term plan
0. Sketch profile toolpaths (done: offset + miter joins, lead-in/out, IJK, multi-profile, climb/conventional side selection).
1. True projected section geometry (area labels + near-circular CIRCLE detection now present; still mesh approx) / analytic STEP surfaces once a geometry kernel is available.
2. Optional: further per-instance refinements (overall AABB dims now present for both parts and assembly instances).
3. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
4. Multi-Setup Program dialog enhanced (operation, tool #, rest machining, clear, G-code save) and wired into Manufacturing menu.

## Architecture reminders
- All major modules validated against JSON Schemas in `schemas/`.
- PyQt6 for UI.
- Cross-platform public libraries only (numpy, scipy, trimesh, ezdxf, moderngl, jsonschema, …).
- Keep main branch always runnable; tests must pass before push.
- Research notes live in `docs/research/`.

Last updated: 2026-12-31 (climb/conventional compensation side selection for profile offsets).
