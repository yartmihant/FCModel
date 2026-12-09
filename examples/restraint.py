"""Fix translations at three nodes and record one tetrahedron face."""
import numpy as np
from fc_model import FCData, FCModel
from ._common import paths


def run(source, output):
    model = FCModel.load(source)
    ids = [40, 10, 90]
    group = model.add_nodeset("base", ids)
    face = model.add_sideset("base face", [70, 3])
    face.apply.reshape(1)  # one row: element ID and local face index
    flags = ["Displacement"] * 3 + ["EmptyRestraint"] * 3
    rest = model.add_restraint("fixed base", flags, ids, data=[FCData.constant(0.0) for _ in range(3)])
    model.save(output)

    saved = FCModel.load(output)
    np.testing.assert_array_equal(np.asarray(saved.nodesets[group.id].apply.data).ravel(), ids)
    np.testing.assert_array_equal(saved.sidesets[face.id].apply.data, [[70, 3]])
    fixed, = [r for r in saved.restraints if r.id == rest.id]
    np.testing.assert_array_equal(np.asarray(fixed.apply.data).ravel(), ids)
    assert 20 in saved.mesh.nodes_ids and 20 not in np.asarray(fixed.apply.data)
    assert fixed.flags == flags and len(fixed.data) == 3
    for component in fixed.data:
        assert component.type == "CONSTANT"
        np.testing.assert_array_equal(component.value.data, [0.0])


if __name__ == "__main__":
    run(*paths(__doc__))
