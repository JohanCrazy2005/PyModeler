# Next Steps

Last updated after polishing camera orbit / pan / zoom on the viewport.

## Just Completed
- Camera class now has orbit(daz, delv), pan(dx, dy), zoom(delta), and get_eye()
- Elevation clamped to [-89, 89], distance clamped to [1, 10000]
- ViewportWidget mouse handling:
  - Left button: existing entity picking / box select (unchanged)
  - Right button drag: orbit
  - Middle button drag: pan
  - Mouse wheel: zoom
- Pure Camera methods are headless-testable
- New tests in tests/test_viewport_camera.py cover orbit clamps, pan, zoom clamps, get_eye
- Existing picking and overlay tests remain green
- No schema changes required

## Immediate Next Priorities
1. Transform gizmos that respect parametric intent (Phase 3).
2. Sketch-on-plane workflow polish.
3. Optional: support IJK format for the lead arcs themselves and variable sweep angles.
4. Geometry-kernel status reporter in UI (research already done).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
