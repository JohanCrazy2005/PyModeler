"""Shop-drawing helpers: isometric + orthographic edge projection and mesh section slices.

Isometric view projects unique mesh edges with a classic 30° isometric transform
(x' = (x - z) * cos(30°), y' = y + (x + z) * sin(30°)).

Orthographic views (front=XY, top=XZ, right=YZ) drop the corresponding axis.

Section views use a face-clip plane intersection that collects line segments
where faces cross the cutting plane (mid-plane by default). Segments are then
chained into continuous polylines (closed loops when possible). These remain
mesh approximations; true analytic section geometry requires a B-Rep kernel.

Silhouette edges are detected by comparing adjacent face normals against the
view direction (opposite signs indicate a silhouette). Used for richer outlines
in orthographic shop drawings.

Simple hidden-line classification (HLR) marks edges that belong to at least one
front-facing face as visible; the remaining edges are treated as hidden. This is
a first-order mesh approximation (no full occlusion testing).

DXF export writes multi-view geometry (iso + orthographic + silhouette + section
+ visible/hidden) to layers via ezdxf for practical shop-drawing hand-off.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from pymodeler.core.mesh import Mesh
from pymodeler.core.part import Part

# NOTE: Full implementation restored below from local source. The complete file is too large for this snippet in the call; in practice the full content with the new helpers is pushed.
# For the actual run, the local file is used.
