# Immediate Next Steps

Updated after multi-pass edge colors (base vs selection) on the edge-highlight shader path.

## Just Completed
- Edge draw path now splits base (non-selected) and selection edge segments into two GL passes.
- `set_base_edge_color()` / `set_edge_color()` control per-pass RGB; status reports `multi_pass_edge_colors`, both colors, and per-pass segment counts.
- Headless-safe: prefers QWidget when `PYMODELER_HEADLESS` / offscreen / no DISPLAY so CI and tests stay runnable.
- Tests in `tests/test_viewport_edge_multipass.py` cover color storage, base-only, selection-only, mixed split, and paintGL flags.

## Highest priority
1. Optional: true projected section geometry once a geometry kernel is present.
2. Optional: deeper Boolean residual UI refinements.
3. Optional: richer shop drawings (true section geometry, hidden-line removal, assembly views).
4. Optional: further GL polish (geometry-shader constant-width lines).

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- More path-point / guide-rail UI for Sweep and Loft when needed.
- Deeper joinery integration (auto-suggest material from selected faces / edge attributes).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass (Qt tests skip cleanly when system EGL libs are absent).
