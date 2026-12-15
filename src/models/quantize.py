import os
from onnxruntime.quantization import quantize_dynamic, QuantType
import time
import numpy as np
import onnxruntime as ort
import pandas as pd
from sklearn.metrics import roc_auc_score
import joblib
from src.features.build_features import build_features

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
change = (size_quant / size_orig - 1) * 100

print(f"Размер исходной модели: {size_orig:.2f} КБ")
print(f"Размер квантованной модели: {size_quant:.2f} КБ")
print(f"Изменение размера: {change:+.1f}%")

session = ort.InferenceSession(output_model)
input_name = session.get_inputs()[0].name
dummy_input = np.random.randn(1, 59).astype(np.float32)

start_time = time.time()
for _ in range(1000):
    _ = session.run(None, {input_name: dummy_input})
quant_time = time.time() - start_time
print(f"Квантованная ONNX: 1000 инференсов заняли {quant_time:.4f} сек.")

test_df = pd.read_csv("data/processed/test.csv")
y_test = test_df["default"].values

preprocessor = joblib.load("models/preprocessor.pkl")
test_df = build_features(test_df)
X_test = test_df.drop("default", axis=1)
X_prep = preprocessor.transform(X_test)
X_dense = X_prep.toarray() if hasattr(X_prep, "toarray") else X_prep
X_test_np = np.asarray(X_dense, dtype=np.float32)

session_orig = ort.InferenceSession(input_model)
orig_out = session_orig.run(None, {session_orig.get_inputs()[0].name: X_test_np})[
    0
].ravel()
auc_orig = roc_auc_score(y_test, orig_out)

quant_out = session.run(None, {input_name: X_test_np})[0].ravel()
auc_quant = roc_auc_score(y_test, quant_out)

print(f"AUC исходной ONNX: {auc_orig:.4f}")
print(f"AUC квантованной ONNX: {auc_quant:.4f}")
