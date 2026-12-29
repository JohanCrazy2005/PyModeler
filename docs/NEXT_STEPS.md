# Immediate Next Steps

Updated after improving mesh plane-slice + chaining for shop-drawing sections.

## Just Completed
- Replaced the crude dummy `slice_mesh_with_plane` with a real face-edge intersection that returns exact segments on the cutting plane.
- Improved `chain_section_segments` to greedily connect endpoints (with tolerance) into polylines, closing loops when endpoints meet.
- Optional `section_origin` / `section_normal` / `section_view` parameters on `export_part_shop_drawing_dxf` now emit a SECTION layer containing the chained, projected polylines.
- New tests verify a unit cube mid-plane yields exactly one closed square and that the DXF contains a closed SECTION polyline.
- All shop-drawing tests pass; main branch remains runnable.

## Highest priority
1. True analytic section geometry once a geometry kernel is present (current implementation is a robust mesh-face clip + chaining approximation).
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
- Section polylines are now exact for planar faces and properly chained; non-planar or non-manifold meshes may still produce open chains.
