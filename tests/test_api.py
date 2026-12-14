from fastapi.testclient import TestClient
from src.api.app import app

client = TestClient(app)

def test_read_root():
    """Проверяем, что API отвечает на корневой запрос"""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "ONNX API is alive!"}

def test_predict_endpoint():
    """Проверяем, что эндпоинт /predict возвращает вероятность"""
    features = [0.5] * 59
    response = client.post("/predict", json={"features": features})
    
    assert response.status_code == 200
    data = response.json()
    assert "default_prediction" in data
    assert "default_probability" in data
    assert isinstance(data["default_prediction"], int)
    assert isinstance(data["default_probability"], float)