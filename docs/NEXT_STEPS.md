# Immediate Next Steps

Updated after adding optional raster logo (ezdxf IMAGE) support to the shop-drawing title block.

## Just Completed
- Added optional `logo_image_path` parameter to `export_part_shop_drawing_dxf` and `export_assembly_shop_drawing_dxf`.
- When a valid image file path is supplied, a raster logo is inserted via ezdxf IMAGE into the bottom-left of the title block on the TITLEBLOCK layer.
- Existing vector `include_logo` (circle + cross) remains unchanged and independent.
- New focused test creates a minimal PNG and verifies an IMAGE entity appears on TITLEBLOCK while the title-block polyline stays intact.
- All shop-drawing tests pass; main branch remains runnable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent.
- Occlusion HLR is a practical mesh approximation (sample-based depth banding); requires `rtree` for full accuracy, falls back cleanly otherwise.
- Assembly views produce a merged projection (optionally exploded) plus optional per-instance DXF layers (including silhouette + occlusion + overall dimensions).
- Known edge case: occlusion-aware counts on perfectly coplanar/overlapping cubes can match the simple classification (no strict depth difference).
- Overall dimensions are AABB-based projected extents (mesh approximation); true dimensioning of edges/features requires richer geometry.
- Title block size, absolute position, optional simple vector logo, and optional raster image logo are supported; default auto-placement is unchanged. Extra fields remain fully supported.
