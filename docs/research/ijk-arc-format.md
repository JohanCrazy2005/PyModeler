# IJK Arc Format for Profile Toolpaths

Research notes for Phase 5: optional IJK center-offset format in addition to R-format for arcs.

## Background
G02/G03 arcs can be specified two ways:
- **R-format**: endpoint + signed radius. Compact, but ambiguous near 180°, fails for full circles, and subject to rounding error (controller recomputes center from chord + R).
- **IJK-format**: endpoint + relative center offsets (I = center_x - start_x, J = center_y - start_y). Unambiguous, exact center, preferred by CAM posts and for arcs ≥90–180° or chained features.

## Fusion 360 / Autodesk / general CAM
- Most professional CAM posts prefer IJK for robustness.
- R is offered as a readability option for short arcs.
- Controllers (Fanuc, Haas, LinuxCNC, etc.) accept both; many recommend IJK for precision work.
- Relative IJK (default) is standard; absolute IJK via G90.1 is rarer.

## Algorithm notes
- For any arc (profile segment, lead-in, lead-out), given start point and center:
  - I = center_x - start_x
  - J = center_y - start_y
- Emit `G02/G03 X.. Y.. I.. J..` instead of `R..`.
- Keep R as the default for backward compatibility; add `arc_format="IJK"` option.
- Works for both minor and major arcs; no sign tricks needed.

## Implementation plan (this increment)
1. Add optional `arc_format` parameter (`"R"` or `"IJK"`) to `generate_sketch_profile_gcode`.
2. When emitting profile arcs, lead-in, and lead-out, compute relative I/J from the arc start to center and emit IJK if requested.
3. Research note (this file).
4. Test verifying I and J presence in G-code for an arc profile.
5. Existing R-format tests remain unchanged.

This improves robustness of the sketch-driven profile toolpaths without breaking existing output.
