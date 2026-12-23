# Immediate Next Steps

Updated after implementing helical entry refinements, adaptive stepover length estimates, MultiSetupProgram tool-change / work-offset generation, ToolpathJob.from_dict, and proper coolant codes (M07 mist / M08 flood).

## Just Completed
- Helical entry: when `helical_entry=True` and `helix_radius > 0`, generate emits successive arc approximations (`lead_arc_cmd` + R + Z) with pitch control instead of a straight plunge. Tests in `tests/test_helical_entry.py`.
- Adaptive stepover now increases `estimated_length` proportionally to denser outer passes so existing adaptive tests pass.
- ToolpathJob.from_dict for round-trips.
- Coolant emits M08 (flood) / M07 (mist) + optional G4 dwell; tool-radius inset on pocket starts.
- MultiSetupProgram: accepts list of (job, offset[, comment]), generates combined G-code with G54/G55… offsets, M06 tool changes, job names, and from_dict. create_rough_finish_pair sets distinct tool numbers.
- All CAM tests (toolpath, adaptive, cam_polish, rest, multi_setup, helical) pass.

## Highest priority
1. Optional line-width spinboxes in a preferences dialog (beyond the current QInputDialog).
2. Optional richer shop drawings and section views.
3. Optional deeper residual visualization (wireframe overlay, volume label in viewport).

## After that
- More complete feature creation dialogs and parametric rebuild wiring.
- Wire the compiled edge shader into a real QOpenGLWidget paint path once a persistent context is present.
- Further STEP polish (true analytic surfaces once a geometry kernel is present).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass.
