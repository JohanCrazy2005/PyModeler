# Joinery Rules Research (Mozaik-inspired)

**Sources**: Mozaik Software product pages and support guides (construction methods, joinery rules), general cabinetmaking references (dados, dowels, confirmat screws).

**Date**: 2026-12-13

## Key Findings

Mozaik and similar design-to-manufacture tools let users define or select construction methods that automatically influence part geometry and machining:

- Dados / grooves for shelves
- Dowels with configurable diameter, depth, spacing, edge offset
- Knock-down fasteners (confirmat screws, etc.)
- Mortise-and-tenon, rabbets, biscuits

Rules are often material-aware (wood vs. composite vs. metal) and can switch the underlying machining operations.

## Implementation Plan for PyModeler

1. Schema-driven JoineryRuleStore (done).
2. Default library with common rules (done).
3. Material-category matching suggestion helper (done, stub).
4. Future: geometric edge detection + automatic feature placement on Parts.
5. Future: UI list / dialog to browse and apply rules to selected parts.

This keeps manufacturing helpers incremental and schema-validated.
