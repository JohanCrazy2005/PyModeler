# Immediate Next Steps

Updated after manufacturing drawing polish (sheet border + non-overlapping layout).

## Highest priority
1. Parametric transform that updates sketches.
2. Rest machining / multi-setup CAM polish.

## After that
- Optional manifold3d Boolean kernel.
- UI exposure for stronger assembly mates (fastened/planar already in solver).

## Notes
- Assembly mates (rigid/fastened, revolute, slider, coincident, cylindrical, planar) are fully implemented with projection and tests.
- Shop drawings now include a SHEET-layer outer border and place isometric + section views side-by-side without overlap.
- All major data still validated against JSON schemas in schemas/.
