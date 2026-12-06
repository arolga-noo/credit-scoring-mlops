import pandas as pd
import pandera as pa
from pandera import Column, DataFrameSchema, Check

schema = DataFrameSchema(
    {
        "LIMIT_BAL": Column(float, Check.ge(0), nullable=False),
        "SEX": Column(int, Check.isin([1, 2]), nullable=False),
        "EDUCATION": Column(int, Check.isin([0, 1, 2, 3, 4, 5, 6]), nullable=False),
        "MARRIAGE": Column(int, Check.isin([0, 1, 2, 3]), nullable=False),
        "AGE": Column(int, Check.in_range(18, 100), nullable=False),
        "PAY_0": Column(int, Check.in_range(-2, 9), nullable=False),
        "BILL_AMT1": Column(float, nullable=False),
        "PAY_AMT1": Column(float, Check.ge(0), nullable=False),
        "AGE_BIN": Column(int, Check.isin([1, 2, 3, 4, 5]), nullable=False),
        "AVG_PAY_AMT": Column(float, nullable=False),
        "PAY_TO_BILL_RATIO": Column(float, nullable=False),
        "default": Column(int, Check.isin([0, 1]), nullable=False),
    }
)


def validate_data(df: pd.DataFrame) -> bool:
    try:
        schema.validate(df, lazy=True)
        print("Валидация данных пройдена успешно!")
        return True
    except pa.errors.SchemaErrors as e:
        print("Ошибка валидации данных:")
        print(e.failure_cases)
        raise ValueError("Данные не прошли валидацию. Проверьте аномалии.")
