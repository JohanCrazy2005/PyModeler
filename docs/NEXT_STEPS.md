# Next Steps

Last updated after adding actual moderngl drawing of toolpath and stock overlays in the viewport.

## Just Completed
- ViewportWidget is now a QOpenGLWidget that uses moderngl to draw:
  - toolpath_segments_3d as cyan line strips
  - stock_boxes as amber wireframe boxes
- Headless-safe API preserved (data storage, dimension labels, projection, picking helpers)
- MainWindow now uses ViewportWidget as the central widget and passes it to toolpath preview
- New tests cover the GL entry points and headless overlay path

## Immediate Next Priorities
1. **Lead-in arcs for sketch profiles** – improve generate_sketch_profile_gcode lead-in/out to true arcs.
2. **Geometry kernel decision** – document options (CadQuery, OpenCASCADE via pythonocc, pure mesh) before true flange / solid Booleans.
3. **Robust edge / face picking** – Phase 3 item still open (pure helpers exist; wire into viewport mouse).
4. **Camera orbit / pan / zoom** polish on the new moderngl viewport.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
