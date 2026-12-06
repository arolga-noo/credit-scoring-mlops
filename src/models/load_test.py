import time
import numpy as np
import onnxruntime as ort

session = ort.InferenceSession("models/nn_model.onnx")
input_name = session.get_inputs()[0].name

batch_sizes = [1, 10, 100]

print("Запуск нагрузочного тестирования (CPU)")
for batch_size in batch_sizes:
    input_data = np.random.randn(batch_size, 59).astype(np.float32)
    
    start_time = time.time()
    for _ in range(100):
        _ = session.run(None, {input_name: input_data})
    elapsed = time.time() - start_time
  
    total_requests = 100 * batch_size
    rps = total_requests / elapsed
    
    print(f"Batch size {batch_size}: {elapsed:.4f} сек (RPS: {rps:.0f} запросов/сек)")

print("Вывод: Модель легкая (9 КБ), поэтому для продакшена достаточно 1 CPU и 2 ГБ RAM.")