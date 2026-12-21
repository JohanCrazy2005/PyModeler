# Immediate Next Steps

Updated after residual-aware rest machining and multi-setup polish.

## Highest priority
1. Optional manifold3d Boolean kernel.
2. UI exposure for residual mesh overlay / stock visualization.

## After that
- More robust parametric transform (non-uniform scale, constraint re-solve after scale).
- True residual volume analysis against an explicit stock model (beyond corner prisms).

## Notes
- Rest machining now computes four residual corner regions and emits residual-only G-code paths (plus comments).
- `compute_rest_residuals` and `compute_residual_mesh` (four corner prisms) are available and schema-validated via Mesh.
- MultiSetupProgram emits job names, proper tool-change comments, restores gcode on round-trip, and validates offsets / non-empty.
- All major data still validated against JSON schemas in schemas/.
