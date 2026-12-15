import time
import numpy as np
import torch
import onnxruntime as ort
from src.models.architecture import SimpleNN

input_size = 59
model = SimpleNN(input_size)
model.load_state_dict(torch.load("models/nn_model.pth"))  # nosec B614
model.eval()

dummy_input = np.random.randn(1, input_size).astype(np.float32)
torch_input = torch.from_numpy(dummy_input)

print("Замер PyTorch (CPU)")
start_time = time.time()
for _ in range(1000):
    with torch.no_grad():
        _ = model(torch_input)
torch_time = time.time() - start_time
print(f"PyTorch: 1000 инференсов заняли {torch_time:.4f} сек.")

print("\nЗамер ONNX (CPU)")
session = ort.InferenceSession("models/nn_model.onnx")
input_name = session.get_inputs()[0].name
start_time = time.time()
for _ in range(1000):
    _ = session.run(None, {input_name: dummy_input})
onnx_time = time.time() - start_time
print(f"ONNX: 1000 инференсов заняли {onnx_time:.4f} сек.")

speedup = torch_time / onnx_time
print(f"Ускорение ONNX по сравнению с PyTorch: {speedup:.2f}x")
