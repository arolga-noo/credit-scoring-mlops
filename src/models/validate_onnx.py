import numpy as np
import torch
import onnxruntime as ort
from src.models.architecture import SimpleNN
import joblib
import pandas as pd
from sklearn.metrics import roc_auc_score
from src.features.build_features import build_features

INPUT_SIZE = 59
model = SimpleNN(INPUT_SIZE)
model.load_state_dict(torch.load("models/nn_model.pth"))  # nosec B614
model.eval()
preprocessor = joblib.load("models/preprocessor.pkl")

test_df = pd.read_csv("data/processed/test.csv")
test_df = build_features(test_df)
y_test = test_df["default"].values
X_test = test_df.drop("default", axis=1)
X_prep = preprocessor.transform(X_test)
X_dense = X_prep.toarray() if hasattr(X_prep, "toarray") else X_prep
test_inputs = np.asarray(X_dense, dtype=np.float32)

with torch.no_grad():
    torch_out = model(torch.from_numpy(test_inputs)).numpy().ravel()

session = ort.InferenceSession("models/nn_model.onnx")
input_name = session.get_inputs()[0].name
onnx_out = session.run(None, {input_name: test_inputs})[0].ravel()

diff = np.abs(torch_out - onnx_out).max()
print(f"Макс. разница предсказаний (PyTorch vs ONNX): {diff:.6f}")

torch_auc = roc_auc_score(y_test, torch_out)
onnx_auc = roc_auc_score(y_test, onnx_out)
print(f"AUC PyTorch={torch_auc:.4f}, AUC ONNX={onnx_auc:.4f}")

if diff < 1e-4:
    print("Конвертация корректна!")
else:
    print("Внимание: результаты отличаются.")
