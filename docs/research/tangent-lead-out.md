# Tangent Lead-Out Arcs for Profile Toolpaths

Research notes for Phase 5: optional lead-out arcs that are tangent to the profile end.

## Fusion 360 / Autodesk
- 2D Contour linking tab supports Lead-Out (Exit) independently of Lead-In.
- Horizontal Lead-Out Radius + Sweep Angle produce a circular arc that departs the contour tangentially.
- Can be set to “Same as Lead-In” or independent values.
- Tangential exit reduces tool shock on exit, improves surface finish at the end of the cut, and gives clearance before retract.
- Common practice: 45–90° sweep, radius similar to lead-in (often 50–100% of tool diameter).

## Onshape / Mozaik / general CAM
- Similar lead-out arcs or linear departures for profile operations.
- Preferred so the tool leaves the material gradually rather than abruptly.

## Algorithm notes
- Determine the unit tangent of the last profile segment at its end point.
- Place a circular arc of given radius and sweep that starts at the profile end with matching tangent direction.
- For a consistent side (e.g., opposite the lead-in approach), offset the arc center perpendicular to the tangent.
- Emit as G02 or G03 (R-format) after the main profile moves, before the final retract.
- Retract occurs after the lead-out ends.

## Implementation plan (this increment)
1. Add optional `lead_out_radius` and `lead_out_sweep` parameters to `generate_sketch_profile_gcode`.
2. Compute tangent of last segment at its end.
3. Generate a simple CCW lead-out arc that is tangent at the profile end.
4. Emit the lead-out after the profile segments.
5. Tests verifying presence of extra arc after the profile.
6. Keep existing lead-in, offset, and rectangular behavior unchanged.

This is a small, complete, tested CAM improvement that pairs with the previous tangent lead-in work.
