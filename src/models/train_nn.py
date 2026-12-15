import torch
import torch.nn as nn
import torch.optim as optim
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
import os
from src.models.architecture import SimpleNN
from src.data.validation import validate_data
from src.features.build_features import build_features
import joblib
from sklearn.metrics import accuracy_score, roc_auc_score

# Загрузка данных
print("Загрузка данных")
train_df = pd.read_csv("data/processed/train.csv")
test_df = pd.read_csv("data/processed/test.csv")
validate_data(train_df)
validate_data(test_df)
train_df = build_features(train_df)
test_df = build_features(test_df)

X_train = train_df.drop("default", axis=1)
y_train = train_df["default"].values
X_test = test_df.drop("default", axis=1)
y_test = test_df["default"].values

# Предобработка
numeric_features = [
    "LIMIT_BAL",
    "AGE",
    "BILL_AMT1",
    "BILL_AMT2",
    "PAY_AMT1",
    "PAY_AMT2",
    "AVG_PAY_AMT",
    "PAY_TO_BILL_RATIO",
]
categorical_features = [
    "SEX",
    "EDUCATION",
    "MARRIAGE",
    "PAY_0",
    "PAY_2",
    "PAY_3",
    "AGE_BIN",
]

preprocessor = ColumnTransformer(
    transformers=[
        ("num", StandardScaler(), numeric_features),
        ("cat", OneHotEncoder(handle_unknown="ignore"), categorical_features),
    ]
)

X_train_prep = preprocessor.fit_transform(X_train)
X_test_prep = preprocessor.transform(X_test)

# Конвертация в тензоры
X_train_tensor = torch.FloatTensor(
    X_train_prep.toarray() if hasattr(X_train_prep, "toarray") else X_train_prep
)
y_train_tensor = torch.FloatTensor(y_train).unsqueeze(1)
X_test_tensor = torch.FloatTensor(
    X_test_prep.toarray() if hasattr(X_test_prep, "toarray") else X_test_prep
)
y_test_tensor = torch.FloatTensor(y_test).unsqueeze(1)

model = SimpleNN(X_train_tensor.shape[1])

# Обучение
criterion = nn.BCELoss()
optimizer = optim.Adam(model.parameters(), lr=0.001)

print("Обучение нейросети...")
epochs = 10
for epoch in range(epochs):
    optimizer.zero_grad()
    outputs = model(X_train_tensor)
    loss = criterion(outputs, y_train_tensor)
    loss.backward()
    optimizer.step()
    print(f"Epoch {epoch+1}/{epochs}, Loss: {loss.item():.4f}")

model.eval()
with torch.no_grad():
    torch_probs = model(X_test_tensor).numpy().ravel()
torch_auc = roc_auc_score(y_test, torch_probs)
torch_acc = accuracy_score(y_test, (torch_probs >= 0.5).astype(int))
print(f"[PyTorch] AUC={torch_auc:.4f}, Accuracy={torch_acc:.4f}")

# Сохранение
os.makedirs("models", exist_ok=True)
torch.save(model.state_dict(), "models/nn_model.pth")

# Экспорт в ONNX
dummy_input = torch.randn(1, X_train_tensor.shape[1])
onnx_path = "models/nn_model.onnx"
joblib.dump(preprocessor, "models/preprocessor.pkl")
model.eval()
torch.onnx.export(
    model,
    dummy_input,
    onnx_path,
    input_names=["input"],
    output_names=["output"],
    dynamic_axes={"input": {0: "batch_size"}, "output": {0: "batch_size"}},
)

print(f"Модели сохранены в models/")
