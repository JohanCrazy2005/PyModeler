# Rest-Machining Residual: Non-Rectangular via Stock Boolean

## Research Notes (2026-12-07)

Fusion 360, Onshape, Mastercam, and other CAM systems compute rest machining residual by maintaining an in-process stock model:

- After a roughing operation with a larger tool, the system subtracts the swept volume of that tool (profile offset by tool radius, then extruded / swept along the toolpath) from the previous stock.
- The remaining volume is the residual stock. A subsequent smaller tool generates toolpaths only where residual thickness exceeds a threshold.
- For 2.5D pockets the swept volume is well approximated by an inward-offset of the pocket profile extruded to depth.
- Corner residuals appear naturally as the difference between the sharp profile and the rounded tool reach; Boolean difference captures both corner and wall residuals.

## Implementation in this increment

- Added `compute_nonrect_residual_mesh(profile_points, depth, previous_tool_diameter, ...)` in `core/toolpath.py`.
- Performs pure-Python profile offset (centroid-scale fallback, robust for convex shapes).
- Builds stock and removed prisms via `_polygon_prism`.
- Prefers true Boolean residual (`mesh_boolean` cut) when trimesh + manifold3d/trueform are available.
- Always provides a pure-Python fallback using the existing rectangular corner-prism residual on the bounding box, so the function is useful even without optional engines.
- Research-first: documented here before code.

This completes the NEXT_STEPS item for non-rectangular residual mesh via full stock Boolean (profile offset + swept volume).
