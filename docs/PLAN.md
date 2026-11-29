# Master Development Plan

## Guiding Principles
1. **Research First, Then Plan, Then Build**: Before any major new area, research how Fusion 360, Onshape, and Mozaik (and related tools) implement it. Document under `docs/research/`. Then write a concrete step-by-step plan. Only then code.
2. **Schema-Driven Data**: Every major module has a JSON Schema. Validate on construction and serialization.
3. **PyQt6 UI**: Cross-platform native feel.
4. **Test Before Push**: Main branch must stay runnable and tested.
5. **Incremental & Visible Progress**: Small, complete, tested features.
6. **Cross-platform**: Windows, macOS, Linux via public Python libraries + PyQt6.
7. **Design-to-Manufacture Mindset**: Even early features should keep manufacturing usefulness in mind (parameters, cut lists, clear part definitions).

## Architecture (updated for CAD focus)
- `schemas/` – Sketch, Feature, Part, Assembly, Parameter, Material, CutList, SheetMetalRule, NestingJob, ToolpathJob, etc.
- `src/pymodeler/core/` – pure parametric logic (no Qt)
- `src/pymodeler/ui/` – PyQt6 (feature tree, viewport, property panels, sketch editor)
- `src/pymodeler/render/` – viewport
- `src/pymodeler/io/` – import/export + manufacturing outputs (DXF via ezdxf, STEP faceted stub)
- `src/pymodeler/cam/` or manufacturing helpers (later)
- `docs/research/` – feature research notes from Fusion / Onshape / Mozaik

## Technology Stack
- Python 3.10+
- PyQt6
- numpy, scipy
- jsonschema
- trimesh (mesh utilities + basic Booleans)
- **ezdxf** (DXF read/write — approved and preferred)
- moderngl / PyOpenGL for viewport
- Optional: manifold3d for robust Booleans, CadQuery / OCP later for B-Rep

## Current Status (2026-11-28)
- Done: Lightweight constraint solver improvements — midpoint + collinear constraints + per-constraint residual reporting + rough dof_estimate. Research updated in docs/research/constraint-solver-stub.md. Phase 5 checklist item complete at this level.
- Done: Minimal sheet-metal flat-length helper (`compute_flat_length` sums flange lengths + bend allowances for a linear chain). Research updated in docs/research/sheet-metal.md. Phase 5 checklist item complete at stub level.
- Done: Pure-Python faceted STEP export stub (`export_mesh_to_step` writes ISO-10303-21 with vertices as CARTESIAN_POINT and triangular faces as FACE / CLOSED_SHELL / MANIFOLD_SOLID_BREP). Research in docs/research/step-export.md. Phase 4 checklist item complete at stub level.
- (remaining prior status items preserved in full history; see git log for complete list)

## Near-term Roadmap
1-49. (done items from prior phases as listed in previous PLAN versions)
50. (done) Lightweight constraint solver improvements (midpoint, collinear, residual reporting).

Keep PLAN, CHECKLIST, and NEXT_STEPS synchronized after every significant run.

Last updated: 2026-11-28 (constraint solver midpoint/collinear + residual reporting)
