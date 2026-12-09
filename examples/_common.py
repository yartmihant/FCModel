"""Command line shared by the stand-alone recipes."""
import argparse
from pathlib import Path

import numpy as np
from fc_model import FCElement, FCModel


def paths(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve():
        parser.error("Choose an output file distinct from the input")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    return str(args.input), str(args.output)


def add_steel(model):
    material = model.add_material("Steel")
    material.add_property("common", "DENSITY", 7850.0, "USUAL")
    return material


def check_steel(material):
    assert material.name == "Steel"
    density, = material.properties["common"][0]
    assert (density.name, density.type, density.data.type) == ("DENSITY", "USUAL", "CONSTANT")
    np.testing.assert_array_equal(density.data.value.data, [7850.0])


def element(model: FCModel, element_id: int) -> FCElement:
    item = model.mesh[element_id]
    assert isinstance(item, FCElement)
    return item


def coordinates(model: FCModel, element_id: int):
    mesh = model.mesh
    by_id = dict(zip(mesh.nodes_ids, mesh.nodes_xyz))
    return np.array([by_id[nid] for nid in element(model, element_id).nodes])
