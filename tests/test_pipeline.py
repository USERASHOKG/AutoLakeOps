import json
from pathlib import Path
from autolakeops.pipeline import Pipeline

ROOT = Path(__file__).parents[1]


def test_valid_file_is_transformed(tmp_path):
    result = Pipeline(tmp_path).process(ROOT / "sample_data/valid_orders.csv")
    assert result.status == "SUCCEEDED"
    assert result.rows_written == 2
    assert "order_month" in (tmp_path / "curated/valid_orders.curated.csv").read_text()


def test_data_quality_file_is_quarantined(tmp_path):
    result = Pipeline(tmp_path).process(ROOT / "sample_data/invalid_orders.csv")
    assert result.status == "QUARANTINED"
    assert result.automated_action == "QUARANTINE_AND_ESCALATE"
    assert (tmp_path / "quarantine/invalid_orders.csv").exists()


def test_schema_drift_creates_incident(tmp_path):
    result = Pipeline(tmp_path).process(ROOT / "sample_data/schema_drift_orders.csv")
    assert result.status == "QUARANTINED"
    records = [json.loads(line) for line in (tmp_path / "incidents.jsonl").read_text().splitlines()]
    assert records[0]["failure_type"] == "SCHEMA_DRIFT"
