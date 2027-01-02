# Immediate Next Steps

Updated after tool-table compensation polish: radius lookup, wear offsets, D-register override, and control vs computer mode notes.

## Just Completed
- Added `DEFAULT_TOOL_TABLE`, `lookup_tool_diameter`, and `resolve_compensation` helpers.
- `ToolpathJob.generate()` now emits richer compensation comments (radius, wear, D-register) and supports control (G41/G42 + G40) vs computer (comment-only stub) modes via metadata.
- New tests in `tests/test_tool_table_compensation.py` cover lookup, wear, D-register, and G-code emission (all pass).

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
3. Computer-mode compensation that actually pre-offsets the rectangular fill path using the resolved radius.
4. Optional: surface `pip install manifold3d` in CI extras so the Boolean-union path is exercised in CI.

## After that
- Analytic STEP surfaces (deferred until geometry kernel).
- Further CAM polish (helical entry variants, more Multi-Setup settings such as lead lengths).
- Restore fuller MainWindow feature tree, outliner, and property panel (currently minimal runnable shell).

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- Non-rect residual is a pure-Python centroid-scale approximation (no Boolean required).
- Stock residual uses Boolean cut when engine present, else AABB volume difference.
- Multi-body residual now prefers a true Boolean union when trueform or manifold3d is installed.
- Compensation now resolves tool-table diameter + wear and emits clearer G41/G42 / G40 sequences.
- Application remains runnable: `python -m pymodeler`.
