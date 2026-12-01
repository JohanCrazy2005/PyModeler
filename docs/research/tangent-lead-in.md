# Tangent Lead-In Arcs for Profile Toolpaths

Research notes for Phase 5: optional lead-in arcs that are tangent to the profile start.

## Fusion 360 / Autodesk
- 2D Contour / Pocket linking tab supports Lead-In (Entry).
- Horizontal Lead-In Radius + Lead-In Sweep Angle produce a circular arc that approaches the contour tangentially.
- Linear Lead-In Distance is used to activate cutter compensation (G41/G42) before material contact.
- Tangential entry improves surface finish and reduces tool shock compared to direct plunge or radial entry.
- Sweep typically 45–90°. Larger radius = gentler entry.

## Onshape / Mozaik
- Similar concepts: entry moves, lead-in arcs, or linear ramps for profile machining.
- Preferred for CNC: arc or spiral entry so the tool engages gradually.

## Algorithm notes
- Determine the unit tangent of the first profile segment at its start point.
- Place a circular arc of given radius and sweep that ends at the profile start with matching tangent direction.
- For a left-side (climb) or right-side approach, the arc center is offset perpendicular to the tangent.
- Emit as G02 or G03 (R-format or IJK) before the main profile moves.
- Plunge can occur at the start of the lead-in (or along a short linear if desired).

## Implementation plan (this increment)
1. Add optional `lead_in_radius` and `lead_in_sweep` parameters to `generate_sketch_profile_gcode`.
2. Compute tangent of first segment.
3. Generate a simple CCW/CW lead-in arc that is tangent at the profile start.
4. Emit the lead-in before the profile segments.
5. Tests verifying presence of extra arc and that the lead-in ends at the profile start.
6. Keep existing rectangular and offset behavior unchanged.

This is a small, complete, tested CAM improvement.
