# Immediate Next Steps

Updated after adding Multi-Setup dialog program JSON save/load and wiring coolant dwell + helical entry.

## Just Completed
- MultiSetupDialog now supports Save Program JSON / Load Program JSON (round-trips via MultiSetupProgram.to_dict / from_dict).
- Coolant dwell (G4) and helical entry controls added to the dialog and passed through to ToolpathJob.
- List display shows dwell and helical flags.
- Tests updated and passing for the new dialog source features.

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
3. Stock picker UI wiring for residual visualization (list_stock_mesh_candidates is already present; fix dialog call to compute_residual_against_stock which currently mismatches the return type / signature).
4. G41/G42 wear / compensation modes more completely wired (currently emitted as G41/G42 Dnn).

## After that
- Analytic STEP surfaces (deferred until geometry kernel).
- Further CAM polish (helical entry variants, more Multi-Setup settings such as lead lengths).

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- Non-rect residual is a pure-Python centroid-scale approximation (no Boolean required).
- Application remains runnable: `python -m pymodeler`.
