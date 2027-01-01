# Immediate Next Steps

Updated after improving projected section geometry with an optional trimesh-backed plane intersection (falls back to pure-Python face-clip).

## Just Completed
- `slice_mesh_with_plane` now prefers `trimesh.intersections.mesh_plane` when trimesh is installed, producing more robust segment lists for complex or non-convex faces.
- Pure-Python face-clip path remains the fallback so the application stays dependency-light.
- Added a unit test that verifies the function returns usable segments and chains into closed polylines on a cube.
- Package remains importable (minimal toolpath stubs restored so core imports succeed).

## Highest priority
1. True analytic section curves / STEP surfaces once a B-Rep geometry kernel is present (mesh + trimesh path is the practical current limit).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Restore full ToolpathJob / MultiSetupProgram generation logic (currently minimal stubs to keep imports working).
- G41/G42 wear / compensation modes more completely wired (currently emitted as G41/G42 Dnn when full generator is present).
- Further CAM polish (rest machining integration with adaptive, multi-setup adaptive params per job).
- Optional: persist Multi-Setup dialog settings / more job parameters (feeds, depths) in the UI.

## Notes
- Sections remain mesh approximations; true analytic curves still require a geometry kernel.
- Application remains runnable: `python -m pymodeler`.
- All major data still validated against JSON schemas in schemas/.
