"""Tests for the simple Assembly data model and mate solver."""

import pytest
import numpy as np

from pymodeler.core import (
    Assembly,
    Instance,
    Mate,
    Part,
    Transform,
    create_rectangle_sketch,
    ExtrudeFeature,
    FeatureHistory,
)
from pymodeler.core.assembly import AssemblyValidationError, validate_assembly_data


def _make_simple_part(name: str = "Block") -> Part:
    sketch = create_rectangle_sketch(width=10.0, height=10.0, name=f"{name}_sk")
    hist = FeatureHistory(name=f"{name} History")
    hist.add(ExtrudeFeature(sketch_id=sketch.id, distance=5.0, name="Extrude").to_dict())
    return Part(name=name, sketches={sketch.id: sketch}, feature_history=hist)


def test_assembly_create_and_validate():
    part = _make_simple_part("Base")
    asm = Assembly(name="Test Assembly")
    inst = asm.add_instance(part, transform=Transform(location=[10.0, 0.0, 0.0]))
    assert len(asm.instances) == 1
    assert inst.part_id == part.id
    assert inst.transform.location == [10.0, 0.0, 0.0]
    asm.validate()


def test_round_trip_serialization():
    part1 = _make_simple_part("Left")
    part2 = _make_simple_part("Right")
    asm = Assembly(name="Pair")
    asm.add_instance(part1, name="Left Instance", grounded=True)
    asm.add_instance(
        part2,
        transform=Transform(location=[20.0, 0.0, 0.0], rotation=[0.0, 0.0, 1.57]),
        visible=False,
    )

    data = asm.to_dict()
    validate_assembly_data(data)

    parts = {part1.id: part1, part2.id: part2}
    restored = Assembly.from_dict(data, parts=parts)
    assert restored.name == "Pair"
    assert len(restored.instances) == 2
    assert restored.instances[0].grounded is True
    assert restored.instances[1].visible is False
    assert restored.instances[1].transform.location == [20.0, 0.0, 0.0]
    assert restored.instances[0].part is part1
    assert restored.instances[1].part is part2


def test_remove_and_get_instance():
    part = _make_simple_part()
    asm = Assembly()
    inst = asm.add_instance(part)
    assert asm.get_instance(inst.id) is not None
    assert asm.remove_instance(inst.id) is True
    assert len(asm.instances) == 0
    assert asm.remove_instance("missing") is False


def test_invalid_assembly_rejected():
    with pytest.raises(AssemblyValidationError):
        validate_assembly_data({"name": "Bad"})

    with pytest.raises(AssemblyValidationError):
        validate_assembly_data({"instances": [{"foo": "bar"}]})


def test_mate_round_trip():
    part_a = _make_simple_part("A")
    part_b = _make_simple_part("B")
    asm = Assembly()
    ia = asm.add_instance(part_a, grounded=True)
    ib = asm.add_instance(part_b)
    asm.add_mate(
        ia, ib, type="revolute",
        offset=Transform(location=[0.0, 0.0, 5.0]),
        axis="z", value=0.5,
    )
    data = asm.to_dict()
    validate_assembly_data(data)
    parts = {part_a.id: part_a, part_b.id: part_b}
    restored = Assembly.from_dict(data, parts=parts)
    assert len(restored.mates) == 1
    assert restored.mates[0].offset.location == [0.0, 0.0, 5.0]
    assert restored.mates[0].axis == "z"
    assert restored.mates[0].value == 0.5
    assert restored.mates[0].type == "revolute"


def test_solve_rigid_mate():
    part_a = _make_simple_part("Anchor")
    part_b = _make_simple_part("Follower")
    asm = Assembly()
    ia = asm.add_instance(part_a, transform=Transform(location=[10.0, 0.0, 0.0]), grounded=True)
    ib = asm.add_instance(part_b, transform=Transform(location=[0.0, 0.0, 0.0]))
    asm.add_mate(ia, ib, type="fastened", offset=Transform(location=[0.0, 20.0, 0.0]))
    assert ib.transform.location == [0.0, 0.0, 0.0]
    asm.solve_mates()
    assert ib.transform.location == [10.0, 20.0, 0.0]
    assert ia.transform.location == [10.0, 0.0, 0.0]


def test_solve_rigid_mate_with_rotation():
    part_a = _make_simple_part("Anchor")
    part_b = _make_simple_part("Follower")
    asm = Assembly()
    ia = asm.add_instance(
        part_a,
        transform=Transform(location=[0.0, 0.0, 0.0], rotation=[0.0, 0.0, np.pi / 2]),
        grounded=True,
    )
    ib = asm.add_instance(part_b)
    asm.add_mate(ia, ib, type="rigid", offset=Transform(location=[1.0, 0.0, 0.0]))
    asm.solve_mates()
    loc = ib.transform.location
    assert abs(loc[0]) < 1e-5
    assert abs(loc[1] - 1.0) < 1e-5
    assert abs(loc[2]) < 1e-5
    rot = ib.transform.rotation
    assert abs(rot[2] - np.pi / 2) < 1e-5


def test_revolute_driven_angle():
    part_a = _make_simple_part("A")
    part_b = _make_simple_part("B")
    asm = Assembly()
    ia = asm.add_instance(part_a, grounded=True)
    ib = asm.add_instance(part_b)
    asm.add_mate(
        ia, ib, type="revolute",
        offset=Transform(location=[5.0, 0.0, 0.0]),
        axis="z", value=np.pi / 2,
    )
    asm.solve_mates()
    loc = ib.transform.location
    assert abs(loc[0] - 5.0) < 1e-5
    assert abs(loc[1]) < 1e-5
    assert abs(loc[2]) < 1e-5
    rot = ib.transform.rotation
    assert abs(rot[2] - np.pi / 2) < 1e-5


