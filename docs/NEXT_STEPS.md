# Immediate Next Steps

Updated after multi-body residual polish: true Boolean union path when robust engine available, with sequential/concat fallbacks and clearer method tags.

## Just Completed
- Added `union_machined_meshes` helper that prefers trueform/manifold multi-mesh Boolean union when installed, then sequential `mesh_boolean` join, then pure concatenation fallback.
- `prepare_multi_body_residual_overlay` now reports `union_method` and includes it in the method/notes so UI and tests can distinguish Boolean vs fallback.
- New tests in `tests/test_multi_body_residual_union.py` cover single/empty/two-mesh union and overlay method reporting (pass without manifold3d).
- Residual and stock-picker tests remain green.

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
3. Further G41/G42 wear / compensation modes (tool-table radius lookup, more complete controller modes).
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
- Application remains runnable: `python -m pymodeler`.
