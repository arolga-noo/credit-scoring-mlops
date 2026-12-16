import joblib
import numpy as np
import onnxruntime as ort
import pandas as pd
from sklearn.metrics import roc_auc_score

from src.features.build_features import build_features

MODEL_PATH = "models/nn_model.onnx"
PREPROCESSOR_PATH = "models/preprocessor.pkl"
REFERENCE_PATH = "data/processed/train.csv"
CURRENT_PATH = "data/processed/test.csv"


def compute_auc(df: pd.DataFrame, session, input_name, preprocessor) -> float:
    y = df["default"].values
    x = df.drop("default", axis=1)
    x_prep = preprocessor.transform(x)
    x_dense = x_prep.toarray() if hasattr(x_prep, "toarray") else x_prep
    x_np = np.asarray(x_dense, dtype=np.float32)
    probs = session.run(None, {input_name: x_np})[0].ravel()
    return roc_auc_score(y, probs)


def main() -> None:
    session = ort.InferenceSession(MODEL_PATH)
    input_name = session.get_inputs()[0].name
    preprocessor = joblib.load(PREPROCESSOR_PATH)

    reference = build_features(pd.read_csv(REFERENCE_PATH))
    current = build_features(pd.read_csv(CURRENT_PATH))

    reference_auc = compute_auc(reference, session, input_name, preprocessor)
    current_auc = compute_auc(current, session, input_name, preprocessor)
    delta = current_auc - reference_auc

    print(f"Reference AUC: {reference_auc:.4f}")
    print(f"Current AUC:   {current_auc:.4f}")
    print(f"Delta:         {delta:+.4f}")

    if delta < -0.05:
        print("WARNING: performance decay detected (AUC dropped by > 0.05)")
    else:
        print("OK: no significant performance decay")


if __name__ == "__main__":
    main()
