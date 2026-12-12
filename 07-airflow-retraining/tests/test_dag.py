"""DAG structure test; runs only where Apache Airflow is installed (CI airflow job)."""

from pathlib import Path

import pytest

pytest.importorskip("airflow")

DAGS = Path(__file__).parents[1] / "dags"


def test_dag_loads_with_expected_shape():
    from airflow.dag_processing.dagbag import DagBag

    bag = DagBag(dag_folder=str(DAGS))
    assert not bag.import_errors, bag.import_errors
    dag = bag.get_dag("loan_model_retraining")
    assert set(dag.task_ids) == {
        "bootstrap",
        "extract",
        "validate",
        "monitor",
        "decide",
        "retrain",
        "skip_retrain",
        "report",
    }
    assert dag.get_task("decide").downstream_task_ids == {"retrain", "skip_retrain"}
    assert dag.get_task("report").trigger_rule == "none_failed_min_one_success"
