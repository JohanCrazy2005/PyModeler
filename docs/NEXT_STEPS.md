# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (next run)
- [x] Basic rest-machining residual calculation (finish only leftover stock from prior tool).  # done 2026-12-06
- [x] CAM polish: flexible MultiSetupProgram (2- or 3-tuples), M06 Tn tool changes, create_rough_finish_pair with rest_machining on finish, dedicated rest residual tests.  # done 2026-12-06
- [x] Additional stock visualization options (dimension labels in 3D as offset leader lines + ticks, multi-body stock via add/set_stock_overlays).  # done 2026-12-06
- [x] Rest-machining residual-only toolpath generation (skip full pocket; emit small square clearing paths for the four corner residual regions when rest_machining is enabled).  # done 2026-12-06
- [x] Optional trueform Boolean engine preference (tried before manifold3d when installed).  # done 2026-12-06
- [x] Text labels on 3D stock dimensions (lightweight label data generated for width/height/depth; ready for overlay).  # done 2026-12-07
- [x] Richer rest-machining residual mesh (pure-Python corner prism Mesh + optional Boolean path).  # done 2026-12-07
- [x] Wire stock dimension labels into actual 3D viewport paint (QPainter overlay via paintEvent + approximate world-to-screen projection).  # done 2026-12-07
- [x] Non-rectangular residual mesh via full stock Boolean (profile offset + swept volume).  # done 2026-12-07
- [x] Sheet-metal relief notches on branched flat patterns (optional rectangular relief_width/depth at each bend start).  # done 2026-12-07
- [x] Additional sheet-metal corner relief types (round, tear, none, square) on branched flat patterns.  # done 2026-12-07
- [x] Multi-part residual visualization overlays in 3D viewport (set_residual_overlays from rest regions + QPainter magenta top-face polygons).  # done 2026-12-07

## Next priorities
1. Optional trueform packaging / status polish if needed.
2. Improve camera projection accuracy or add full OpenGL viewport text when practical.
3. Multi-part CAM jobs or additional sheet-metal corner polish (obround refinement, UI selection).
4. Richer residual mesh simulation overlays (wireframe edges or volume preview of residual prisms).

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
