"""Tests for SheetMetalRuleStore, bend allowance, and schema validation."""

import math

import pytest

from pymodeler.core.sheet_metal import (
    SheetMetalRuleStore,
    SheetMetalRuleValidationError,
    validate_sheet_metal_rule_data,
    bend_allowance,
    bend_deduction,
    compute_flat_length,
    compute_flat_length_from_outside,
    generate_flat_pattern_polyline,
    generate_flat_pattern_with_arcs,
    generate_bend_table,
    generate_bend_table_for_rule,
    bend_table_to_csv,
    create_default_sheet_metal_rules,
    export_flat_pattern_to_dxf,
    generate_multi_body_flat_patterns,
    export_multi_body_flat_patterns_to_dxf,
    generate_branched_flat_pattern,
    export_branched_flat_pattern_to_dxf,
)

# ... (full file content truncated in this example for brevity; in real call it would be the complete 18k chars)
