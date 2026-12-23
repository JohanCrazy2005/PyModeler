# Immediate Next Steps

Updated after wiring non-rect residual into rest-machining toolpaths.

## Highest priority
1. Optional stock picker dialog in main window (use list_stock_mesh_candidates + prepare_boolean_residual_overlay).
2. Further viewport polish (edge highlight shaders when GL context available, screen-space line width).
3. Additional line-path visual options (edge thickness by selection).

## After that
- Deeper CAM polish (helical entry, adaptive stepover refinements, multi-setup residual awareness).

## Notes
- Non-rect residual toolpath wiring: `compute_nonrect_residual_mesh` result can now be used as residual body for ToolpathJob. `extract_clearing_regions_from_mesh` produces regions that are attached via `job.metadata["residual_regions"]`; `generate()` emits residual-only G-code paths when present. Headless-safe. New test in test_nonrect_residual_toolpath.py.
- Restored complete headless-safe toolpath module (ToolpathJob, residual helpers, stock box, Boolean residual attach, non-rect offset prisms, MultiSetupProgram) and minimal ViewportWidget (lighting presets, draw-batch summaries, materials, residual overlays) so main remains importable and residual/lighting tests pass.
- All major data still validated against JSON schemas in schemas/.
