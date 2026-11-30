# Sketch-Driven Profile Toolpaths with Arc Segments

## Research Notes (2026-11-30)
Sources: Fusion 360 2D Contour / Pocket (arc support in profiles), Onshape CAM, standard G-code G02/G03 for circular arcs.

## Key Points
- Profiles from sketches can include line segments and arc segments (circular).
- Contour toolpaths should follow the offset path, emitting G01 for lines and G02/G03 for arcs (center or R format).
- Lead-in arcs (tangent) already mentioned in prior work; extend to native arc entities.
- Pure-Python implementation: walk closed cycles, preserve arc geometry (center, radius, start/end angles), offset radially for contour, emit appropriate G-code.
- Pocket clearing for non-rectangular remains future; start with contour following.

## Implementation Plan (this increment)
1. Enhance profile extraction to return segment lists (line or arc).
2. Add generate_profile_gcode helper that emits G01/G03 for a closed profile with arcs.
3. Tests for a rectangle-with-arc or simple arc-containing sketch.
4. Schema remains for rectangular jobs; profile generator is additional pure function.
