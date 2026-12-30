# Immediate Next Steps

Updated after adding `ui/shop_drawing_dialog.py` (`ShopDrawingExportDialog`). The dialog configures scale, units, title block size, optional vector logo, and an optional plane-section (with hatch) then calls the existing mesh-based DXF exporter.

## Just Completed
- Added `ShopDrawingExportDialog` that wraps `export_part_shop_drawing_dxf`.
- Dialog supports path selection, scale, units, title block dimensions, logo, and optional section origin/normal + hatch.

## Highest priority
1. Wire the new Shop Drawing Export dialog into the Manufacturing menu in `MainWindow` (import + action + handler).
2. True projected section geometry once a geometry kernel is present (current slice + chaining + optional hatch remains a mesh face-clip approximation only).

## After that
- Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
- Further STEP polish (true analytic surfaces once a geometry kernel is present).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated).
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent.
- Shop-drawing sections support optional hatching of closed loops (ANSI31 on SECTION_HATCH).
