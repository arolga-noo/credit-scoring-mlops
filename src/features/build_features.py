import pandas as pd
import numpy as np


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    print("Генерация новых признаков...")
    df["AGE_BIN"] = pd.cut(
        df["AGE"], bins=[0, 25, 35, 45, 55, 100], labels=[1, 2, 3, 4, 5]
    ).astype(int)
    df["AVG_PAY_AMT"] = df[["PAY_AMT1", "PAY_AMT2", "PAY_AMT3"]].mean(axis=1)
    df["PAY_TO_BILL_RATIO"] = df["PAY_AMT1"] / (df["BILL_AMT1"] + 1)

    # Убираем бесконечности и заполняем пропуски (NaN) нулями
    df["PAY_TO_BILL_RATIO"] = df["PAY_TO_BILL_RATIO"].replace([np.inf, -np.inf], 0)
    df["PAY_TO_BILL_RATIO"] = df["PAY_TO_BILL_RATIO"].fillna(0)

    return df
