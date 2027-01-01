# Immediate Next Steps

Updated after restoring missing sketch geometry extractors.

## Just Completed
- Restored `circle_from_3points` (circumcircle + oriented angles).
- Restored `plane_from_face` (centroid + orthonormal axes from mesh face).
- Restored `extract_open_polyline` (open line-chain → world points, plane-aware).
- Restored `extract_polyline_from_mesh_edges`, `extract_face_loop_polyline`, and `find_face_edge_index`.
- Fixed pre-existing collection/import errors in `tests/test_arc3pt.py`, `tests/test_extract_open_polyline.py`, and `tests/test_sketch_on_plane.py` (15 tests now pass).

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
3. Complete residual visualization integration (non-rect paths, stock picker UI wiring).
4. Wire rest machining adaptive params per multi-setup job; persist more Multi-Setup dialog settings.

## After that
- G41/G42 wear / compensation modes more completely wired (currently emitted as G41/G42 Dnn).
- Analytic STEP surfaces (deferred until geometry kernel).
- Further CAM polish (helical entry variants, coolant dwell persistence in multi-setup UI).

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- Application remains runnable: `python -m pymodeler`.
