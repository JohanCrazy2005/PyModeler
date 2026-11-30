"""Simple Assembly: container for Part instances with transforms and basic mates.

Validated against schemas/assembly.schema.json.
Supports:
- rigid / fastened: full 6-DOF lock via 4x4 matrix composition
- revolute: 1 rotational DOF around a mate-frame axis
- slider: 1 translational DOF along a mate-frame axis
- coincident: align origins (location) of free instance to grounded (+ optional offset)
- cylindrical: 2 DOF – translation + rotation about mate-frame axis (Tz + Rz)
- planar: 3 DOF – Tx + Ty + Rz in mate frame (axis is the plane normal)
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
from jsonschema import Draft202012Validator

from .part import Part
from .scene import Transform

_SCHEMA_DIR = Path(__file__).resolve().parents[3] / "schemas"
_ASSEMBLY_SCHEMA_PATH = _SCHEMA_DIR / "assembly.schema.json"

with open(_ASSEMBLY_SCHEMA_PATH, encoding="utf-8") as f:
    ASSEMBLY_SCHEMA = json.load(f)

_ASSEMBLY_VALIDATOR = Draft202012Validator(ASSEMBLY_SCHEMA)

_AXIS_INDEX = {"x": 0, "y": 1, "z": 2}


class AssemblyValidationError(ValueError):
    """Raised when Assembly data fails schema validation."""


def validate_assembly_data(data: dict) -> None:
    errors = sorted(_ASSEMBLY_VALIDATOR.iter_errors(data), key=lambda e: e.path)
    if errors:
        messages = [f"{list(e.path)}: {e.message}" for e in errors]
        raise AssemblyValidationError(
            "Assembly schema validation failed:\n" + "\n".join(messages)
        )


def _new_id(prefix: str = "asm") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def _matrix_to_transform(mat: np.ndarray) -> Transform:
    """Extract location and XYZ Euler rotation from a 4x4 matrix (scale assumed ~1)."""
    loc = mat[:3, 3].tolist()
    R = np.array(mat[:3, :3], dtype=float, copy=True)
    for i in range(3):
        n = np.linalg.norm(R[:, i])
        if n > 1e-8:
            R[:, i] /= n
    sy = -R[2, 0]
    cy = float(np.sqrt(max(0.0, 1.0 - sy * sy)))
    if cy > 1e-6:
        rx = float(np.arctan2(R[2, 1], R[2, 2]))
        ry = float(np.arctan2(sy, cy))
        rz = float(np.arctan2(R[1, 0], R[0, 0]))
    else:
        rx = float(np.arctan2(-R[1, 2], R[1, 1]))
        ry = float(np.arctan2(sy, cy))
        rz = 0.0
    return Transform(location=loc, rotation=[rx, ry, rz])


def _axis_unit(axis: str) -> np.ndarray:
    v = np.zeros(3, dtype=float)
    v[_AXIS_INDEX.get(axis, 2)] = 1.0
    return v


def _rotation_about_axis(axis: str, angle: float) -> np.ndarray:
    """3x3 rotation matrix for angle (radians) about local x/y/z."""
    c, s = np.cos(angle), np.sin(angle)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], dtype=float)
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], dtype=float)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], dtype=float)


def _compose_motion_matrix(axis: str, mate_type: str, value) -> np.ndarray:
    """4x4 motion relative to the zero-offset pose for the free DOF(s).

    value: float (1-DOF), sequence (multi-DOF), or None (identity).
    """
    m = np.eye(4, dtype=float)
    if value is None:
        return m

    if mate_type == "revolute":
        ang = float(value) if not isinstance(value, (list, tuple)) else float(value[0])
        m[:3, :3] = _rotation_about_axis(axis, ang)
    elif mate_type == "slider":
        dist = float(value) if not isinstance(value, (list, tuple)) else float(value[0])
        idx = _AXIS_INDEX.get(axis, 0)
        m[idx, 3] = dist
    elif mate_type == "cylindrical":
        # value = [translation, rotation] or single number treated as rotation
        if isinstance(value, (list, tuple)):
            trans = float(value[0]) if len(value) > 0 else 0.0
            rot = float(value[1]) if len(value) > 1 else 0.0
        else:
            trans = 0.0
            rot = float(value)
        idx = _AXIS_INDEX.get(axis, 2)
        m[idx, 3] = trans
        m[:3, :3] = _rotation_about_axis(axis, rot)
    elif mate_type == "planar":
        # value = [tx, ty, rz]; axis is the normal (usually z)
        if isinstance(value, (list, tuple)):
            tx = float(value[0]) if len(value) > 0 else 0.0
            ty = float(value[1]) if len(value) > 1 else 0.0
            rz = float(value[2]) if len(value) > 2 else 0.0
        else:
            tx = ty = 0.0
            rz = float(value)
        # Local axes: assume axis is z for planar (normal). tx/ty in the perpendicular plane.
        # For simplicity map: if axis=z, tx->x, ty->y; generalise lightly.
        if axis == "z":
            m[0, 3] = tx
            m[1, 3] = ty
        elif axis == "y":
            m[0, 3] = tx
            m[2, 3] = ty
        else:  # x
            m[1, 3] = tx
            m[2, 3] = ty
        m[:3, :3] = _rotation_about_axis(axis, rz)
    return m


class Instance:
    """One placement of a Part inside an Assembly."""

    def __init__(
        self,
        part_id: str,
        transform: Optional[Transform] = None,
        name: Optional[str] = None,
        grounded: bool = False,
        visible: bool = True,
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
        part: Optional[Part] = None,
    ):
        self.id = id or _new_id("inst")
        self.name = name or "Instance"
        self.part_id = part_id
        self.transform = transform or Transform()
        self.grounded = grounded
        self.visible = visible
        self.metadata = metadata or {}
        self.part = part

    def to_dict(self) -> dict:
        data: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "part_id": self.part_id,
            "transform": self.transform.to_dict(),
            "grounded": self.grounded,
            "visible": self.visible,
        }
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    @classmethod
    def from_dict(cls, data: dict, part: Optional[Part] = None) -> "Instance":
        return cls(
            part_id=data["part_id"],
            transform=Transform.from_dict(data.get("transform")),
            name=data.get("name"),
            grounded=data.get("grounded", False),
            visible=data.get("visible", True),
            metadata=data.get("metadata"),
            id=data.get("id"),
            part=part,
        )


class Mate:
    """A mate locking or constraining the relative transform of two instances.

    Types:
    - rigid / fastened: 0 DOF (full relative pose lock)
    - revolute: 1 rotational DOF around ``axis`` in the offset frame
    - slider: 1 translational DOF along ``axis`` in the offset frame
    - coincident: align origins
    - cylindrical: 2 DOF (translation + rotation about ``axis``)
    - planar: 3 DOF (Tx + Ty + rotation about normal ``axis``)

    ``value`` drives the free DOF(s):
    - single float for revolute/slider
    - sequence for multi-DOF (cylindrical: [trans, rot], planar: [tx, ty, rz])
    When ``value`` is None, the solver preserves the free component(s) projected
    from the current free-instance pose.
    """

    def __init__(
        self,
        instance_a: str,
        instance_b: str,
        type: str = "rigid",
        offset: Optional[Transform] = None,
        axis: Optional[str] = None,
        value: Optional[float] = None,
        name: Optional[str] = None,
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
    ):
        if type not in ("rigid", "fastened", "revolute", "slider", "coincident", "cylindrical", "planar"):
            raise ValueError(f"Unsupported mate type: {type}")
        if axis is not None and axis not in ("x", "y", "z"):
            raise ValueError(f"Unsupported mate axis: {axis}")
        self.id = id or _new_id("mate")
        self.name = name or f"{type.capitalize()} Mate"
        self.type = type
        self.instance_a = instance_a
        self.instance_b = instance_b
        self.offset = offset or Transform()
        if axis is None:
            if type == "slider":
                self.axis = "x"
            else:
                self.axis = "z"  # revolute, cylindrical, planar default normal
        else:
            self.axis = axis
        self.value = value
        self.metadata = metadata or {}

    def to_dict(self) -> dict:
        data: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "instance_a": self.instance_a,
            "instance_b": self.instance_b,
            "axis": self.axis,
        }
        offset_dict = self.offset.to_dict()
        if offset_dict != {
            "location": [0.0, 0.0, 0.0],
            "rotation": [0.0, 0.0, 0.0],
            "scale": [1.0, 1.0, 1.0],
        }:
            data["offset"] = offset_dict
        if self.value is not None:
            data["value"] = self.value
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Mate":
        return cls(
            instance_a=data["instance_a"],
            instance_b=data["instance_b"],
            type=data.get("type", "rigid"),
            offset=Transform.from_dict(data.get("offset")),
            axis=data.get("axis"),
            value=data.get("value"),
            name=data.get("name"),
            metadata=data.get("metadata"),
            id=data.get("id"),
        )


class Assembly:
    """Collection of Part instances with placement transforms and mates."""

    def __init__(
        self,
        name: str = "Assembly",
        instances: Optional[List[Instance]] = None,
        mates: Optional[List[Mate]] = None,
        metadata: Optional[dict] = None,
        id: Optional[str] = None,
    ):
        self.id = id or _new_id("asm")
        self.name = name
        self.instances: List[Instance] = list(instances or [])
        self.mates: List[Mate] = list(mates or [])
        self.metadata = metadata or {}

    def validate(self) -> None:
        validate_assembly_data(self.to_dict())

    def to_dict(self) -> dict:
        data: dict[str, Any] = {
            "id": self.id,
            "name": self.name,
            "instances": [i.to_dict() for i in self.instances],
            "mates": [m.to_dict() for m in self.mates],
        }
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    @classmethod
    def from_dict(cls, data: dict, parts: Optional[Dict[str, Part]] = None) -> "Assembly":
        parts = parts or {}
        instances = []
        for idata in data.get("instances", []):
            part = parts.get(idata.get("part_id"))
            instances.append(Instance.from_dict(idata, part=part))
        mates = [Mate.from_dict(m) for m in data.get("mates", [])]
        return cls(
            name=data.get("name", "Assembly"),
            instances=instances,
            mates=mates,
            metadata=data.get("metadata"),
            id=data.get("id"),
        )

    def add_instance(
        self,
        part: Part,
        transform: Optional[Transform] = None,
        name: Optional[str] = None,
        grounded: bool = False,
        visible: bool = True,
    ) -> Instance:
        inst = Instance(
            part_id=part.id,
            transform=transform or Transform(),
            name=name or part.name,
            grounded=grounded,
            visible=visible,
            part=part,
        )
        self.instances.append(inst)
        self.validate()
        return inst

    def remove_instance(self, instance_id: str) -> bool:
        before = len(self.instances)
        self.instances = [i for i in self.instances if i.id != instance_id]
        if len(self.instances) < before:
            self.validate()
            return True
        return False

    def get_instance(self, instance_id: str) -> Optional[Instance]:
        for inst in self.instances:
            if inst.id == instance_id:
                return inst
        return None

    def add_mate(
        self,
        instance_a: Instance | str,
        instance_b: Instance | str,
        type: str = "rigid",
        offset: Optional[Transform] = None,
        axis: Optional[str] = None,
        value: Optional[float] = None,
        name: Optional[str] = None,
    ) -> Mate:
        id_a = instance_a.id if isinstance(instance_a, Instance) else instance_a
        id_b = instance_b.id if isinstance(instance_b, Instance) else instance_b
        if self.get_instance(id_a) is None or self.get_instance(id_b) is None:
            raise ValueError("Both instances must exist in the assembly")
        mate = Mate(
            instance_a=id_a,
            instance_b=id_b,
            type=type,
            offset=offset,
            axis=axis,
            value=value,
            name=name,
        )
        self.mates.append(mate)
        self.validate()
        return mate

    def remove_mate(self, mate_id: str) -> bool:
        before = len(self.mates)
        self.mates = [m for m in self.mates if m.id != mate_id]
        if len(self.mates) < before:
            self.validate()
            return True
        return False

    def _project_free_value(
        self,
        mate: Mate,
        mat_grounded: np.ndarray,
        mat_free: np.ndarray,
        free_is_b: bool,
    ):
        """Project free DOF component(s) from current relative pose.

        Returns float for 1-DOF, list for multi-DOF.
        """
        mat_offset = mate.offset.matrix().astype(float)
        if free_is_b:
            mat_b0 = mat_grounded @ mat_offset
            try:
                rel = np.linalg.inv(mat_b0) @ mat_free
            except np.linalg.LinAlgError:
                return 0.0 if mate.type in ("revolute", "slider") else [0.0, 0.0]
        else:
            try:
                mat_offset_inv = np.linalg.inv(mat_offset)
            except np.linalg.LinAlgError:
                return 0.0 if mate.type in ("revolute", "slider") else [0.0, 0.0]
            mat_a0 = mat_grounded @ mat_offset_inv
            try:
                rel = np.linalg.inv(mat_a0) @ mat_free
            except np.linalg.LinAlgError:
                return 0.0 if mate.type in ("revolute", "slider") else [0.0, 0.0]

        R = rel[:3, :3]
        if mate.type == "slider":
            idx = _AXIS_INDEX.get(mate.axis, 0)
            return float(rel[idx, 3])
        if mate.type == "revolute":
            if mate.axis == "x":
                return float(np.arctan2(R[2, 1], R[1, 1]))
            if mate.axis == "y":
                return float(np.arctan2(R[0, 2], R[0, 0]))
            return float(np.arctan2(R[1, 0], R[0, 0]))
        if mate.type == "cylindrical":
            idx = _AXIS_INDEX.get(mate.axis, 2)
            trans = float(rel[idx, 3])
            if mate.axis == "x":
                rot = float(np.arctan2(R[2, 1], R[1, 1]))
            elif mate.axis == "y":
                rot = float(np.arctan2(R[0, 2], R[0, 0]))
            else:
                rot = float(np.arctan2(R[1, 0], R[0, 0]))
            return [trans, rot]
        if mate.type == "planar":
            # Extract tx, ty relative to axis normal, plus rotation about normal
            if mate.axis == "z":
                tx = float(rel[0, 3])
                ty = float(rel[1, 3])
                rz = float(np.arctan2(R[1, 0], R[0, 0]))
            elif mate.axis == "y":
                tx = float(rel[0, 3])
                ty = float(rel[2, 3])
                rz = float(np.arctan2(R[0, 2], R[0, 0]))
            else:  # x
                tx = float(rel[1, 3])
                ty = float(rel[2, 3])
                rz = float(np.arctan2(R[2, 1], R[1, 1]))
            return [tx, ty, rz]
        return 0.0

    def solve_mates(self) -> None:
        """Apply mates with rigid/fastened lock, 1-/2-/3-DOF motion, coincident origins."""
        by_id = {inst.id: inst for inst in self.instances}
        for mate in self.mates:
            if mate.type not in (
                "rigid", "fastened", "revolute", "slider", "coincident",
                "cylindrical", "planar",
            ):
                continue
            a = by_id.get(mate.instance_a)
            b = by_id.get(mate.instance_b)
            if a is None or b is None:
                continue

            if mate.type == "coincident":
                offset_loc = mate.offset.location if mate.offset else [0.0, 0.0, 0.0]
                if a.grounded and not b.grounded:
                    b.transform.location = [
                        a.transform.location[0] + offset_loc[0],
                        a.transform.location[1] + offset_loc[1],
                        a.transform.location[2] + offset_loc[2],
                    ]
                elif b.grounded and not a.grounded:
                    a.transform.location = [
                        b.transform.location[0] - offset_loc[0],
                        b.transform.location[1] - offset_loc[1],
                        b.transform.location[2] - offset_loc[2],
                    ]
                continue

            mat_offset = mate.offset.matrix().astype(float)
            free_is_b: Optional[bool] = None
            if a.grounded and not b.grounded:
                free_is_b = True
                grounded, free = a, b
            elif b.grounded and not a.grounded:
                free_is_b = False
                grounded, free = b, a
            else:
                continue

            mat_g = grounded.transform.matrix().astype(float)
            mat_f = free.transform.matrix().astype(float)

            if mate.type in ("rigid", "fastened"):
                if free_is_b:
                    mat_new = mat_g @ mat_offset
                else:
                    try:
                        mat_new = mat_g @ np.linalg.inv(mat_offset)
                    except np.linalg.LinAlgError:
                        continue
            else:
                if mate.value is not None:
                    val = mate.value
                else:
                    val = self._project_free_value(mate, mat_g, mat_f, free_is_b)

                motion = _compose_motion_matrix(mate.axis, mate.type, val)
                if free_is_b:
                    mat_new = mat_g @ mat_offset @ motion
                else:
                    try:
                        mat_new = mat_g @ np.linalg.inv(mat_offset @ motion)
                    except np.linalg.LinAlgError:
                        continue

            new_t = _matrix_to_transform(mat_new)
            free.transform.location = new_t.location
            free.transform.rotation = new_t.rotation

    def __repr__(self) -> str:
        return (
            f"<Assembly id={self.id!r} name={self.name!r} "
            f"instances={len(self.instances)} mates={len(self.mates)}>"
        )
