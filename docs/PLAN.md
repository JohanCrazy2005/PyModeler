# PyModeler Plan

Living high-level plan. See GOAL.md, CHECKLIST.md, and research notes for detail.

## Architecture pillars
- PyQt6 UI shell
- JSON Schema validation for every major data module
- Modular core (mesh, sketch, features, part, assembly, CAM stubs)
- moderngl viewport
- ezdxf shop drawings / DXF

## Delivery cadence
Prefer small, tested increments on main. Never leave the app un-runnable.

## Current focus
CAM multi-setup and compensation are exposed in the UI; toolpath module has adaptive fill, G41/G42 with tool-table radius/wear lookup, optional G10 L1, and MultiSetup M06 tool changes. Shop drawings support overall AABB dimensions. Residual mesh computation (corner prisms, non-rect centroid-scale offset, stock AABB residual, multi-body residual overlay) and rest-machining G-code integration are implemented. Stock picker supports single- and multi-mesh residual overlay with Boolean union when an engine is present. Remaining Phase 3 blockers are geometry-kernel dependent (true sections, analytic STEP).

## Constraints
- Cross-platform public libraries only (numpy, scipy, trimesh, ezdxf, moderngl, jsonschema, …).
- Keep main branch always runnable; tests must pass before push.
- Research notes live in `docs/research/`.

Last updated: 2027-01-02 (tool-table radius/wear compensation for G41/G42).
