# FCModel — краткий справочник Python API

Импортируйте классы из корня пакета. В примере используется файл `simple_cube.fc` из быстрого старта README.

```python
from fc_model import FCModel

model = FCModel.load("simple_cube.fc")
mesh = model.mesh
assert len(mesh.nodes_ids) == 27 and mesh.nodes_xyz.shape == (27, 3)
for element in mesh:
    assert mesh["HEX8"][element.id].nodes == element.nodes
steel = model.add_material("Steel")
steel.add_property("common", "DENSITY", 7850.0, "USUAL")
group = model.add_nodeset("three nodes", [1, 2, 3])
model.save("reference.fc")
loaded = FCModel.load("reference.fc")
assert loaded.materials[steel.id].name == "Steel"
assert loaded.nodesets[group.id].apply.data.ravel().tolist() == [1, 2, 3]
```

`mesh[element_id]` возвращает элемент, `mesh["HEX8"]` — словарь элементов по ID. `element.nodes` содержит ID узлов в локальном порядке. `model.blocks[element.block].material_id` задаёт базовый материал. `model.nodesets` и `model.sidesets` индексируются по ID набора. `model.compress()` перенумеровывает модель на месте. Для точечных сил `add_load` принимает координаты XYZ, в том числе дробные; `load.apply.data` содержит массив float64 формы (N, 3).

[Руководство и рецепты](FC_MODEL_LLM_CONTEXT.md) · [Машиночитаемый индекс](LLM_API_INDEX_FC_MODEL.json). Спецификация доступна как ресурс `FC_INPUT_FORMAT.md`. Команда для чтения установленной справки на Python ≥ 3.8:

```bash
python -c "from importlib.resources import read_text; print(read_text('fc_model', 'FC_MODEL_API_INDEX_TLDR.md', encoding='utf-8'))"
```
