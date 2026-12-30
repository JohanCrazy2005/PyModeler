# Immediate Next Steps

Updated after replacing silhouette and simple HLR stubs with proper face-normal classification.

## Just Completed
- Replaced the stub `get_silhouette_edges` (first-4-edges) with a real adjacency + normal test: an edge is a silhouette when shared by exactly one front-facing and one back-facing face (or is a boundary of a front face).
- Replaced stub `get_visible_edges` / `get_hidden_edges` with classification based on front-facing faces (edges belonging to at least one front-facing face are visible).
- Occlusion-aware helpers now combine silhouette + front-facing edges (still mesh approximation).
- New test verifies a unit cube yields exactly 4 silhouette edges, 4 visible, 8 hidden for the front view, and the same silhouette count for top/right.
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
- Occlusion HLR is a practical mesh approximation (front-facing + silhouette; depth banding still limited); requires a true ray-based HLR or geometry kernel for full accuracy.
- Assembly views produce a merged projection (optionally exploded) plus optional per-instance DXF layers (including silhouette + occlusion + overall dimensions).
- Known edge case: occlusion-aware counts on perfectly coplanar/overlapping cubes can match the simple classification (no strict depth difference).
- Overall dimensions are AABB-based projected extents (mesh approximation); true dimensioning of edges/features requires richer geometry.
- Title block size, absolute position, optional simple vector logo, and optional raster image logo are supported; default auto-placement is unchanged. Extra fields remain fully supported.
- Section polylines are now exact for planar faces and properly chained; non-planar or non-manifold meshes may still produce open chains.
- Silhouette and simple HLR are now exact for planar-faced solids (normal classification); non-planar or non-manifold meshes may produce incomplete outlines.
