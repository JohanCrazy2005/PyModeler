# Immediate Next Steps

Updated after adding overall bounding-box DIMENSION entities to shop-drawing DXF exports.

## Just Completed
- Shop-drawing DXF exports (part and assembly) now optionally emit linear DIMENSION entities for the projected AABB overall width and height on the DIMENSIONS layer.
- Controlled by `include_overall_dims=True` (default). Uses ezdxf `add_linear_dim` + `.render()` with the EZDXF dimstyle.
- New unit test verifies dimensions appear when enabled and are absent when disabled.
- Mesh-based projected AABB only; true driving dimensions from parametric features still require a geometry kernel.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining + optional hatch + area labels + circle detection + overall dims remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing polish (toolpath improvements, multi-setup refinements beyond the dialog).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated).
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent.
- Shop-drawing sections support optional hatching of closed loops (ANSI31 on SECTION_HATCH), area labels, near-circular CIRCLE entities, and now overall DIMENSION entities.
- Multi-setup dialog supports operation type, tool number, rest machining, clear, work offsets, coolant, G-code preview, and direct save to file.
- Application remains runnable: `python -m pymodeler` (or via run_app).
