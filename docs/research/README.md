# Research Notes

This folder holds structured research on features of parametric CAD and design-to-manufacture applications (Fusion 360 / Autodesk Fusion, Onshape, Mozaik, and related tools).

**Mandate**: Before starting major new feature areas, consult the web, document findings here, then update PLAN.md / CHECKLIST.md with a concrete step-by-step plan. Only then implement.

## Contents
- `fusion-360-parametric.md` – Parametric modeling, sketch constraints & dimensions, feature timeline, parameters.
- `onshape-part-studio.md` – Part Studios, feature history, configurations approach.
- `mozaik-manufacturing.md` – Cut lists, nesting, joinery, manufacturing outputs.
- `joinery-rules.md` – Joinery rule library (dado, dowel, screw, tenon) schema + suggestion stub.
- `feature-inventory.md` – Prioritized inventory of capabilities aligned with the CAD/CAM goal.
- `assembly-mates.md` – Rigid / fastened mates (Fusion Joints, Onshape Fastened).
- `bom.md` – Basic Bill of Materials generation from Parts or Assemblies.
- `dxf-export.md` – DXF export stub using ezdxf for sketches and closed profiles.
- `sheet-metal.md` – Sheet-metal rules (thickness, bend radius, K-factor), flanges, flat patterns, nesting concepts (Fusion / Onshape / Mozaik).
- `geometry-kernel.md` – Evaluation of mesh Boolean engines (manifold3d, trueform) vs full B-Rep kernels (CadQuery/build123d). Recommendation: keep pure-Python mesh + optional manifold3d.
- `cam-polish.md` – Tool-change sequences, rough/finish sequencing, and rest-machining concepts.
- Legacy notes (from earlier Blender-focused research): `blender-core-features.md`, `extrude-operator.md`, `inset-operator.md`, `viewport-essentials.md`.

Last updated: 2026-12-13 (joinery rules library)
