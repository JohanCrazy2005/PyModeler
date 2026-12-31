# Tool Radius Compensation / Parallel Offset for Profile Toolpaths

Research notes for Phase 5: proper parallel offset of mixed line + arc profiles.

## Fusion 360
- Compensation Type options: In computer (CAM computes offset path), In control (G41/G42), Wear, Inverse wear.
- In computer: toolpath is the actual tool center path, offset by tool radius from the part contour.
- Lead-in/out required for compensation activation.
- Handles arcs by adjusting radius; joins with fillets or miters as needed.
- Sideways compensation: left/right relative to cut direction (climb vs conventional).

## Onshape
- CAM not as mature as Fusion, but similar concepts in manufacturing extensions.
- Offset of profiles is a core geometry operation used in both modeling and CAM prep.

## Mozaik
- Center-line machining: part size offset by half tool diameter.
- Per-tool diameter critical; updates when tool is sharpened.
- Pocket strategies (raster, radius) with corner radius options.

## Algorithm notes (from literature)
- Offset each segment independently:
  - Line: translate both ends by offset * unit normal (left or right).
  - Arc: new_radius = old_radius ± offset (sign depends on inside/outside and arc direction).
- At joints: compute intersection of consecutive offset segments, or insert a circular arc of radius |offset| for round join.
- For closed profiles, ensure consistent winding (usually CCW for outer).
- Handle self-intersections / trim for complex cases (advanced; start with simple non-self-intersecting profiles).

## Implementation plan for this increment
- Add `offset_profile_segments(segments, offset)` helper.
- Positive offset = outward (for typical CCW outer contour).
- Apply to both lines and arcs.
- For this first version: simple endpoint offset + radius adjust; join by connecting endpoints (miter-like for sharp corners, or note as future).
- Update `generate_sketch_profile_gcode` to apply offset before emission.
- Tests for a rectangle (lines) and a mixed arc profile.

This keeps the main branch runnable and adds a concrete CAM foundation.

## Implementation status (2026-12-01)
- ToolpathJob fully restored and tested: all strategies, lead-in/out, corner radius arcs.
- Contour operation applies outward tool-radius offset.
- offset_profile_segments + generate_sketch_profile_gcode provide basic parallel offset for sketch profiles (lines + arcs).
- Ready for adaptive stepover and G41/G42 next.

## Update (2026-12-31)
- `offset_profile_segments` now supports `join="miter"` (default), `"bevel"`, and `"round"`.
- Miter computes line-line intersections so consecutive offset segments meet exactly at corners (closed profiles wrap correctly).
- Round inserts a simple fillet arc of radius |offset|.
- `generate_sketch_profile_gcode` accepts and forwards the `join` parameter.
- Tests confirm continuous corners on a closed square and that bevel still leaves gaps.
- Added climb vs conventional compensation side selection (`compensation="left"|"right"|"climb"|"conventional"`).
  Uses signed area of the profile to flip the offset sign so that climb places the tool on the outside of a typical external CCW contour (M03).
- New tests cover winding detection and that climb expands a CCW square.
