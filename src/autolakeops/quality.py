import csv
from dataclasses import dataclass
from pathlib import Path

EXPECTED_COLUMNS = ("order_id", "customer_id", "order_date", "amount", "currency")


@dataclass
class ValidationReport:
    valid: bool
    rows: list[dict[str, str]]
    errors: list[str]
    failure_type: str | None = None


def validate_csv(path: Path) -> ValidationReport:
    errors: list[str] = []
    try:
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            columns = tuple(reader.fieldnames or ())
            missing = [c for c in EXPECTED_COLUMNS if c not in columns]
            unexpected = [c for c in columns if c not in EXPECTED_COLUMNS]
            if missing:
                errors.append(f"missing columns: {', '.join(missing)}")
            if unexpected:
                errors.append(f"unexpected columns: {', '.join(unexpected)}")
            rows = list(reader)
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        return ValidationReport(False, [], [f"read error: {exc}"], "INPUT_READ_ERROR")

    if errors:
        return ValidationReport(False, rows, errors, "SCHEMA_DRIFT")

    seen: set[str] = set()
    for number, row in enumerate(rows, start=2):
        order_id = row.get("order_id", "").strip()
        if not order_id:
            errors.append(f"row {number}: order_id is required")
        elif order_id in seen:
            errors.append(f"row {number}: duplicate order_id {order_id}")
        seen.add(order_id)
        if not row.get("customer_id", "").strip():
            errors.append(f"row {number}: customer_id is required")
        try:
            amount = float(row.get("amount", ""))
            if amount < 0:
                errors.append(f"row {number}: amount cannot be negative")
        except ValueError:
            errors.append(f"row {number}: amount must be numeric")
        if len(row.get("order_date", "")) != 10:
            errors.append(f"row {number}: order_date must use YYYY-MM-DD")
    return ValidationReport(not errors, rows, errors, "DATA_QUALITY" if errors else None)
