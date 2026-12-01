# Sweep: Arc Paths, Twist, and Profile Orientation

## Research summary (Fusion 360 / Inventor / Onshape / Creo style)
- Standard sweep: closed profile along a path (straight, polyline, arc, spline).
- Orientation: “Follow Path” keeps the profile normal to the local tangent (preferred for pipes, tubes); “Parallel” keeps the original plane orientation.
- Twist: total rotation of the profile about the path tangent, distributed along the length (useful for screws, twisted bars).
- Arc paths are common (circular trajectory); approximated by polylines with sufficient segments.
- Guide rails / surfaces for more advanced control are later goals.

## Implementation choices for PyModeler
- Schema-driven: `path_type` = “polyline” | “arc”, plus arc parameters (`arc_center`, `arc_radius`, angles, axis, segments).
- Optional `twist` (degrees) applied linearly.
- Local orthonormal frame at each station: tangent as local Z, parallel-transport-like up vector to avoid flips, then optional twist rotation about the tangent.
- Profile (2-D XY) is transformed by the frame so it stays perpendicular to the path.
- Pure Python + NumPy; no external geometry kernel required.

## Status
Basic arc + twist + oriented sweep is now available. Further improvements (true spline paths, guide curves, better mesh quality) remain future work.
