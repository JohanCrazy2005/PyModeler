# Next Steps

Last updated after polishing expression UX with inline unit-conversion feedback and expanded function docs in the PropertyPanel.

## Just Completed
- Exposed public `expand_unit_suffixes` helper in ParameterStore
- PropertyPanel live expression feedback now shows unit-conversion note (base mm/deg) and shortened expanded expression when suffixes are present
- Expanded function argument hints (floor/ceil/round/exp/log/hypot/pow/sin_rad/... + constants)
- Added unit-feedback unit test (test_property_panel_expression_unit_feedback)
- Existing parameter and property-panel tests remain green; main stays runnable

## Immediate Next Priorities
1. Optional: richer strategy implementations (spiral, archimedean, morph) that match the full test suite expectations for continuous paths and limited rapids.
2. Optional: allow Contour Flange to start from a closed face loop and auto-open at a user-chosen edge / break point.
3. Optional: persist open non-modal dialogs across feature selection changes or offer a "pin" option.
4. Optional: improve STEP writer (analytic edges, better topology) once a geometry kernel is present.
5. Optional: expose swept solid or flat plate in UI preview when CadQuery available.
6. Optional: further expression polish (hover docs, unit preference display, error highlighting).

## Constraints Reminder
- Never break main.
- Validate all major data against schemas/.
- Prefer small, tested increments.
- Update this file and CHECKLIST after every push.
