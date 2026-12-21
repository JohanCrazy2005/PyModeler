# Immediate Next Steps

Updated after wiring parametric transform intent into the viewport gizmo.

## Highest priority
1. Rest machining / multi-setup CAM polish.
2. Optional manifold3d Boolean kernel.

## After that
- UI exposure for stronger assembly mates (fastened/planar already in solver).
- More robust parametric transform (non-uniform scale, constraint re-solve after scale).

## Notes
- Parametric transform helpers (translation/scale/rotation) now update sketches when a SceneObject carries ``metadata["parametric_part"]``.
- Viewport gizmo drag calls ``_apply_gizmo_drag`` which prefers the parametric path.
- All major data still validated against JSON schemas in schemas/.
