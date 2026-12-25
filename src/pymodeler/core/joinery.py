"""Joinery / construction rules library (Mozaik-inspired manufacturing helper).

A JoineryRule describes a preferred joint style (dowel, dado, confirmat, etc.)
with thickness ranges, fastener sizes and material preferences.
JoineryRules is a schema-validated store that can suggest rules for a given
material category / thickness.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from jsonschema import Draft202012Validator

_SCHEMA_DIR = Path(__file__).resolve().parents[3] / "schemas"
_JOINERY_SCHEMA_PATH = _SCHEMA_DIR / "joinery.schema.json"

with open(_JOINERY_SCHEMA_PATH, encoding="utf-8") as f:
    JOINERY_SCHEMA = json.load(f)

_JOINERY_VALIDATOR = Draft202012Validator(JOINERY_SCHEMA)


class JoineryValidationError(ValueError):
    """Raised when joinery data fails schema validation."""


def validate_joinery_data(data: dict) -> None:
    """Validate a dict against the JoineryRules JSON Schema."""
    errors = sorted(_JOINERY_VALIDATOR.iter_errors(data), key=lambda e: e.path)
    if errors:
        messages = [f"{list(e.path)}: {e.message}" for e in errors]
        raise JoineryValidationError(
            "Joinery schema validation failed:\n" + "\n".join(messages)
        )


def _new_id(prefix: str = "join") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def _normalize_rule(entry: dict) -> dict:
    """Ensure required defaults and id are present for a single rule dict."""
    r = dict(entry)
    if "id" not in r or not r["id"]:
        r["id"] = _new_id()
    r.setdefault("description", "")
    r.setdefault("preferred_materials", ["wood"])
    r.setdefault("requires_machining", True)
    r.setdefault("strength_rating", 3)
    # Explicit nulls are allowed; leave thickness / fastener fields as-is
    return r


def create_default_joinery_rules() -> "JoineryRules":
    """Return a store populated with a practical starter set of panel/furniture rules."""
    defaults = [
        {
            "name": "18mm Dowel Joint",
            "joint_type": "dowel",
            "description": "Standard 8 mm dowels for 18 mm sheet goods",
            "preferred_materials": ["wood", "composite"],
            "min_thickness": 15.0,
            "max_thickness": 22.0,
            "fastener_diameter": 8.0,
            "fastener_length": 30.0,
            "spacing": 64.0,
            "edge_distance": 20.0,
            "requires_machining": True,
            "strength_rating": 4,
        },
        {
            "name": "12mm Dowel Joint",
            "joint_type": "dowel",
            "description": "Smaller dowels for thinner panels",
            "preferred_materials": ["wood", "composite"],
            "min_thickness": 9.0,
            "max_thickness": 15.0,
            "fastener_diameter": 6.0,
            "fastener_length": 25.0,
            "spacing": 50.0,
            "edge_distance": 15.0,
            "requires_machining": True,
            "strength_rating": 3,
        },
        {
            "name": "Through Dado",
            "joint_type": "dado",
            "description": "Full-width dado for shelf / partition intersections",
            "preferred_materials": ["wood", "composite"],
            "min_thickness": 12.0,
            "max_thickness": 30.0,
            "requires_machining": True,
            "strength_rating": 4,
        },
        {
            "name": "Rabbet Edge",
            "joint_type": "rabbet",
            "description": "Simple rabbet for back panels or box corners",
            "preferred_materials": ["wood", "composite"],
            "min_thickness": 6.0,
            "max_thickness": 25.0,
            "requires_machining": True,
            "strength_rating": 2,
        },
        {
            "name": "Confirmat Screw",
            "joint_type": "confirmat",
            "description": "Confirmat (Euro screw) for particleboard / MDF cabinets",
            "preferred_materials": ["composite", "wood"],
            "min_thickness": 15.0,
            "max_thickness": 25.0,
            "fastener_diameter": 7.0,
            "fastener_length": 50.0,
            "spacing": 80.0,
            "edge_distance": 25.0,
            "requires_machining": True,
            "strength_rating": 4,
        },
        {
            "name": "Cam Lock Knock-Down",
            "joint_type": "cam_lock",
            "description": "Cam + dowel knockdown for flat-pack furniture",
            "preferred_materials": ["wood", "composite"],
            "min_thickness": 15.0,
            "max_thickness": 22.0,
            "fastener_diameter": 15.0,
            "requires_machining": True,
            "strength_rating": 3,
        },
        {
            "name": "Pocket Screw",
            "joint_type": "pocket_screw",
            "description": "Kreg-style pocket screws for face frames and solid wood",
            "preferred_materials": ["wood"],
            "min_thickness": 12.0,
            "max_thickness": 40.0,
            "fastener_diameter": 4.0,
            "fastener_length": 32.0,
            "spacing": 100.0,
            "edge_distance": 20.0,
            "requires_machining": False,
            "strength_rating": 3,
        },
        {
            "name": "Biscuit Joint",
            "joint_type": "biscuit",
            "description": "No. 20 biscuits for panel alignment and light strength",
            "preferred_materials": ["wood"],
            "min_thickness": 12.0,
            "max_thickness": 30.0,
            "fastener_diameter": 4.0,
            "spacing": 100.0,
            "requires_machining": True,
            "strength_rating": 2,
        },
    ]
    return JoineryRules(name="Default Joinery Rules", rules=defaults)


class JoineryRules:
    """Schema-compliant library of joinery / construction rules."""

    def __init__(
        self,
        name: str = "Joinery Rules",
        rules: Optional[List[dict]] = None,
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
    ):
        self.id = id or _new_id("joinstore")
        self.name = name
        self.rules: List[dict] = [_normalize_rule(r) for r in (rules or [])]
        self.metadata = metadata or {}
        self.validate()

    def validate(self) -> None:
        validate_joinery_data(self.to_dict())

    def to_dict(self) -> dict:
        data: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "rules": list(self.rules),
        }
        if self.metadata:
            data["metadata"] = dict(self.metadata)
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "JoineryRules":
        validate_joinery_data(data)
        return cls(
            name=data.get("name", "Joinery Rules"),
            rules=data.get("rules"),
            metadata=data.get("metadata"),
            id=data.get("id"),
        )

    def add_rule(self, rule: dict) -> dict:
        """Add a rule (normalized + validated). Raises on duplicate name."""
        name = rule.get("name")
        if name and any(r.get("name") == name for r in self.rules):
            raise JoineryValidationError(f"Rule with name '{name}' already exists")
        normalized = _normalize_rule(rule)
        self.rules.append(normalized)
        self.validate()
        return normalized

    def update_rule(self, rule_id: str, updates: dict) -> Optional[dict]:
        """Update an existing rule by id with the given field changes.
        Validates the whole store after update. Returns the updated rule or None.
        """
        for i, r in enumerate(self.rules):
            if r.get("id") == rule_id:
                updated = dict(r)
                updated.update(updates)
                # preserve id
                updated["id"] = rule_id
                # re-normalize (ensures defaults, but won't overwrite existing)
                normalized = _normalize_rule(updated)
                # check for name conflict with others
                name = normalized.get("name")
                if name and any(other.get("name") == name and other.get("id") != rule_id for other in self.rules):
                    raise JoineryValidationError(f"Rule with name '{name}' already exists")
                self.rules[i] = normalized
                self.validate()
                return normalized
        return None

    def import_rules(
        self,
        rules: List[dict],
        overwrite: bool = False,
        skip_invalid: bool = False,
    ) -> dict:
        """Bulk-import a list of rule dicts.

        Parameters
        ----------
        rules : list of dicts
            Candidate rules (will be normalized).
        overwrite : bool
            If True, replace an existing rule with the same name.
            If False (default), skip rules whose name already exists.
        skip_invalid : bool
            If True, silently skip rules that fail individual normalization
            or would make the store invalid; otherwise raise on the first problem.

        Returns
        -------
        dict
            Summary with keys: added, updated, skipped, errors.
        """
        summary = {"added": 0, "updated": 0, "skipped": 0, "errors": []}
        if not rules:
            return summary

        # Work on a temporary copy so we can validate once at the end
        original_rules = list(self.rules)
        try:
            for raw in rules:
                try:
                    normalized = _normalize_rule(raw)
                    name = normalized.get("name")
                    if not name:
                        raise JoineryValidationError("Rule missing required 'name'")
                    existing_idx = next(
                        (i for i, r in enumerate(self.rules) if r.get("name") == name),
                        None,
                    )
                    if existing_idx is not None:
                        if overwrite:
                            # Preserve original id if the incoming rule didn't supply one
                            if "id" not in raw or not raw.get("id"):
                                normalized["id"] = self.rules[existing_idx]["id"]
                            self.rules[existing_idx] = normalized
                            summary["updated"] += 1
                        else:
                            summary["skipped"] += 1
                    else:
                        self.rules.append(normalized)
                        summary["added"] += 1
                except Exception as exc:
                    if skip_invalid:
                        summary["errors"].append(str(exc))
                        summary["skipped"] += 1
                        continue
                    raise
            # Single validation at the end
            self.validate()
        except Exception:
            # Roll back on failure when not skipping
            self.rules = original_rules
            raise
        return summary

    def export_rules_list(self) -> List[dict]:
        """Return the current rules as a plain list of dicts suitable for bulk import.

        Each dict is a copy of the stored rule (including id). This format is the
        exact input expected by import_rules, enabling round-trip export/import.
        """
        return [dict(r) for r in self.rules]

    def duplicate_rule(self, rule_id: str) -> Optional[dict]:

        """Create a copy of an existing rule with a new id and unique name.

        The copy is named \"<original> (copy)\" or \"<original> (copy N)\" if needed
        to avoid name collisions. Returns the new rule or None if source not found.
        """
        original = self.get_rule(rule_id)
        if not original:
            return None
        copy = dict(original)
        # Drop id so _normalize_rule / add_rule assigns a fresh one
        copy.pop("id", None)
        base_name = original.get("name", "Rule")
        candidate = f"{base_name} (copy)"
        n = 2
        while any(r.get("name") == candidate for r in self.rules):
            candidate = f"{base_name} (copy {n})"
            n += 1
        copy["name"] = candidate
        return self.add_rule(copy)

    def save_to_file(self, path: str | Path) -> None:

        """Write the validated rule library to a JSON file."""
        path = Path(path)
        data = self.to_dict()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    @classmethod
    def load_from_file(cls, path: str | Path) -> "JoineryRules":
        """Load and validate a rule library from a JSON file."""
        path = Path(path)
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return cls.from_dict(data)

    def remove_rule(self, rule_id: str) -> bool:
        """Remove rule by id. Returns True if removed."""
        before = len(self.rules)
        self.rules = [r for r in self.rules if r.get("id") != rule_id]
        if len(self.rules) < before:
            self.validate()
            return True
        return False

    def get_rule(self, rule_id: str) -> Optional[dict]:
        for r in self.rules:
            if r.get("id") == rule_id:
                return r
        return None

    def get_rule_by_name(self, name: str) -> Optional[dict]:
        for r in self.rules:
            if r.get("name") == name:
                return r
        return None

    def suggest(
        self,
        material_category: Optional[str] = None,
        thickness: Optional[float] = None,
        joint_type: Optional[str] = None,
        limit: int = 10,
    ) -> List[dict]:
        """Return rules that match the given filters, ordered by strength_rating desc.

        - material_category: one of wood/metal/plastic/composite/other
        - thickness: stock thickness in mm; rule must contain it in [min, max]
        - joint_type: exact match on joint_type enum
        """
        candidates: List[dict] = []
        for r in self.rules:
            if joint_type and r.get("joint_type") != joint_type:
                continue
            preferred = r.get("preferred_materials") or []
            if material_category and preferred and material_category not in preferred:
                continue
            if thickness is not None:
                min_t = r.get("min_thickness")
                max_t = r.get("max_thickness")
                if min_t is not None and thickness < min_t:
                    continue
                if max_t is not None and thickness > max_t:
                    continue
            candidates.append(r)

        candidates.sort(key=lambda x: x.get("strength_rating", 0), reverse=True)
        return candidates[:limit]

    def suggest_for_material(
        self,
        material: Optional[dict] = None,
        material_store: Optional[Any] = None,
        material_id_or_name: Optional[str] = None,
        thickness_override: Optional[float] = None,
        limit: int = 10,
    ) -> List[dict]:
        """Convenience wrapper that extracts category + thickness from a material dict
        or from a MaterialStore lookup.
        """
        category: Optional[str] = None
        thickness: Optional[float] = thickness_override

        mat = material
        if mat is None and material_store is not None and material_id_or_name:
            # Duck-type MaterialStore
            getter = getattr(material_store, "get_material", None) or getattr(
                material_store, "get", None
            )
            if callable(getter):
                mat = getter(material_id_or_name)
            if mat is None:
                # try by name
                for m in getattr(material_store, "materials", []) or []:
                    if m.get("id") == material_id_or_name or m.get("name") == material_id_or_name:
                        mat = m
                        break

        if isinstance(mat, dict):
            category = mat.get("category")
            if thickness is None:
                thickness = mat.get("thickness")

        return self.suggest(
            material_category=category,
            thickness=thickness,
            limit=limit,
        )

    def suggest_fastener_positions(
        self,
        length: float,
        rule_id: Optional[str] = None,
        rule: Optional[dict] = None,
    ) -> List[float]:
        """Return recommended fastener centre positions along an edge for a rule.

        Uses the rule's ``spacing`` and ``edge_distance`` (if present).
        ``length`` is the edge length in mm. Either ``rule_id`` or a raw
        ``rule`` dict may be supplied. Returns [] when the rule lacks usable
        spacing or the edge is too short.
        """
        r = rule
        if r is None and rule_id is not None:
            r = self.get_rule(rule_id)
        if not isinstance(r, dict):
            return []
        spacing = r.get("spacing")
        edge_dist = r.get("edge_distance")
        return compute_fastener_positions(length, spacing, edge_dist)

    def generate_hole_features(
        self,
        length: Optional[float] = None,
        start: Optional[List[float]] = None,
        direction: Optional[List[float]] = None,
        polyline: Optional[List[List[float]]] = None,
        closed: bool = False,
        rule_id: Optional[str] = None,
        rule: Optional[dict] = None,
        depth_override: Optional[float] = None,
        through_all: bool = False,
    ) -> List["HoleFeature"]:
        """Generate HoleFeature instances for fasteners along a straight edge or polyline chain.

        Uses ``suggest_fastener_positions`` / ``compute_fastener_positions``
        and the rule's ``fastener_diameter`` (falls back to 5 mm) and
        ``fastener_length`` (or ``depth_override``) for hole depth.

        When ``polyline`` (ordered list of points) is supplied with length >= 2,
        holes are placed along the path length (sum of segments). For closed
        loops pass ``closed=True`` so the closing segment is included.
        Otherwise the classic straight-edge mode (length + start + direction) is used.

        Parameters
        ----------
        length : float, optional
            Edge / path length in mm (required for straight mode; computed from polyline if omitted).
        start : list of float, optional
            Starting point of the edge [x, y, z]. Defaults to [0, 0, 0].
        direction : list of float, optional
            Direction vector of the edge (will be normalized). Defaults to [1, 0, 0].
        polyline : list of points, optional
            Ordered vertices of a multi-edge chain. Enables path-length placement.
        rule_id / rule :
            Source rule (same as suggest_fastener_positions).
        depth_override : float, optional
            Explicit hole depth in mm. Overrides fastener_length.
        through_all : bool
            If True, holes use extent='through_all'.

        Returns
        -------
        list of HoleFeature
            Empty list if no positions can be computed or diameter is invalid.
        """
        # Import here to avoid circular imports at module level
        from .features_core_b import HoleFeature

        r = rule
        if r is None and rule_id is not None:
            r = self.get_rule(rule_id)
        if not isinstance(r, dict):
            return []

        # Prefer polyline path-length placement when available
        if polyline and len(polyline) >= 2:
            return self._generate_holes_along_polyline(
                polyline, r, depth_override, through_all, closed=closed
            )

        if length is None or length <= 0:
            return []

        positions = self.suggest_fastener_positions(length, rule=r)
        if not positions:
            return []

        diameter = r.get("fastener_diameter")
        if diameter is None or diameter <= 0:
            diameter = 5.0

        if depth_override is not None and depth_override > 0:
            depth = depth_override
        else:
            depth = r.get("fastener_length") or 20.0
            if depth <= 0:
                depth = 20.0

        start_pt = list(start or [0.0, 0.0, 0.0])
        if len(start_pt) < 3:
            start_pt += [0.0] * (3 - len(start_pt))

        dir_vec = list(direction or [1.0, 0.0, 0.0])
        if len(dir_vec) < 3:
            dir_vec += [0.0] * (3 - len(dir_vec))
        # Normalize
        import math
        mag = math.sqrt(sum(c * c for c in dir_vec)) or 1.0
        dir_unit = [c / mag for c in dir_vec]

        rule_name = r.get("name", "Joinery")
        holes: List[HoleFeature] = []
        for i, pos in enumerate(positions):
            center = [
                start_pt[0] + pos * dir_unit[0],
                start_pt[1] + pos * dir_unit[1],
                start_pt[2] + pos * dir_unit[2],
            ]
            hole = HoleFeature(
                diameter=diameter,
                depth=depth,
                name=f"{rule_name} Hole {i + 1}",
                center=center,
                operation="cut",
                extent="through_all" if through_all else "blind",
            )
            holes.append(hole)
        return holes

    def _generate_holes_along_polyline(
        self,
        polyline: List[List[float]],
        rule: dict,
        depth_override: Optional[float],
        through_all: bool,
        closed: bool = False,
    ) -> List["HoleFeature"]:
        """Place holes along an ordered polyline using cumulative path length.

        When ``closed`` is True the final segment from last point back to the
        first is included in the path length and hole placement.
        """
        from .features_core_b import HoleFeature
        import math

        if len(polyline) < 2:
            return []

        # Compute segment lengths and cumulative distances
        seg_lengths = []
        cum = [0.0]
        n = len(polyline)
        segs = n if closed else n - 1
        for i in range(segs):
            a = polyline[i]
            b = polyline[(i + 1) % n]
            dx = b[0] - a[0]
            dy = b[1] - a[1]
            dz = b[2] - a[2]
            sl = math.sqrt(dx * dx + dy * dy + dz * dz)
            seg_lengths.append(sl)
            cum.append(cum[-1] + sl)
        total_len = cum[-1]
        if total_len < 1e-6:
            return []

        positions = self.suggest_fastener_positions(total_len, rule=rule)
        if not positions:
            return []

        diameter = rule.get("fastener_diameter")
        if diameter is None or diameter <= 0:
            diameter = 5.0

        if depth_override is not None and depth_override > 0:
            depth = depth_override
        else:
            depth = rule.get("fastener_length") or 20.0
            if depth <= 0:
                depth = 20.0

        rule_name = rule.get("name", "Joinery")
        holes: List[HoleFeature] = []
        for i, pos in enumerate(positions):
            # Find the segment that contains this cumulative distance
            seg_idx = 0
            while seg_idx < len(seg_lengths) - 1 and cum[seg_idx + 1] < pos - 1e-9:
                seg_idx += 1
            a = polyline[seg_idx]
            b = polyline[(seg_idx + 1) % n]
            sl = seg_lengths[seg_idx]
            if sl < 1e-9:
                t = 0.0
            else:
                t = (pos - cum[seg_idx]) / sl
                t = max(0.0, min(1.0, t))
            center = [
                a[0] + t * (b[0] - a[0]),
                a[1] + t * (b[1] - a[1]),
                a[2] + t * (b[2] - a[2]),
            ]
            hole = HoleFeature(
                diameter=diameter,
                depth=depth,
                name=f"{rule_name} Hole {i + 1}",
                center=center,
                operation="cut",
                extent="through_all" if through_all else "blind",
            )
            holes.append(hole)
        return holes


def compute_fastener_positions(
    length: float,
    spacing: Optional[float] = None,
    edge_distance: Optional[float] = None,
) -> List[float]:
    """Return ordered fastener centre positions along an edge of the given length.

    Positions are measured from the start of the edge (0).
    Starts at ``edge_distance`` (default 0) and steps by ``spacing`` until the
    last position that still respects the trailing edge distance.

    Returns an empty list if spacing is missing/non-positive or the usable
    length is too short for even one fastener.
    """
    if spacing is None or spacing <= 0:
        return []
    start = float(edge_distance or 0.0)
    end_margin = float(edge_distance or 0.0)
    if length <= start + end_margin + 1e-6:
        return []
    positions: List[float] = []
    pos = start
    limit = length - end_margin
    # Guard against infinite loop on tiny spacing
    max_steps = int(length / max(spacing, 1e-6)) + 2
    steps = 0
    while pos <= limit + 1e-6 and steps < max_steps:
        positions.append(round(pos, 6))  # tidy floating point
        pos += spacing
        steps += 1
    return positions


def place_holes_into_parts(holes, obj, part) -> int:
    """Transform world-space hole centers (and directions) to the object's local space and add
    the HoleFeatures to the given Part's feature history.

    Direction vectors are transformed by the inverse linear part of the SceneObject transform
    so that non-axis-aligned holes remain correctly oriented after placement into a rotated Part.

    Returns the number of holes successfully added.
    """
    import numpy as np

    if not holes or part is None:
        return 0
    added = 0
    for hole in holes:
        if getattr(hole, "center", None) is not None:
            world_center = np.asarray(hole.center, dtype=float)
            local_center = obj.transform.inverse_transform_points(world_center)
            hole.center = [float(v) for v in local_center.ravel()]
        if getattr(hole, "direction", None) is not None:
            world_dir = np.asarray(hole.direction, dtype=float)
            local_dir = obj.transform.inverse_transform_vectors(world_dir)
            # Keep a reasonable magnitude; normalize if near-zero after transform
            nrm = float(np.linalg.norm(local_dir))
            if nrm > 1e-8:
                local_dir = local_dir / nrm * np.linalg.norm(world_dir)
            hole.direction = [float(v) for v in local_dir.ravel()]
        part.feature_history.add_hole(hole)
        added += 1
    return added


def estimate_thickness_from_mesh(mesh) -> float:
    """Estimate panel/sheet thickness from a mesh's axis-aligned bounding box.

    Returns the smallest dimension of the AABB (in mm, the project base unit).
    Useful for auto-suggesting joinery rules from a selected body.
    Returns 0.0 if the mesh has no vertices or is degenerate.
    """
    if mesh is None or not getattr(mesh, "vertices", None):
        return 0.0
    try:
        import numpy as np
        verts = np.asarray(mesh.vertices, dtype=float)
        if verts.size == 0 or verts.ndim != 2 or verts.shape[1] < 3:
            return 0.0
        mins = verts.min(axis=0)
        maxs = verts.max(axis=0)
        dims = maxs - mins
        return float(min(dims))
    except Exception:
        return 0.0


def estimate_thickness_from_faces(mesh, face_indices) -> float:
    """Estimate thickness from the AABB of vertices belonging to the given faces.

    If the selection yields a near-zero thickness (e.g. a single planar face)
    or is empty, falls back to the whole-mesh AABB estimate.
    Returns 0.0 on invalid input.
    """
    if mesh is None or not getattr(mesh, "faces", None) or not face_indices:
        return estimate_thickness_from_mesh(mesh)
    try:
        import numpy as np
        verts = np.asarray(mesh.vertices, dtype=float)
        selected = set()
        for fi in face_indices:
            if 0 <= fi < len(mesh.faces):
                selected.update(mesh.faces[fi])
        if not selected:
            return estimate_thickness_from_mesh(mesh)
        sel_verts = verts[list(selected)]
        if sel_verts.size == 0:
            return estimate_thickness_from_mesh(mesh)
        mins = sel_verts.min(axis=0)
        maxs = sel_verts.max(axis=0)
        dims = maxs - mins
        thickness = float(min(dims))
        # Single planar face (or near-degenerate) → fall back to whole mesh
        if thickness < 1e-4:
            return estimate_thickness_from_mesh(mesh)
        return thickness
    except Exception:
        return estimate_thickness_from_mesh(mesh)


def estimate_edge_length(mesh, edge_indices) -> float:
    """Sum the lengths of the given unique edges on a mesh (in mm).

    edge_indices are pairs of vertex indices or integer edge ids depending on mesh.
    For simplicity, accepts list of (i, j) pairs or list of indices into a precomputed edge list.
    Returns 0.0 on invalid input.
    """
    if mesh is None or not getattr(mesh, "vertices", None) or not edge_indices:
        return 0.0
    try:
        import numpy as np
        verts = np.asarray(mesh.vertices, dtype=float)
        total = 0.0
        for e in edge_indices:
            if isinstance(e, (list, tuple)) and len(e) >= 2:
                i, j = int(e[0]), int(e[1])
                if 0 <= i < len(verts) and 0 <= j < len(verts):
                    total += float(np.linalg.norm(verts[j] - verts[i]))
        return total
    except Exception:
        return 0.0


def infer_material_category(
    part=None,
    scene_object=None,
    material_store=None,
) -> Optional[str]:
    """Best-effort material category from a Part, SceneObject, or MaterialStore.

    Checks (in order):
    - part.material if dict with "category"
    - part.material if string (id or name) looked up in material_store
    - scene_object.metadata["material"] (dict or id)
    - scene_object.metadata["material_category"]
    Returns the category string or None.
    """
    candidates = []
    if part is not None:
        mat = getattr(part, "material", None)
        if isinstance(mat, dict):
            candidates.append(mat.get("category"))
        elif isinstance(mat, str) and material_store is not None:
            looked = getattr(material_store, "get", lambda x: None)(mat)
            if isinstance(looked, dict):
                candidates.append(looked.get("category"))
    if scene_object is not None:
        meta = getattr(scene_object, "metadata", None) or {}
        if isinstance(meta, dict):
            mat = meta.get("material")
            if isinstance(mat, dict):
                candidates.append(mat.get("category"))
            elif isinstance(mat, str) and material_store is not None:
                looked = getattr(material_store, "get", lambda x: None)(mat)
                if isinstance(looked, dict):
                    candidates.append(looked.get("category"))
            cat = meta.get("material_category")
            if cat:
                candidates.append(cat)
    for c in candidates:
        if c and isinstance(c, str):
            return c
    return None


def infer_joinery_context(
    mesh=None,
    face_indices=None,
    edge_indices=None,
    part=None,
    scene_object=None,
    material_store=None,
) -> dict:
    """Return a context dict useful for joinery auto-suggest.

    Keys: thickness, edge_length, material_category, source.
    """
    thickness = estimate_thickness_from_faces(mesh, face_indices)
    if thickness <= 0 and mesh is not None:
        thickness = estimate_thickness_from_mesh(mesh)
    edge_length = estimate_edge_length(mesh, edge_indices) if edge_indices else 0.0
    material_category = infer_material_category(part, scene_object, material_store)
    source = "faces" if face_indices else ("edges" if edge_indices else "body")
    return {
        "thickness": thickness,
        "edge_length": edge_length,
        "material_category": material_category,
        "source": source,
    }
