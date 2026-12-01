# Loft Feature Improvements Research

**Sources**: Autodesk Fusion 360 Help (Loft), Onshape Loft documentation, community tutorials on point mapping and guide rails.

**Date**: 2026-12-01

## Key Concepts from Fusion 360 / Onshape

- **Profiles**: Ordered list of closed sketches or faces. Order matters; reordering supported.
- **Point mapping / vertex matching**: Critical to avoid twisting. CAD systems allow users to align corresponding points (green arrows in Fusion). Best results when profiles have the same number of vertices/segments (e.g., split circle into 4 arcs to match rectangle).
- **Resampling**: Internally, systems resample or reparameterize profiles so corresponding points blend smoothly. Arc-length or uniform sampling is common.
- **End conditions**: Free, Direction, Tangent, Curvature (G1/G2) for start/end profiles.
- **Guide type**:
  - **Rails**: Curves that must intersect every profile; pull the surface toward them.
  - **Centerline / Path**: Influences intermediate sections (more like a guided sweep); does not require exact intersection in the same way.
- **Ruled loft**: Straight-line connections between profiles (no intermediate smoothing).

## Practical Priorities for PyModeler

1. **Better profile resampling** (this increment): Resample all profiles to a common point count using cumulative arc-length parameterization so points are evenly distributed. Reduces artifacts when profiles have different vertex counts.
2. **Start-point alignment offset**: Optional integer offset so the user (or later UI) can shift which point is considered "start" to minimize twist.
3. Future: Guide rails (schema for rail sketch IDs), end-condition stubs, ruled mode.

This note guides the next concrete improvement to LoftFeature.generate_mesh.
