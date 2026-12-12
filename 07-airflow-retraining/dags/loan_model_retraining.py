"""Monthly retraining DAG for the loan-default model (portfolio project 07).

    bootstrap → extract → validate → monitor ─┬─ retrain → (promote | reject) ─┬─ report
                                               └─ skip_retrain ─────────────────┘

All logic lives in the `retrain` package; this file only wires steps together, so the
same code is unit-tested without Airflow and replayed by `retrain simulate`.

Trigger a specific month:  airflow dags trigger loan_model_retraining --conf '{"month": 7}'
Test without a scheduler:  airflow dags test loan_model_retraining 2026-07-01 --conf '{"month": 7}'
"""

from __future__ import annotations

import os
from datetime import datetime, timedelta

from airflow.sdk import Param, dag, get_current_context, task
from airflow.sdk.exceptions import AirflowFailException

HOME = os.environ.get("RETRAIN_HOME", "/tmp/retrain_home")


def _month() -> int:
    ctx = get_current_context()
    return int(ctx["params"]["month"])


@dag(
    dag_id="loan_model_retraining",
    description="Validate new loans, detect drift, retrain and promote the default model when needed",
    schedule="@monthly",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5), "owner": "ml-platform"},
    params={"month": Param(1, type="integer", minimum=1, maximum=120, description="Month index to process")},
    tags=["mlops", "retraining", "portfolio"],
)
def loan_model_retraining():
    @task
    def bootstrap() -> dict:
        from retrain.runner import bootstrap as run

        return run(HOME)

    @task
    def extract(_: dict) -> str:
        from retrain.runner import extract as run

        return run(HOME, _month())

    @task
    def validate(_: str) -> dict:
        from retrain.runner import validate_step

        try:
            return validate_step(HOME, _month())
        except ValueError as exc:  # bad data must stop the pipeline, not be retried
            raise AirflowFailException(str(exc)) from exc

    @task
    def monitor(_: dict) -> dict:
        from retrain.runner import monitor as run

        return run(HOME, _month())

    @task.branch
    def decide(monitoring: dict) -> str:
        return "retrain" if monitoring["retrain"] else "skip_retrain"

    @task
    def retrain(monitoring: dict) -> dict:
        from retrain.runner import retrain_step

        return retrain_step(HOME, _month(), monitoring["reason"])

    @task
    def skip_retrain() -> None:
        return None

    @task(trigger_rule="none_failed_min_one_success")
    def report(monitoring: dict, result: dict | None) -> dict:
        from retrain.runner import report as run

        return run(HOME, _month(), monitoring, result)

    m = monitor(validate(extract(bootstrap())))
    branch = decide(m)
    r, s = retrain(m), skip_retrain()
    branch >> [r, s]
    out = report(m, r)
    s >> out


loan_model_retraining()
