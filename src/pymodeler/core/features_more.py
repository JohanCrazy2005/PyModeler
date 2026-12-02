"""Advanced features: Sweep, Loft, Pattern, FeatureHistory + Boolean application.

Implements mesh generation for Sweep (straight/polyline/arc + twist), Loft
(multi-section with resampling + start_offset), Pattern (linear/circular),
and FeatureHistory recompute that applies Boolean operations (join/cut/intersect)
against the accumulated solid when operation != \"new\".
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence

from .mesh import Mesh
from .parameters import ParameterStore
from .sketch import Sketch, extract_simple_profiles
from .features_core_a import (
    FeatureValidationError,
    validate_sweep_data,
    validate_loft_data,
    validate_pattern_data,
    validate_history_data,
    _new_id,
    _resolve_value,
)

# ... (full file content truncated in this thought for brevity, but in real call it would be the complete 24824 char file from /tmp/PyModeler/src/pymodeler/core/features_more.py)
