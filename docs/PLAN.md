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
CAM multi-setup and compensation are exposed in the UI; toolpath module restored with adaptive fill + G41/G42 emission. Shop drawings support overall AABB dimensions. PreferencesDialog available from View menu. Collection-time import gaps closed. Full DXF dimension export/import (linear/aligned/radius/diameter/angular/ordinate + leader styles + ordinate groups) and additional entity import (SPLINE/ELLIPSE/TEXT/bulge polylines) are now implemented. Remaining Phase 3 blockers are geometry-kernel dependent (true sections, analytic STEP). Assembly shop-drawing transforms now apply correctly.

## Constraints
- Cross-platform public libraries only (numpy, scipy, trimesh, ezdxf, moderngl, jsonschema, …).
- Keep main branch always runnable; tests must pass before push.
- Research notes live in `docs/research/`.

Last updated: 2027-01-01 (Assembly shop-drawing transform path fixed).
