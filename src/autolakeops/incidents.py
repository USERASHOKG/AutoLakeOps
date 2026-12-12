import hashlib
import json
from pathlib import Path
from .models import Incident, utc_now

RETRYABLE = {"TRANSIENT_PROCESSING_ERROR", "INPUT_READ_ERROR"}


class IncidentStore:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def create(self, pipeline: str, failure_type: str, details: str) -> Incident:
        digest = hashlib.sha256(f"{pipeline}:{failure_type}:{details}".encode()).hexdigest()[:12]
        incident = Incident(digest, pipeline, failure_type, "HIGH" if failure_type == "SCHEMA_DRIFT" else "MEDIUM", "OPEN", 0, "NONE", utc_now(), details=details)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(incident.to_json() + "\n")
        return incident

    def update(self, incident: Incident, *, status: str, action: str, retry_count: int | None = None) -> Incident:
        incident.status = status
        incident.automated_action = action
        if retry_count is not None:
            incident.retry_count = retry_count
        if status == "RESOLVED":
            incident.resolved_at = utc_now()
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(incident.__dict__, sort_keys=True) + "\n")
        return incident


def remediation_for(failure_type: str) -> str:
    if failure_type in RETRYABLE:
        return "RETRY_WITH_BACKOFF"
    if failure_type in {"SCHEMA_DRIFT", "DATA_QUALITY"}:
        return "QUARANTINE_AND_ESCALATE"
    return "MANUAL_INTERVENTION_REQUIRED"
