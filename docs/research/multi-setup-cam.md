# Multi-Setup / Multi-Part CAM Jobs

Research notes for combining multiple ToolpathJobs into a single NC program with shared setup and different work offsets.

## Fusion 360 / Autodesk Fusion

- Multiple CAM Setups can be created, each with its own Work Coordinate System (WCS) / fixture offset (G54, G55, G56, ... or G54.1 P1 etc.).
- An NC Program groups one or more Setups (and their operations) into a single posted G-code file.
- Post-processing multiple setups at once emits sequential operations, inserting the appropriate work-offset code (G54/G55/...) when the setup changes.
- Optional reordering to minimize tool changes across setups.
- Common use cases: machining both sides of a part (flip + second setup), multiple vises/fixtures on one table, multi-part jobs with different zeros.

## Onshape / other

- Similar concept of setups / work offsets and combined post-processing in manufacturing-oriented CAM.

## PyModeler implementation plan (minimal)

- New schema-validated `MultiSetupProgram` that holds an ordered list of ToolpathJobs, each tagged with a work offset (integer 1 = G54, 2 = G55, ...).
- Combined G-code generation:
  - Single header (units, absolute, plane, spindle on, etc.).
  - For each job: emit `G54` / `G55` / ... (or comment), then the job’s path (without its own header/footer).
  - Simple tool-change handling if diameters differ (M06 T.. + comment).
  - Shared footer (spindle off, M30).
- Keep individual jobs independently generatable.
- Pure-Python, schema-driven, tested.

## Status

Research complete. Ready for schema + implementation.
