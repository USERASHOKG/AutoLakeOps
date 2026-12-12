from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any
import json


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Incident:
    incident_id: str
    pipeline_name: str
    failure_type: str
    severity: str
    status: str
    retry_count: int
    automated_action: str
    created_at: str
    resolved_at: str | None = None
    details: str = ""

    def to_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True)


@dataclass
class ProcessResult:
    status: str
    input_file: str
    output_file: str | None
    rows_read: int
    rows_written: int
    errors: list[str]
    incident_id: str | None = None
    automated_action: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)
