# Next Steps for PyModeler

Living document. Highest-value concrete tasks first.

## Immediate (next run)
- [x] Basic rest-machining residual calculation (finish only leftover stock from prior tool).  # done 2026-12-06
- [x] CAM polish: flexible MultiSetupProgram (2- or 3-tuples), M06 Tn tool changes, create_rough_finish_pair with rest_machining on finish, dedicated rest residual tests.  # done 2026-12-06
- [x] Additional stock visualization options (dimension labels in 3D as offset leader lines + ticks, multi-body stock via add/set_stock_overlays).  # done 2026-12-06
- [x] Rest-machining residual-only toolpath generation (skip full pocket; emit small square clearing paths for the four corner residual regions when rest_machining is enabled).  # done 2026-12-06
- [x] Optional trueform Boolean engine preference (tried before manifold3d when installed).  # done 2026-12-06
- [x] Text labels on 3D stock dimensions (lightweight label data generated for width/height/depth; ready for overlay).  # done 2026-12-07
- [ ] Richer rest-machining (stock simulation / residual mesh for non-rectangular geometry).

## Next priorities
1. Richer rest-machining (stock simulation / residual mesh for non-rectangular geometry).
2. Wire stock dimension labels into actual 3D viewport paint (QPainter overlay or GL text when practical).
3. Further CAM polish or sheet-metal relief/notch improvements.
4. Optional trueform packaging / status polish if needed.

## Process reminder
- Research → research note → schema → implementation → tests → update CHECKLIST / PLAN / NEXT_STEPS → commit.
- Keep main green; small complete increments.
- Validate all data against JSON schemas.
