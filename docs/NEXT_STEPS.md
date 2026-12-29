# Immediate Next Steps

Updated after restoring a functional shop-drawing module and adding optional simple vector logo support to the title block.

## Just Completed
- Restored `src/pymodeler/io/shop_drawing.py` (it had been left as a placeholder). The module again provides the projection helpers, section slicing stubs, assembly mesh collection/merge/explode, and both JSON and DXF exporters.
- Title-block size and absolute position remain configurable (`title_width`, `title_height`, `title_x`, `title_y`); default auto-placement is unchanged.
- Added optional `include_logo=True` that draws a simple vector logo (circle + cross) inside the title block on the TITLEBLOCK layer. Default is off so existing callers are unaffected.
- Focused test verifies the logo entities appear and the title-block polyline extents stay correct.
- All shop-drawing and assembly shop-drawing tests pass.
- Main branch remains runnable.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.
- Optional title-block image support via ezdxf IMAGE (requires an external image file).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent.
- Occlusion HLR is a practical mesh approximation (sample-based depth banding); requires `rtree` for full accuracy, falls back cleanly otherwise.
- Assembly views produce a merged projection (optionally exploded) plus optional per-instance DXF layers (including silhouette + occlusion + overall dimensions).
- Known edge case: occlusion-aware counts on perfectly coplanar/overlapping cubes can match the simple classification (no strict depth difference).
- Overall dimensions are AABB-based projected extents (mesh approximation); true dimensioning of edges/features requires richer geometry.
- Title block size, absolute position, and optional simple vector logo are supported; default auto-placement is unchanged. Extra fields remain fully supported.
