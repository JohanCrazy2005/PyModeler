# Next Steps

Last updated after adding explicit SI_UNIT / geometric context to the faceted STEP writer.

## Just Completed
- STEP exporter now emits explicit millimeter units:
  - `(LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.))`
  - angle / solid-angle units
  - UNCERTAINTY_MEASURE_WITH_UNIT
  - GEOMETRIC_REPRESENTATION_CONTEXT with GLOBAL_UNIT_ASSIGNED_CONTEXT
- ADVANCED_BREP_SHAPE_REPRESENTATION now references the geometric context instead of the bare application context.
- FILE_DESCRIPTION units note retained.
- Tests assert presence of SI_UNIT and GEOMETRIC_REPRESENTATION_CONTEXT.
- Main branch stays runnable.

## Immediate Next Priorities
1. Optional: improve STEP writer (analytic edges, better topology, true B-Rep) once a geometry kernel is present.
2. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
3. Optional: richer from-part toolpath options (strategy defaults from material, multi-profile stock, adaptive facing).
4. Optional: richer shop drawings (true section views, hidden-line removal, assembly views).
5. Optional: further joinery polish (bulk import, rule templates, etc.).
6. Optional: further unit polish (tooltips, remaining labels).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
