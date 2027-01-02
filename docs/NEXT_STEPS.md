# Immediate Next Steps

Updated after tool-table G41/G42 wear / D-register compensation (main).

## Just Completed
- Tool diameter lookup via `DEFAULT_TOOL_TABLE` + `lookup_tool_diameter` (override with `metadata["tool_table"]`).
- `resolve_compensation` handles G41/G42 with D-register, radial wear (`metadata["wear_offset"]`), and control vs computer mode.
- ToolpathJob generate emits compensation notes, G41/G42 D.., and G40 cancel; computer mode is comment-only in this stub.
- Schema `schemas/tool_table.schema.json` documents tool-table shape for future UI/serialization.
- Tests: `tests/test_tool_table_compensation.py` (lookup, resolve, G-code emission).

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
3. Further CAM polish: helical entry variants, more Multi-Setup settings (lead lengths), controller-specific posts (LinuxCNC/GRBL already stubbed).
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
