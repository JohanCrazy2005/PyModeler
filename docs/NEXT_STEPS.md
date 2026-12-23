# Immediate Next Steps

Updated after implementing the actual edge-highlight shader path (moderngl program compilation when a context is available) and restoring a functional MainWindow.

## Highest priority
1. Optional deeper CAM polish (helical entry refinements, adaptive stepover, multi-setup residual awareness).
2. Optional line-width spinboxes in a preferences dialog (beyond the current QInputDialog).
3. Optional richer shop drawings and section views.

## After that
- More complete feature creation dialogs and parametric rebuild wiring.
- Better residual visualization (wireframe overlay, volume label in viewport).
- Wire the compiled edge shader into a real QOpenGLWidget paint path once a persistent context is present.

## Notes
- Edge highlight shader path: ViewportWidget now contains GLSL sources for edge lines, `initializeGL` attempts moderngl compilation (standalone context for verification), and `get_edge_highlight_shader_status` reports readiness. Headless-safe; tests in test_viewport_edge_shader.py. paintGL early-returns without a compiled program.
- MainWindow restored to a functional shell (menus, QSettings persistence, StockPickerDialog, ExtrudeDialog, add_cube, history). Previous placeholder removed.
- QSettings persistence for View menu line-path options remains.
- All major data still validated against JSON schemas in schemas/.
