"""Follow a volume source by geometry and a point force by its physical position."""
import numpy as np
from fc_model import FCData, FCModel
from ._common import coordinates, paths


def run(source, output):
    model = FCModel.load(source)
    old_id = 80
    geometry = coordinates(model, old_id)
    model.add_load("heater", "VolumeHeatSource", [old_id], data=[FCData.constant(7)])
    # One coordinate coincides with a node ID, the other two are fractional.
    position = [[10.0, 0.125, -1.75]]
    model.add_load("point", "PointDeadForce", position,
                   data=[FCData.constant(x) for x in (1, 0, 0, 0, 0, 0)])
    model.compress()
    model.save(output)

    saved = FCModel.load(output)
    loads = {load.name: load for load in saved.loads}
    new_id, = np.asarray(loads["heater"].apply.data).ravel()
    assert new_id != old_id and old_id not in saved.mesh
    np.testing.assert_array_equal(coordinates(saved, int(new_id)), geometry)
    np.testing.assert_array_equal(loads["point"].apply.data, position)


if __name__ == "__main__":
    run(*paths(__doc__))
