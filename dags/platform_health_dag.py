from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator


with DAG(
    dag_id="platform_health_monitoring",
    description="Periodic platform health and lineage monitoring",
    start_date=datetime(2026, 10, 1),
    schedule_interval="@hourly",
    catchup=False,
    max_active_runs=1,
    default_args={
        "retries": 1,
        "retry_delay": timedelta(minutes=2),
    },
    tags=["DATA-3", "monitoring"],
) as dag:

    collect_health = BashOperator(
        task_id="collect_platform_health",
        bash_command=(
            "cd /opt/airflow && "
            "PYTHONPATH=/opt/airflow "
            "python -m platform_health.console "
            "--silver-only --state /opt/airflow/logs/silver_health.db"
        ),
    )
