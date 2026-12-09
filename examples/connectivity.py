"""Read the coordinates of tetrahedron 70 in its local node order."""
import numpy as np
from fc_model import FCModel
from ._common import coordinates, paths


def run(source, output):
    model = FCModel.load(source)
    model.save(output)
    saved = FCModel.load(output)
    tetrahedra = saved.mesh["TETRA4"]
    assert isinstance(tetrahedra, dict)
    assert tetrahedra[70].nodes == [40, 10, 90, 20]
    xyz = coordinates(saved, 70)
    np.testing.assert_array_equal(xyz, [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]])
    print(xyz)


if __name__ == "__main__":
    run(*paths(__doc__))
