import csv
import shutil
import time
from pathlib import Path
from .incidents import IncidentStore, remediation_for
from .models import ProcessResult
from .quality import validate_csv
from .transform import transform_rows


class Pipeline:
    def __init__(self, workdir: Path):
        self.workdir = workdir
        self.curated = workdir / "curated"
        self.quarantine = workdir / "quarantine"
        self.incidents = IncidentStore(workdir / "incidents.jsonl")
        for directory in (self.curated, self.quarantine):
            directory.mkdir(parents=True, exist_ok=True)

    def process(self, input_file: Path, retries: int = 2) -> ProcessResult:
        report = validate_csv(input_file)
        if not report.valid:
            incident = self.incidents.create("orders_pipeline", report.failure_type or "UNKNOWN", "; ".join(report.errors))
            action = remediation_for(incident.failure_type)
            shutil.copy2(input_file, self.quarantine / input_file.name)
            self.incidents.update(incident, status="ESCALATED", action=action)
            return ProcessResult("QUARANTINED", str(input_file), None, len(report.rows), 0, report.errors, incident.incident_id, action)

        for attempt in range(retries + 1):
            try:
                transformed = transform_rows(report.rows)
                output = self.curated / f"{input_file.stem}.curated.csv"
                with output.open("w", newline="", encoding="utf-8") as handle:
                    writer = csv.DictWriter(handle, fieldnames=list(transformed[0].keys()) if transformed else ["order_id"])
                    writer.writeheader()
                    writer.writerows(transformed)
                return ProcessResult("SUCCEEDED", str(input_file), str(output), len(report.rows), len(transformed), [], automated_action="NO_ACTION_REQUIRED")
            except (ValueError, OSError) as exc:
                if attempt >= retries:
                    incident = self.incidents.create("orders_pipeline", "TRANSIENT_PROCESSING_ERROR", str(exc))
                    self.incidents.update(incident, status="ESCALATED", action="MANUAL_INTERVENTION_REQUIRED", retry_count=attempt)
                    return ProcessResult("FAILED", str(input_file), None, len(report.rows), 0, [str(exc)], incident.incident_id, "MANUAL_INTERVENTION_REQUIRED")
                time.sleep(0.01 * (2 ** attempt))
        raise AssertionError("unreachable")
