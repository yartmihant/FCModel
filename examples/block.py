"""Assign steel to one block and read constant, formula and table properties."""
import numpy as np
from fc_model import FCData, FCDependencyColumn, FCModel, FCValue
from ._common import add_steel, check_steel, element, paths


def run(source, output):
    model = FCModel.load(source)
    steel = add_steel(model)
    steel.add_property("elasticity", "YOUNG_MODULE", "2e11*(1-time/1000)", "HOOK")
    prop = steel.add_property("elasticity", "POISSON_RATIO", 0.3, "HOOK")
    times = FCValue(np.array([0.0, 1.0]))
    prop.data = FCData(FCValue(np.array([0.30, 0.29])), "TABLE",
                       [FCDependencyColumn("TABULAR_TIME", times)])
    block = model.blocks[element(model, 70).block]
    other_material = model.blocks[element(model, 80).block].material_id
    assert block.id != element(model, 80).block
    block.material_id = steel.id
    model.save(output)

    saved = FCModel.load(output)
    block = saved.blocks[element(saved, 70).block]
    assert block.material_id == steel.id
    material = saved.materials[block.material_id]
    check_steel(material)
    formula, table = [p.data for p in material.properties["elasticity"][0]]
    assert (formula.type, formula.value.data) == ("FORMULA", "2e11*(1-time/1000)")
    assert table.type == "TABLE" and table.table[0].type == "TABULAR_TIME"
    np.testing.assert_array_equal(table.value.data, [0.30, 0.29])
    np.testing.assert_array_equal(table.table[0].value.data, [0, 1])
    assert saved.blocks[element(saved, 80).block].material_id == other_material


if __name__ == "__main__":
    run(*paths(__doc__))
