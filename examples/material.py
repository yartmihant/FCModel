"""Create a material on the eight-element cube and read back its density."""
from fc_model import FCModel
from ._common import add_steel, check_steel, paths


def run(source, output):
    model = FCModel.load(source)
    mesh = model.mesh
    print(f"{len(mesh.nodes_ids)} nodes, {len(mesh)} elements")
    hexahedra = mesh["HEX8"]
    assert isinstance(hexahedra, dict)
    assert len(mesh.nodes_ids) == 27 and len(hexahedra) == len(mesh) == 8
    material = add_steel(model)
    model.save(output)
    saved = FCModel.load(output)
    check_steel(saved.materials[material.id])
    assert saved.blocks[1].material_id == model.blocks[1].material_id


if __name__ == "__main__":
    run(*paths(__doc__))
