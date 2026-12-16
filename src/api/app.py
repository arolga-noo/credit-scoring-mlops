import hashlib
import json
import os

import numpy as np
import onnxruntime as ort
from fastapi import FastAPI, HTTPException
from prometheus_fastapi_instrumentator import Instrumentator
from pydantic import BaseModel

try:
    import redis
except ImportError:  # pragma: no cover
    redis = None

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

DEFAULT_VARIANT = "A"

REDIS_HOST = os.environ.get("REDIS_HOST", "redis")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))
CACHE_TTL = int(os.environ.get("CACHE_TTL", "300"))

redis_client = None
if redis is not None:
    try:
        redis_client = redis.Redis(
            host=REDIS_HOST, port=REDIS_PORT, decode_responses=True
        )
        redis_client.ping()
    except Exception:  # noqa: BLE001
        redis_client = None


class ClientData(BaseModel):
    features: list[float]
    user_id: str | None = None


def choose_variant(user_id: str | None) -> str:
    if not user_id or "B" not in sessions:
        return DEFAULT_VARIANT
    h = int(hashlib.sha256(user_id.encode()).hexdigest(), 16)
    return "B" if h % 2 == 0 else "A"


def cache_key(features: list[float], variant: str) -> str:
    payload = json.dumps({"features": features, "variant": variant}, sort_keys=True)
    return "predict:" + hashlib.sha256(payload.encode()).hexdigest()


@app.post("/predict")
def predict(data: ClientData):
    try:
        variant = choose_variant(data.user_id)
        key = cache_key(data.features, variant)

        if redis_client is not None:
            cached = redis_client.get(key)
            if cached:
                result = json.loads(cached)
                result["cached"] = True
                return result

        session = sessions[variant]
        input_name = input_names[variant]

        input_array = np.array([data.features], dtype=np.float32)
        result = session.run(None, {input_name: input_array})
        probability = float(result[0][0][0])
        prediction = int(probability >= 0.5)

        response = {
            "default_prediction": prediction,
            "default_probability": probability,
            "variant": variant,
            "cached": False,
        }

        if redis_client is not None:
            redis_client.setex(key, CACHE_TTL, json.dumps(response))

        # Логируем вариант для анализа A/B (Loki)
        print(
            f"AB variant={variant} user_id={data.user_id} probability={probability:.4f}"
        )

        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
def read_root():
    return {"message": "ONNX API is alive!"}
