# Next Steps

Last updated after wiring ToolpathPreviewDialog and adding G-code export stubs.

## Just Completed
- Restored complete ToolpathPreviewWidget + ToolpathPreviewDialog:
  - Strategy combo, feed / stepover / depth-of-cut / adaptive controls
  - Live regeneration of G-code on any parameter change
  - 2D path preview using parse_gcode_paths
  - Optional push to ViewportWidget 3D overlay + clear
  - Export G-code button
- Minimal ViewportWidget that stores toolpath_segments_3d and stock_box
  (satisfies overlay tests; full moderngl rendering still deferred)
- G-code export helpers (src/pymodeler/io/gcode.py) with generic / LinuxCNC / GRBL post stubs
- Tests for preview (parser always runs; UI skipped headless) and export pass

## Immediate Next Priorities
1. **Viewport 3D rendering** – replace the overlay stub with actual moderngl drawing of toolpath_segments_3d and stock_box.
2. **Lead-in arcs for sketch profiles** – improve generate_sketch_profile_gcode lead-in/out to true arcs.
3. **Geometry kernel decision** – document options (CadQuery, OpenCASCADE via pythonocc, pure mesh) before true flange / solid Booleans.
4. **Robust edge / face picking** – Phase 3 item still open.

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
