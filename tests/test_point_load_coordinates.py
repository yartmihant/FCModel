"""Public point-load API, binary wire format and legacy integer coordinates."""
import json
from pathlib import Path

import numpy as np
import pytest

from fc_model import FCData, FCModel, FCValue


POINT_TYPES = ("PointDeadForce", "PointTrackingForce", "PointHydrodynamicForce")


@pytest.mark.parametrize("kind", POINT_TYPES)
@pytest.mark.parametrize("flat", [False, True])
def test_fractional_point_position_after_reload(tmp_path: Path, kind: str, flat: bool) -> None:
    model = FCModel.load("tests/data/simple_cube.fc")
    xyz = np.array([[1.25, -2.5, 0.75], [10.0, -0.125, 1 + 2**-40]], dtype="<f8")
    point = model.add_load("fractional point", kind, xyz.ravel().tolist() if flat else xyz,
                           data=[FCData.constant(x) for x in (1, 0, 0, 0, 0, 0)])
    np.testing.assert_array_equal(point.apply.data, xyz)
    model.compress()
    output = tmp_path / "point.fc"
    model.save(str(output))
    wire = json.loads(output.read_text())["loads"][-1]
    assert wire["apply_to_size"] == 2
    assert wire["apply_to"] == FCValue(xyz).encode()
    saved = FCModel.load(str(output)).loads[-1]
    np.testing.assert_array_equal(saved.apply.data, xyz)
    assert saved.encode() == wire


@pytest.mark.parametrize("storage", ["<f8", "<i4"])
@pytest.mark.parametrize("size", [2, 6])
def test_read_existing_point_files(storage: str, size: int) -> None:
    model = FCModel.load("tests/data/simple_cube.fc")
    point = model.add_load("external", "PointDeadForce", "all")
    wire = point.encode()
    xyz = np.array([[1, 2, 0], [-4, 0, 9]], dtype=storage)
    if storage == "<f8":
        xyz[0, 2] = 0.125
    wire["apply_to"] = FCValue(xyz).encode()
    wire["apply_to_size"] = size
    restored = point.decode(wire)
    np.testing.assert_array_equal(restored.apply.data, xyz)
    assert np.asarray(restored.apply.data).dtype == np.float64
    assert restored.encode()["apply_to"] == FCValue(xyz.astype("<f8")).encode()
    assert restored.encode()["apply_to_size"] == size


def test_point_string_and_invalid_coordinate_count() -> None:
    model = FCModel()
    point = model.add_load("selector", "PointDeadForce", "all")
    assert point.decode(point.encode()).apply.data == "all"
    with pytest.raises(ValueError, match="XYZ"):
        model.add_load("incomplete", "PointDeadForce", [0.25, 0.5])
    wire = point.encode()
    wire["apply_to"] = FCValue(np.array([1.0, 2.0, 3.0])).encode()
    wire["apply_to_size"] = 7
    with pytest.raises(ValueError, match="apply_to_size"):
        point.decode(wire)
