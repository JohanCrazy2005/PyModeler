# Immediate Next Steps

Updated after restoring a fully working Sketch module (arc discretization + nested-hole profile extraction, open-polyline plane transform) and completing FeatureHistory helpers (add_extrude/add_hole, get_extrude_features, get_active_count, active_features, recompute_meshes with proper from_dict reconstruction). Also improved shop-drawing section views with real mid-plane mesh slices and replaced the isometric placeholder with projected mesh edges.

## Just Completed
- Shop drawings: isometric view now projects unique mesh edges (30° isometric) instead of a placeholder diamond; cube produces 12 projected lines.
- Restored complete Sketch class (entity builders, constraint convenience methods, schema validation) from clean history.
- Implemented extract_simple_profiles with:
  - Closed-loop detection from lines and arcs.
  - Arc discretization into intermediate polyline points (>8 points for arc-joined tests).
  - Nested-hole assignment (outer area 100 + hole area 16).
  - Near-full arcs become circle profiles.
- extract_open_polyline walks open chains, applies sketch-plane transform, and supports entity_ids.
- Mesh helpers (extract_polyline_from_mesh_edges, extract_face_loop_polyline with break_edge, find_face_edge_index, plane_from_face, circle_from_3points) made functional.
- FeatureHistory helpers added; from_dict reconstructs Extrude/Hole/Revolve objects so round-trips work.
- Shop drawings: slice_mesh_with_plane computes face-clip intersection segments; section view now draws real mid-plane geometry in addition to hatch.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice is mesh-edge/face-clip approximation).
2. Optional: richer shop drawings (improved HLR / silhouettes, assembly views, true analytic sections).
3. Optional: further GL polish (geometry-shader constant-width lines).
4. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing helpers or joinery rule editing UI if useful.

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent). One pre-existing SweepFeature._generate_stations gap remains.
