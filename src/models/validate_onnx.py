import numpy as np
import torch
import onnxruntime as ort
from src.models.architecture import SimpleNN

input_size = 59
model = SimpleNN(input_size)
model.load_state_dict(torch.load("models/nn_model.pth"))
model.eval()

test_inputs = np.random.randn(5, input_size).astype(np.float32)
torch_input = torch.from_numpy(test_inputs)

torch_out = model(torch_input).detach().numpy()

session = ort.InferenceSession("models/nn_model.onnx")
input_name = session.get_inputs()[0].name
onnx_out = session.run(None, {input_name: test_inputs})[0]

diff = np.abs(torch_out - onnx_out).max()
print(f"Максимальная разница в предсказаниях (на 5 примерах): {diff:.6f}")

if diff < 1e-4:
    print("Конвертация корректна! Результаты совпадают.")
else:
    print("Внимание! Результаты отличаются.")
