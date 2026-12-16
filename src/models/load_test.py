import time

import httpx
import numpy as np
import onnxruntime as ort

# Микробенчмарк ONNX-сессии (без HTTP)
session = ort.InferenceSession("models/nn_model.onnx")
input_name = session.get_inputs()[0].name

print("Микробенчмарк ONNX-сессии (CPU, без HTTP-оверхеда)")
for batch_size in [1, 10, 100]:
    input_data = np.random.randn(batch_size, 59).astype(np.float32)
    start = time.time()
    for _ in range(100):
        _ = session.run(None, {input_name: input_data})
    elapsed = time.time() - start
    print(
        f"Batch {batch_size}: {elapsed:.4f} сек, RPS={100 * batch_size / elapsed:.0f}"
    )

# HTTP-нагрузочный тест (против запущенного API)
BASE_URL = "http://localhost:8000"
N_REQUESTS = 200
payload = {"features": [0.0] * 59, "user_id": "loadtest"}

try:
    start = time.time()
    with httpx.Client(timeout=5.0) as client:
        for _ in range(N_REQUESTS):
            client.post(f"{BASE_URL}/predict", json=payload)
    elapsed = time.time() - start
    print(
        f"HTTP /predict: {N_REQUESTS} запросов за {elapsed:.2f} сек, "
        f"RPS={N_REQUESTS / elapsed:.0f}"
    )
except Exception as e:  # noqa: BLE001
    print(f"HTTP-тест пропущен: {e}")
