# Immediate Next Steps

Updated after implementing viewport face/edge picking for feature selection.

## Highest priority
1. Stronger assembly mates (fastened, planar).
2. Manufacturing drawing polish.

## After that
- Parametric transform that updates sketches.
- Rest machining / multi-setup CAM polish.

## Notes
- ViewportWidget now supports selection_mode (object/edge/face), pick_with_ray (Shift additive), cycle_selection (~), box_select, and get_entity_selection_string.
- Pure helpers extract_unique_edges, hit_test_nearest_edge/face, hit_test_*_along_ray are headless-testable and used by the widget.
- Main window Contour Flange dialog already consumes selected_edge_indices / selected_face_indices.
- All major data still validated against JSON schemas in schemas/.
