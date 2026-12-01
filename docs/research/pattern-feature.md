# Pattern Features Research (Parametric CAD)

**Sources**: Autodesk Fusion 360 Help (Circular Pattern, Rectangular Pattern, Pattern reference), Onshape Pattern documentation, community tutorials.

**Date**: 2026-12-01

## Core Concept

Pattern features duplicate existing geometry (features, bodies, faces, or components) in a regular arrangement.

### Linear / Rectangular Pattern
- Distributes instances along one or two linear directions.
- Parameters: direction vector(s), spacing (or total extent), count (quantity including seed).
- Options: symmetric distribution, suppress individual instances.

### Circular Pattern
- Distributes instances around a central axis.
- Parameters: axis (point + direction), total angle or angle step, count.
- Distribution: Full (360°), Partial (to angle), Symmetric.

### Implementation Notes for PyModeler
- Mesh-based: take a source feature's generated mesh and create transformed copies.
- Linear: translate by multiples of direction * spacing.
- Circular: rotate around axis by multiples of angle.
- Integrate with FeatureHistory so patterns can reference previously computed meshes.
- Schema-driven, parameter-aware (spacing/angle/count can be expressions).
- Initial version: single-direction linear and basic circular; join/cut operations deferred.

This guides the first PatternFeature: a schema-validated feature that produces multiple transformed mesh instances from a source.
