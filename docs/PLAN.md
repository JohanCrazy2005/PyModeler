# PyModeler Plan

Living high-level plan. See CHECKLIST.md for detailed status and NEXT_STEPS.md for immediate tasks.

## Current Focus (Phase 4/6 polish)
- Sweep mesh generation fully restored (polyline, arc, cubic spline paths + twist + parallel-transport frames).
- Loft mesh generation fully restored (multi-section, arc-length resampling, start_offset alignment, optional guide rails).
- Pattern mesh generation fully restored (linear/circular/rectangular/path + suppress + orient-to-path + spline/arc segments).
- FeatureHistory recompute generates Sweep, Loft, and Pattern meshes.
- Next: richer CAM and sheet-metal refinements.

## Phases
- Phase 0–3: Foundation, sketching, parts/assemblies, viewport — complete.
- Phase 4: Advanced features (Hole/Fillet/Chamfer/Shell, sheet metal, nesting, drawings, STEP) — largely complete.
- Phase 5–6: Constraint solver, mates, Sweep/Loft/Pattern, CAM — Sweep, Loft, and Pattern restored.

Progress is incremental. Always validate against schemas/ and keep main green.
