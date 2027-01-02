# Immediate Next Steps

Updated after lead-in / lead-out length support on ToolpathJob + MultiSetup dialog.

## Just Completed
- Restored a working `src/pymodeler/core/toolpath.py` (was a broken "SEE_FILE" stub) that provides ToolpathJob, MultiSetupProgram, residual helpers, and schema validation.
- ToolpathJob.generate now emits linear lead-in and lead-out moves when `lead_in_length` / `lead_out_length` > 0; estimated length includes them.
- MultiSetupDialog exposes lead-in / lead-out spin boxes and wires them into sample jobs; list display shows lead lengths.
- Tests: `tests/test_lead_lengths.py` (emission, zero case, round-trip).

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
3. Further CAM polish: helical entry variants (radius/pitch UI), more Multi-Setup settings, controller-specific posts (LinuxCNC/GRBL already stubbed).
4. Optional: exercise `pip install manifold3d` (project.optional-dependencies.boolean) in CI so Boolean-union residual path is covered.

## After that
- Analytic STEP surfaces (deferred until geometry kernel).
- Restore fuller MainWindow feature tree, outliner, and property panel (currently minimal runnable shell).
- Richer tool library UI wiring and optional G10 L1 / H-length offset emission.

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- Non-rect residual is a pure-Python centroid-scale approximation (no Boolean required).
- Stock residual uses Boolean cut when engine present, else AABB volume difference.
- Multi-body residual prefers true Boolean union when trueform or manifold3d is installed.
- Application remains runnable: `python -m pymodeler`.
