# AutoLakeOps

**Intelligent AWS Data Pipeline and L1 Operations Automation Platform**  
Built by **Ashok G.**

AutoLakeOps validates order files, detects schema and data-quality issues, transforms valid records, quarantines bad files, and records operational incidents.

## Highlights

- Python ingestion and transformation
- PySpark/AWS Glue adapter
- Schema-drift and data-quality validation
- Curated and quarantine data zones
- Retry, remediation, and escalation logic
- Terraform scaffolding for AWS S3 and CloudWatch
- Lambda ingestion handler and GitHub Actions CI

## Run locally

```bash
git clone https://github.com/USERASHOKG/AutoLakeOps.git
cd AutoLakeOps
python -m venv .venv
```

Activate the environment:

```bash
# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS/Linux
source .venv/bin/activate
```

Install and test:

```bash
pip install -e ".[dev]"
pytest -q
```

## Try the pipeline

```bash
python -m autolakeops.cli process sample_data/valid_orders.csv --workdir .runtime
python -m autolakeops.cli process sample_data/invalid_orders.csv --workdir .runtime
python -m autolakeops.cli process sample_data/schema_drift_orders.csv --workdir .runtime
python -m autolakeops.cli benchmark --workdir .runtime
```

Generated files:

```text
.runtime/curated/          Valid transformed data
.runtime/quarantine/       Invalid or schema-drift files
.runtime/incidents.jsonl   Structured operational incidents
```

## Architecture

```text
Input file → Validation → Transformation → Curated data
                    ↘ Quarantine → Incident → Retry or escalation
```

The local filesystem models S3 zones. AWS deployment scaffolding is available in `terraform/`, `lambda/`, and `src/autolakeops/spark_job.py`.

See [docs/architecture.md](docs/architecture.md) and [docs/runbook.md](docs/runbook.md) for design and operations details.
