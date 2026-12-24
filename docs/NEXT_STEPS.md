# Immediate Next Steps

Updated after richer shop-drawing section views (ANSI-style hatching + dimensioned labels).

## Just Completed
- Richer section views in `export_part_shop_drawing`: denser 45-degree hatch lines clipped to the section AABB, overall width/height dimension labels (using existing unit formatting), cutting-plane arrows with "A" markers, and the SECTION label.
- Call site passes display unit and dimension values so labels match the rest of the drawing.
- New test `test_export_part_shop_drawing_section_has_hatching_and_dims` verifies hatch density and dimension text. All shop-drawing tests pass (25/25).

## Highest priority
1. Optional residual wireframe toggle in the Manufacturing / View menu (UI action that calls `set_residual_wireframe`).
2. More complete feature creation dialogs and parametric rebuild wiring.
3. Optional: true projected section geometry once a geometry kernel is present.

## After that
- Wire the compiled edge shader into a real QOpenGLWidget paint path once a persistent context is present.
- Further STEP polish (true analytic surfaces once a geometry kernel is present).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated); helical entry is an arc-sequence approximation, not a true continuous helix.
- All major data still validated against JSON schemas in schemas/.
- Main branch remains runnable; headless tests pass.
