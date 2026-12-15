import httpx
import streamlit as st

API_URL = "http://credit-scoring-service/predict"

st.set_page_config(page_title="Credit Scoring", layout="centered")
st.title("Кредитный скоринг")
st.write("Введите признаки заёмщика и получите вероятность дефолта.")

features = st.text_area(
    "Признаки (59 чисел через запятую)",
    value=",".join(["0"] * 59),
    height=150,
)

if st.button("Предсказать"):
    try:
        values = [float(x.strip()) for x in features.split(",")]
        response = httpx.post(API_URL, json={"features": values}, timeout=10.0)
        response.raise_for_status()
        result = response.json()
        st.success(f"Вероятность дефолта: {result.get('probability', 'N/A')}")
    except Exception as e:
        st.error(f"Ошибка запроса: {e}")
