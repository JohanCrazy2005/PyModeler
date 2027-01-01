# Immediate Next Steps

Updated after exposing strategy, compensation (G41/G42), and adaptive stepover in the Multi-Setup dialog, and restoring missing toolpath helpers so the package imports cleanly.

## Just Completed
- MultiSetupDialog now exposes strategy (6 options), compensation (none/G41/G42), adaptive stepover checkbox, and outer factor spinbox.
- Sample jobs created from the dialog carry those fields into ToolpathJob and they appear in the job list + generated G-code.
- Restored MultiSetupProgram constructor to accept [(job, offset), ...] + name (matches tests and dialog).
- Restored create_toolpath_from_part, list_stock_mesh_candidates, prepare_boolean_residual_overlay, prepare_multi_body_residual_overlay, and _bbox_from_part so core imports and stock/residual tests pass.
- Facing overshoot increased so coverage beyond the rectangle is visible in G-code.

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- G41/G42 wear / compensation modes more completely wired (currently emitted as G41/G42 Dnn).
- Further CAM polish (rest machining integration with adaptive, multi-setup adaptive params per job).
- Optional: persist Multi-Setup dialog settings / more job parameters (feeds, depths) in the UI.

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- All six schema strategies emit usable paths; adaptive densifies outer passes for zigzag/facing/spiral/morph/archimedean.
- Application remains runnable: `python -m pymodeler`.
