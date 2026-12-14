import onnxruntime as ort
import numpy as np
from prometheus_fastapi_instrumentator import Instrumentator
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os

app = FastAPI(title="Credit Scoring ONNX API")

Instrumentator().instrument(app).expose(app)

MODEL_PATH = "models/nn_model.onnx"
if not os.path.exists(MODEL_PATH):
    raise FileNotFoundError(f"Модель не найдена: {MODEL_PATH}")

session = ort.InferenceSession(MODEL_PATH)
input_name = session.get_inputs()[0].name


class ClientData(BaseModel):
    features: list[float]


@app.post("/predict")
def predict(data: ClientData):
    try:
        input_array = np.array([data.features], dtype=np.float32)

        result = session.run(None, {input_name: input_array})
        probability = float(result[0][0][0])
        prediction = int(probability >= 0.5)

        return {"default_prediction": prediction, "default_probability": probability}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/")
def read_root():
    return {"message": "ONNX API is alive!"}
