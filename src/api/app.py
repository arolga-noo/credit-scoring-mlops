import hashlib
import os

import numpy as np
import onnxruntime as ort
from fastapi import FastAPI, HTTPException
from prometheus_fastapi_instrumentator import Instrumentator
from pydantic import BaseModel

app = FastAPI(title="Credit Scoring ONNX API")

Instrumentator().instrument(app).expose(app)

MODEL_PATHS = {
    "A": "models/nn_model.onnx",
    "B": "models/nn_model_quantized.onnx",
}

sessions = {}
input_names = {}
for variant, path in MODEL_PATHS.items():
    if os.path.exists(path):
        sessions[variant] = ort.InferenceSession(path)
        input_names[variant] = sessions[variant].get_inputs()[0].name

if not sessions:
    raise FileNotFoundError("No ONNX models found in models/")

# Если квантованная модель отсутствует, используем A для обоих вариантов
DEFAULT_VARIANT = "A"


class ClientData(BaseModel):
    features: list[float]
    user_id: str | None = None


def choose_variant(user_id: str | None) -> str:
    if not user_id or "B" not in sessions:
        return DEFAULT_VARIANT
    h = int(hashlib.sha256(user_id.encode()).hexdigest(), 16)
    return "B" if h % 2 == 0 else "A"


@app.post("/predict")
def predict(data: ClientData):
    try:
        variant = choose_variant(data.user_id)
        session = sessions[variant]
        input_name = input_names[variant]

        input_array = np.array([data.features], dtype=np.float32)
        result = session.run(None, {input_name: input_array})
        probability = float(result[0][0][0])
        prediction = int(probability >= 0.5)

        # Логируем вариант для анализа A/B (Loki)
        print(
            f"AB variant={variant} user_id={data.user_id} probability={probability:.4f}"
        )

        return {
            "default_prediction": prediction,
            "default_probability": probability,
            "variant": variant,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
def read_root():
    return {"message": "ONNX API is alive!"}
