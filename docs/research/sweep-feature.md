# Sweep Feature Research

**Sources**: Fusion 360 Sweep, Onshape Sweep, FreeCAD Part Sweep.

**Date**: 2026-12-01

## Core Concept

A Sweep feature takes a closed sketch profile and sweeps it along a path (sketch curve, edge, or constructed path) to create a solid. Path can be straight, curved, or 3D.

Common uses: pipes, rails, handrails, extruded-along-curve solids.

## Fusion 360 / Onshape Behavior (summary)

- Profile: closed sketch profile or face.
- Path: open or closed path sketch, edge chain.
- Orientation: path-aligned, or fixed normal.
- Scaling / twist optional later.
- Operation: new body, join, cut, intersect.
- Parametric: path length, profile dimensions drive the result.

## Practical Implementation for PyModeler (this increment)

1. Schema-driven SweepFeature.
2. Initially support straight-line path defined by distance + direction (equivalent to extrude but as sweep for future path support).
3. Optional path_points list for simple polyline path (translate profile along segments).
4. Mesh generation: simple prismatic mesh for straight case; for polyline, sequential translation of profile vertices + side faces.
5. Parameter-aware distance/path.
6. Integrate with FeatureHistory like Extrude/Revolve.
7. Tests for schema, construction, mesh generation (non-empty, correct vertex count).

Future: true curve paths (arcs), twist, scaling, solid path from edges.

This research guides the first SweepFeature implementation.
