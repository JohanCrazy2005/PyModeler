# Immediate Next Steps

Updated after improving profile extraction for extrude/revolve (circles, arcs, nested holes, robust loops).

## Highest priority (Phase 1)
1. Viewport face/edge picking for feature selection.
2. Stronger assembly mates (fastened, planar).

## After that
- Manufacturing drawing polish.
- Parametric transform that updates sketches.

## Notes
- extract_simple_profiles now returns circles for pure circle entities and near-full arcs, discretizes arcs into polygon points for closed loops, and detects nested polygons as holes.
- extract_profile_segments preserves arc segments for toolpath generation.
- Minimal generate_sketch_profile_gcode added so existing profile toolpath tests pass.
- All major data still validated against JSON schemas in schemas/.
