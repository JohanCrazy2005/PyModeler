# Immediate Next Steps

Updated after residual mesh overlay UI exposure.

## Highest priority
1. True residual volume analysis against an explicit stock model (beyond corner prisms).
2. More robust parametric transform (non-uniform scale, constraint re-solve after scale).

## After that
- Optional trueform Boolean engine preference when packaging is stable.
- Viewport residual mesh rendering polish (semi-transparent overlay material).

## Notes
- Optional manifold3d Boolean kernel is already integrated (preferred when installed via trimesh.boolean); status reporter and tests exist. Marked complete.
- Residual overlay UI: Manufacturing → “Show Residual Overlay…” computes pure-Python four-corner prism mesh, adds it as a schema-validated SceneObject, and sets viewport stock overlays for the four residual regions.
- All major data still validated against JSON schemas in schemas/.