def test_slider_driven_distance():
    part_a = _make_simple_part("A")
    part_b = _make_simple_part("B")
    asm = Assembly()
    ia = asm.add_instance(part_a, grounded=True)
    ib = asm.add_instance(part_b)
    asm.add_mate(ia, ib, type="slider", offset=Transform(), axis="x", value=12.5)
    asm.solve_mates()
    loc = ib.transform.location
    assert abs(loc[0] - 12.5) < 1e-5
    assert abs(loc[1]) < 1e-5
    assert abs(loc[2]) < 1e-5


def test_slider_preserves_projected_value_when_none():
    part_a = _make_simple_part("A")
    part_b = _make_simple_part("B")
    asm = Assembly()
    ia = asm.add_instance(part_a, grounded=True)
    ib = asm.add_instance(part_b, transform=Transform(location=[7.0, 3.0, 1.0]))
    asm.add_mate(ia, ib, type="slider", axis="x", value=None)
    asm.solve_mates()
    loc = ib.transform.location
    assert abs(loc[0] - 7.0) < 1e-4
    assert abs(loc[1]) < 1e-4
    assert abs(loc[2]) < 1e-4


def test_revolute_preserves_projected_angle_when_none():
    part_a = _make_simple_part("A")
    part_b = _make_simple_part("B")
    asm = Assembly()
    ia = asm.add_instance(part_a, grounded=True)
    ib = asm.add_instance(
        part_b,
        transform=Transform(location=[0.0, 0.0, 0.0], rotation=[0.0, 0.0, np.pi / 4]),
    )
    asm.add_mate(ia, ib, type="revolute", axis="z", value=None)
    asm.solve_mates()
    rot = ib.transform.rotation
    assert abs(rot[2] - np.pi / 4) < 1e-4


def test_invalid_mate_type():
    with pytest.raises(ValueError):
        Mate(instance_a="a", instance_b="b", type="ball")


def test_invalid_mate_axis():
    with pytest.raises(ValueError):
        Mate(instance_a="a", instance_b="b", type="revolute", axis="w")


def test_coincident_mate_aligns_origins():
    part_a = _make_simple_part("Anchor")
    part_b = _make_simple_part("Follower")
    asm = Assembly()
    ia = asm.add_instance(part_a, transform=Transform(location=[5.0, 10.0, 0.0]), grounded=True)
    ib = asm.add_instance(part_b, transform=Transform(location=[0.0, 0.0, 0.0]))
    asm.add_mate(ia, ib, type="coincident", offset=Transform(location=[0.0, 0.0, 2.0]))
    assert ib.transform.location == [0.0, 0.0, 0.0]
    asm.solve_mates()
    assert ib.transform.location == [5.0, 10.0, 2.0]
    assert ib.transform.rotation == [0.0, 0.0, 0.0]
    assert ia.transform.location == [5.0, 10.0, 0.0]


def test_cylindrical_driven_values():
    part_a = _make_simple_part("A")
    part_b = _make_simple_part("B")
    asm = Assembly()
    ia = asm.add_instance(part_a, grounded=True)
    ib = asm.add_instance(part_b)
    asm.add_mate(
        ia, ib, type="cylindrical",
        offset=Transform(),
        axis="z",
        value=[8.0, np.pi / 2],
    )
    asm.solve_mates()
    loc = ib.transform.location
    assert abs(loc[0]) < 1e-5
    assert abs(loc[1]) < 1e-5
    assert abs(loc[2] - 8.0) < 1e-5
    rot = ib.transform.rotation
    assert abs(rot[2] - np.pi / 2) < 1e-5


def test_cylindrical_preserves_projected_when_none():
    part_a = _make_simple_part("A")
    part_b = _make_simple_part("B")
    asm = Assembly()
    ia = asm.add_instance(part_a, grounded=True)
    ib = asm.add_instance(
        part_b,
        transform=Transform(location=[0.0, 0.0, 6.0], rotation=[0.0, 0.0, np.pi / 4]),
    )
    asm.add_mate(ia, ib, type="cylindrical", axis="z", value=None)
    asm.solve_mates()
    loc = ib.transform.location
    assert abs(loc[2] - 6.0) < 1e-4
    rot = ib.transform.rotation
    assert abs(rot[2] - np.pi / 4) < 1e-4


def test_planar_driven_values():
    part_a = _make_simple_part("A")
    part_b = _make_simple_part("B")
    asm = Assembly()
    ia = asm.add_instance(part_a, grounded=True)
    ib = asm.add_instance(part_b)
    asm.add_mate(
        ia, ib, type="planar",
        axis="z",
        value=[3.0, 4.0, np.pi / 6],
    )
    asm.solve_mates()
    loc = ib.transform.location
    assert abs(loc[0] - 3.0) < 1e-5
    assert abs(loc[1] - 4.0) < 1e-5
    assert abs(loc[2]) < 1e-5
    rot = ib.transform.rotation
    assert abs(rot[2] - np.pi / 6) < 1e-5


def test_planar_preserves_projected_when_none():
    part_a = _make_simple_part("A")
    part_b = _make_simple_part("B")
    asm = Assembly()
    ia = asm.add_instance(part_a, grounded=True)
    ib = asm.add_instance(
        part_b,
        transform=Transform(location=[1.5, -2.0, 0.0], rotation=[0.0, 0.0, 0.3]),
    )
    asm.add_mate(ia, ib, type="planar", axis="z", value=None)
    asm.solve_mates()
    loc = ib.transform.location
    assert abs(loc[0] - 1.5) < 1e-4
    assert abs(loc[1] + 2.0) < 1e-4
    assert abs(loc[2]) < 1e-4
    rot = ib.transform.rotation
    assert abs(rot[2] - 0.3) < 1e-4
