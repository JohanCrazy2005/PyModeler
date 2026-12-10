# PyModeler Plan

High-level roadmap. Details live in CHECKLIST and NEXT_STEPS.

## Guiding principles
- Schema-first data models under schemas/
- Small, tested increments; never break main
- PyQt6 UI, cross-platform pure Python where possible
- Research notes under docs/research/ before large features

## Current focus
Phase 4 CAM polish and sheet-metal manufacturing helpers; keep parametric core stable.

## Near-term sequence
1. Keep helical entry and lead-arc UI polished; ensure ToolpathJob stays schema-validatable and tests green.
2. B-Rep sheet-metal unfold (optional CadQuery) after the mesh-core contour flange.
3. Continue research-first for any new major feature area.
4. Helical entry landed on ToolpathJob and is exposed in ToolpathPreviewDialog; further expression polish or contour flange face-loop selection next.

- 2026-12-10: Helical entry fully restored and exposed in ToolpathPreviewDialog (checkbox + radius/pitch + G02/G03).
