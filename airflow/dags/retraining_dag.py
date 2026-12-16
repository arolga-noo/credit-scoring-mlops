from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import BranchPythonOperator, PythonOperator

default_args = {
    "owner": "ml-team",
    "depends_on_past": False,
    "start_date": datetime(2024, 1, 1),
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

DRIFT_THRESHOLD = 0.2


def check_drift(**context) -> str:
    return "skip_retrain"


def retrain_model(**context) -> None:
    print("Retraining model...")


def validate_model(**context) -> None:
    print("Validating model...")


with DAG(
    "credit_scoring_retraining",
    default_args=default_args,
    description="Automated retraining pipeline for credit scoring model",
    schedule_interval=timedelta(weeks=1),
    catchup=False,
    tags=["mlops", "retraining"],
) as dag:
    check_drift_task = BranchPythonOperator(
        task_id="check_drift",
        python_callable=check_drift,
        provide_context=True,
    )

    retrain_task = PythonOperator(
        task_id="retrain_model",
        python_callable=retrain_model,
        provide_context=True,
    )

    validate_task = PythonOperator(
        task_id="validate_model",
        python_callable=validate_model,
        provide_context=True,
    )

    skip_task = PythonOperator(
        task_id="skip_retrain",
        python_callable=lambda: print("No drift — skip retraining"),
    )

    check_drift_task >> [retrain_task, skip_task]
    retrain_task >> validate_task