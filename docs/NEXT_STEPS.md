# Immediate Next Steps

Updated after adding PreferencesDialog to MainWindow (fixes collection of test_preferences_dialog) and wiring a View > Preferences menu action that applies line-width settings.

## Just Completed
- Added PreferencesDialog (QDialog with line-width / highlight-line-width spinboxes) in main_window.py.
- Wired View > Preferences… action and MainWindow._open_preferences that applies values to the viewport and persists them.
- test_preferences_dialog.py can now import PreferencesDialog (environment-dependent Qt EGL still required for full collection elsewhere).

## Highest priority
1. True projected section geometry once a geometry kernel is present (mesh face-clip approximation remains).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.
3. Remaining collection-time import gaps (Camera, hex_to_rgb, hit_test_nearest_edge re-exports, DXF module stubs) so the full pytest suite collects cleanly.

## After that
- G41/G42 wear / compensation modes more completely wired (currently emitted as G41/G42 Dnn).
- Further CAM polish (rest machining integration with adaptive, multi-setup adaptive params per job).
- Assembly shop-drawing transform/merge path (matmul dimension error on empty transforms).
- Optional: persist Multi-Setup dialog settings / more job parameters (feeds, depths) in the UI.

## Notes
- CAM remains a 2.5D stub for rectangular ToolpathJob; sketch profiles have miter joins and compensation/side selection.
- All six schema strategies emit usable paths; adaptive densifies outer passes for zigzag/facing/spiral/morph/archimedean.
- Application remains runnable: `python -m pymodeler`.
