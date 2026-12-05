# PyModeler Plan

Living high-level plan. See CHECKLIST.md for detailed status and NEXT_STEPS.md for immediate tasks.

## Current Focus (Phase 4/6 polish)
- Sweep mesh generation fully restored (polyline, arc, cubic spline paths + twist + parallel-transport frames).
- Loft mesh generation fully restored (multi-section, arc-length resampling, start_offset alignment, optional guide rails).
- FeatureHistory recompute generates Sweep and Loft meshes.
- Next: full Pattern mesh generation, then Boolean edge cases and richer CAM.

## Phases
- Phase 0–3: Foundation, sketching, parts/assemblies, viewport — complete.
- Phase 4: Advanced features (Hole/Fillet/Chamfer/Shell, sheet metal, nesting, drawings, STEP) — largely complete.
- Phase 5–6: Constraint solver, mates, Sweep/Loft/Pattern, CAM — Sweep and Loft restored; Pattern mesh generation remaining.

Progress is incremental. Always validate against schemas/ and keep main green.
