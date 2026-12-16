import joblib
import numpy as np
import onnxruntime as ort
import pandas as pd
from sklearn.metrics import roc_auc_score

from src.features.build_features import build_features

MODELS = {
    "A": "models/nn_model.onnx",
    "B": "models/nn_model_quantized.onnx",
}
PREPROCESSOR_PATH = "models/preprocessor.pkl"
TEST_PATH = "data/processed/test.csv"


def evaluate(model_path: str, x_np: np.ndarray, y: np.ndarray) -> float:
    session = ort.InferenceSession(model_path)
    input_name = session.get_inputs()[0].name
    probs = session.run(None, {input_name: x_np})[0].ravel()
    return roc_auc_score(y, probs)


def main() -> None:
    preprocessor = joblib.load(PREPROCESSOR_PATH)
    df = build_features(pd.read_csv(TEST_PATH))
    y = df["default"].values
    x = df.drop("default", axis=1)
    x_prep = preprocessor.transform(x)
    x_dense = x_prep.toarray() if hasattr(x_prep, "toarray") else x_prep
    x_np = np.asarray(x_dense, dtype=np.float32)

    results = {}
    for variant, path in MODELS.items():
        if not __import__("os").path.exists(path):
            print(f"Model {variant} not found: {path}")
            continue
        results[variant] = evaluate(path, x_np, y)
        print(f"Variant {variant} AUC: {results[variant]:.4f}")

    if len(results) == 2:
        best = max(results, key=results.get)
        print(f"Best variant: {best}")


if __name__ == "__main__":
    main()
