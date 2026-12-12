# AutoLakeOps

**Intelligent AWS Data Pipeline and L1 Operations Automation Platform**

Built by **Ashok G.**

AutoLakeOps is a cloud-native data platform reference implementation that ingests order data, validates schemas and quality rules, quarantines bad files, transforms valid records, and automates common L1 pipeline operations. The repository runs locally with Python and includes AWS/Terraform deployment scaffolding for S3, Lambda, CloudWatch, and AWS Glue.

## What it demonstrates

- Python-first ingestion, validation, transformation, and incident management
- PySpark-compatible transformation logic for AWS Glue migration
- Schema-drift and data-quality detection
- Idempotent processing and quarantine workflows
- Exponential-backoff retry policy and safe remediation rules
- Incident lifecycle tracking with manual-escalation boundaries
- Terraform/IaC structure for AWS resources
- GitHub Actions CI checks

## Quick start

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e '.[dev]'
pytest -q
python -m autolakeops.cli process sample_data/valid_orders.csv --workdir .runtime
python -m autolakeops.cli process sample_data/schema_drift_orders.csv --workdir .runtime
python -m autolakeops.cli benchmark --workdir .runtime
```

The CLI writes processed records to `.runtime/curated`, invalid inputs to `.runtime/quarantine`, and operational incidents to `.runtime/incidents.jsonl`.

## Architecture

```text
Input files -> Raw landing -> Schema/DQ validation -> PySpark-style transform
                                      |                     |
                                      v                     v
                               Quarantine zone       Curated data zone
                                      |
                                      v
                           Incident + remediation controller
                                      |
                         retry / resolve / manual escalation
```

See [docs/architecture.md](docs/architecture.md) and [docs/runbook.md](docs/runbook.md).

## AWS direction

The local engine is deliberately deterministic and inexpensive for development. The `terraform/` directory provisions the platform boundary, while `lambda/` contains the event-handler entry point and `src/autolakeops/spark_job.py` contains the Glue/PySpark adapter. Review and customize IAM policies, retention, encryption, and networking before production use.

## Developer

**Ashok G.** — Python, AWS, PySpark, Terraform, CI/CD, and intelligent automation.
