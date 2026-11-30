# Assembly Mates / Joints Research Notes

Research for PyModeler basic Assembly mates (rigid / fastened). Sources: Autodesk Fusion Help (Joints, Rigid Groups), Onshape Learning Center (Mating Basics, Fastened mate). Last updated: 2026-11-30.

## Fusion 360 / Autodesk Fusion
- Uses **Joints** (and Constraints) rather than traditional multi-mate stacks.
- **Rigid Joint**: 0 degrees of freedom. Locks two components so they behave as a single fixed unit (no relative translation or rotation).
- Also supports Rigid Groups that lock multiple components together.
- As-Built Joints capture the current relative position and define motion type without moving parts.
- Other joints (Revolute, Slider, Cylindrical, etc.) open specific DOFs; Rigid is the simplest fixed connection.

## Onshape
- Assemblies use **Mates** that align **Mate Connectors** (local coordinate systems).
- **Fastened** mate: removes all 6 degrees of freedom. Parts are completely bonded; relative position is fixed.
- Most common mate type for rigid connections (bolts, welded parts, fixed sub-assemblies).
- Other mates (Revolute, Slider, Cylindrical, Planar, Ball, …) leave specific DOFs free.
- A single Fastened mate often replaces several traditional coincident/concentric/parallel mates.

## Key Concepts for PyModeler
- Extend the Assembly data model with a list of **mates**.
- Each mate references two instances (`instance_a`, `instance_b`) and a type.
- Supported types: `"rigid"`, `"fastened"` (0 DOF), `"revolute"` (1 rotational DOF), `"slider"` (1 translational DOF), `"coincident"` (origin alignment).
- Store an optional **offset** transform (relative pose at zero motion).
- Optional **axis** (x/y/z in the offset frame) and **value** (driven free DOF; null preserves projected current pose).

## Implementation status
1. Schema `mates` array with type, offset, axis, value — done.
2. Mate class + solver with full 4x4 composition — done.
3. Revolute/slider real DOF (no longer pure stubs) — done 2026-11-30.
4. Coincident origin alignment — done.
5. Tests for schema, round-trip, rigid, revolute driven/projected, slider driven/projected, coincident — done.

Future increments: cylindrical/planar mates, full motion simulation, UI exposure.

## Update 2026-11-19 – Richer solver
- Rigid/fastened now use full 4x4 matrix composition (world_B = world_A @ offset) with Euler extraction.
- Revolute and slider types accepted as stubs (apply fixed offset; full DOF later).
- Tests cover rotation composition and stub acceptance.

## Update 2026-11-30 – Revolute / slider DOF
- Revolute: `world_free = world_grounded @ offset @ R_axis(value)`.
- Slider: `world_free = world_grounded @ offset @ T_axis(value)`.
- `value=null` projects free component from current free-instance pose.
- Defaults: revolute axis=z, slider axis=x.

## Update 2026-11-30 – Cylindrical and Planar mates

### Onshape (confirmed)
- **Cylindrical** mate: 2 DOF – translation along Z and rotation about Z of the mate connector (Tz + Rz). Combination of slider + revolute on the same axis.
- **Planar** mate: 3 DOF – translation along X and Y, rotation about Z (Tx + Ty + Rz). Parts can slide and spin while remaining coplanar.

### Fusion
- Equivalent joints exist (Cylindrical, Planar) that open the same DOF sets.

### PyModeler implementation plan
- Add `"cylindrical"` and `"planar"` to mate type enum.
- For multi-DOF, `value` becomes optional number | array | null:
  - cylindrical: array `[translation, rotation]` (or null to project both)
  - planar: array `[tx, ty, rz]`
- Solver composes translation + rotation in the mate frame.
- Projection extracts free components from current relative pose.
- Defaults: cylindrical/planar axis = z (normal).

This keeps the existing 1-DOF path unchanged while enabling richer assembly motion.
