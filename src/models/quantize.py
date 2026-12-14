import os
from onnxruntime.quantization import quantize_dynamic, QuantType
import time
import numpy as np
import onnxruntime as ort

input_model = "models/nn_model.onnx"
output_model = "models/nn_model_quantized.onnx"

print("Запуск квантования (QInt8)")
quantize_dynamic(
    model_input=input_model,
    model_output=output_model,
    weight_type=QuantType.QInt8,
    per_channel=True,
    reduce_range=True,
)

size_orig = os.path.getsize(input_model) / 1024
size_quant = os.path.getsize(output_model) / 1024

print(f"Размер исходной модели: {size_orig:.2f} КБ")
print(f"Размер квантованной модели: {size_quant:.2f} КБ")
print(f"Уменьшение размера: {(1 - size_quant / size_orig) * 100:.1f}%")

session = ort.InferenceSession(output_model)
input_name = session.get_inputs()[0].name
dummy_input = np.random.randn(1, 59).astype(np.float32)

start_time = time.time()
for _ in range(1000):
    _ = session.run(None, {input_name: dummy_input})
quant_time = time.time() - start_time
print(f"Квантованная ONNX: 1000 инференсов заняли {quant_time:.4f} сек.")
