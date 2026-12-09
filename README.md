# FCModel

Библиотека Python для чтения, изменения и записи моделей Fidesys Case (`.fc`, версия формата 3). Узлы, элементы, материалы, нагрузки и закрепления доступны через классы из `fc_model`. Бинарные массивы на диске хранятся в Base64.

## Установка и первый пример

Требуется Python 3.8 или новее. Выполните в рабочем каталоге:

```bash
python -m pip install fc-model
curl -fL https://raw.githubusercontent.com/yartmihant/FCModel/922f25d8f245ac9e2f4dd3ec64d9b65cc660b235/tests/data/simple_cube.fc -o simple_cube.fc
```

[Скачать исходный куб, 3,4 КБ](https://raw.githubusercontent.com/yartmihant/FCModel/922f25d8f245ac9e2f4dd3ec64d9b65cc660b235/tests/data/simple_cube.fc). Следующий код выводит число узлов и элементов, создаёт материал Steel, задаёт ему плотность и проверяет её после записи в новый файл.

```python
from fc_model import FCModel

model = FCModel.load("simple_cube.fc")
print(len(model.mesh.nodes_ids), len(model.mesh))  # 27 узлов, 8 элементов HEX8
assert len(model.mesh["HEX8"]) == 8
steel = model.add_material("Steel")
steel.add_property("common", "DENSITY", 7850.0, "USUAL")
model.save("cube-steel.fc")

saved = FCModel.load("cube-steel.fc")
material = saved.materials[steel.id]
density, = material.properties["common"][0]
assert material.name == "Steel" and density.name == "DENSITY"
assert density.data.value.data.tolist() == [7850.0]
```

Чтобы назначить созданный материал блоку, перед сохранением установите `model.blocks[block_id].material_id = steel.id`. Все элементы с этим `block_id` получат общее назначение.

## Как выбрать пример

В сборке с документацией исходный текст любого рецепта можно открыть командой `python -m inspect fc_model.examples.block`, подставив нужное имя модуля. Второй входной файл, сетка из двух тетраэдров с разреженными ID, входит в комплект. Скопируйте его из установленного пакета в рабочий каталог:

```bash
python -c "from importlib.resources import read_binary; from pathlib import Path; Path('sparse.fc').write_bytes(read_binary('fc_model.examples', 'sparse.fc'))"
```

| Задача | Команда запуска после установки |
|---|---|
| Создать материал на кубе и проверить плотность | `python -m fc_model.examples.material simple_cube.fc output/material.fc` |
| Получить координаты узлов элемента в порядке связности | `python -m fc_model.examples.connectivity sparse.fc output/connectivity.fc` |
| Назначить материал блоку и прочитать константу, формулу и таблицу | `python -m fc_model.examples.block sparse.fc output/block.fc` |
| Задать набор и закрепить три узла | `python -m fc_model.examples.restraint sparse.fc output/restraint.fc` |
| Перенумеровать сетку и проверить объёмную и точечную нагрузки | `python -m fc_model.examples.compress sparse.fc output/compress.fc` |

Каждый сценарий самостоятельно загружает исходный файл, создаёт выходной каталог и проверяет результат после повторной загрузки. В исходном дереве примеры расположены в каталоге `examples/`.

## Документация

[Руководство по объектной модели](https://github.com/yartmihant/FCModel/blob/main/FC_MODEL_LLM_CONTEXT.md) · [Спецификация Fidesys Case](https://github.com/yartmihant/FCModel/blob/922f25d8f245ac9e2f4dd3ec64d9b65cc660b235/docs/FC_INPUT_FORMAT.md) · [Исходники API](https://github.com/yartmihant/FCModel/tree/922f25d8f245ac9e2f4dd3ec64d9b65cc660b235/src/fc_model)

Прочитать краткую справку установленной сборки (включая Python 3.8):

```bash
python -c "from importlib.resources import read_text; print(read_text('fc_model', 'FC_MODEL_API_INDEX_TLDR.md', encoding='utf-8'))"
```

Тем же способом читаются подробное руководство `FC_MODEL_LLM_CONTEXT.md`, спецификация `FC_INPUT_FORMAT.md` и машиночитаемый индекс `LLM_API_INDEX_FC_MODEL.json`. При загрузке библиотека проверяет, в частности, размеры массивов сетки и длину связности. Примеры дополнительно проверяют значения и физические назначения после сохранения.

В линии 1.3 коды ортотропной упругости 11–13 соответствуют `ORTOTHROPIC_EX`, `ORTOTHROPIC_EY` и `ORTOTHROPIC_EZ`. Прежнее имя кода 11 `VOIGT_YOUNG_MODULE` удалено. Пустой тип скалярной зависимости читается как константа, пустая пара типа и значения — как 0.0. С версии 1.3.1 `FCModel.compress()` обновляет ID элементов у объёмных нагрузок и сохраняет координаты, находящиеся в массиве назначения точечных нагрузок.

С версии 1.4.0 передавайте координаты точечных нагрузок как тройку XYZ, плоскую последовательность троек или массив формы (N, 3). Например, `model.add_load("point", "PointDeadForce", [[1.25, -2.5, 0.75]])` сохраняет координаты в `float64`. То же представление применяется для `PointTrackingForce` и `PointHydrodynamicForce`.
