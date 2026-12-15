## Этап 1. Подготовка модели

### Результаты
- **ONNX-конвертация (CPU):** PyTorch ~0.043 с → ONNX ~0.015 с / 1000 инференсов, ускорение **~2.7–3.2x**.
- **Корректность:** разница предсказаний PyTorch vs ONNX = **0.000000**.
- **AUC:** PyTorch = 0.5707, ONNX = 0.5707.
- **Квантование (QInt8):** 8.55 КБ → 14.32 КБ (+67.4%), AUC 0.5707 → 0.5740. Для маленькой модели не даёт выигрыша — в продакшене рекомендуется обычный ONNX.
- **Pruning:** не делали (оптимизация закрыта квантованием).
- **GPU:** не тестировали (модель маленькая, CPU достаточно).

Подробности — в `docs/benchmark_report.md`.

### Файлы
- `src/models/architecture.py` — архитектура NN.
- `src/models/train_nn.py` — обучение, сохранение модели, препроцессора и ONNX.
- `src/models/validate_onnx.py` — проверка конвертации (реальные данные + AUC).
- `src/models/benchmark.py` — сравнение PyTorch и ONNX.
- `src/models/quantize.py` — квантование + сравнение AUC.
- `src/models/load_test.py` — нагрузочный тест.

### Запуск
```bash
python -m src.models.train_nn
python -m src.models.validate_onnx
python -m src.models.benchmark
python -m src.models.quantize
python -m src.models.load_test
```