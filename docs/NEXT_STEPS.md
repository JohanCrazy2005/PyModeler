# Immediate Next Steps

Updated after enhancing MultiSetupDialog with operation type, tool number, rest-machining flag, and clear-jobs control.

## Just Completed
- Enhanced MultiSetupDialog: operation (pocket/contour), tool number spin, rest-machining checkbox, Clear jobs button, richer job list (shows op/T#/rest).
- Sample jobs now pass tool_number, rest_machining, and previous_tool_diameter into ToolpathJob.
- List display and G-code generation remain schema-validated.

## Highest priority
1. True projected section geometry once a geometry kernel is present (current slice + chaining + optional hatch remains a mesh face-clip approximation only).
2. Optional: real G1/G2 end conditions for Loft once a surface kernel is available.

## After that
- Further STEP polish (true analytic surfaces once a geometry kernel is present).
- Additional manufacturing polish (toolpath improvements, multi-setup refinements beyond the dialog).

## Notes
- CAM generation remains a 2.5D rectangular stub (schema-validated).
- All major data still validated against JSON schemas in schemas/.
- Qt tests skip cleanly when system EGL libs are absent.
- Shop-drawing sections support optional hatching of closed loops (ANSI31 on SECTION_HATCH).
- Multi-setup dialog now supports operation type, tool number, rest machining, clear, work offsets, coolant, and G-code preview.
- Application remains runnable: `python -m pymodeler` (or via run_app).
