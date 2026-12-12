# AutoLakeOps

**Intelligent AWS Data Pipeline and L1 Operations Automation Platform**  
Built by **Ashok G.**

AutoLakeOps is an event-oriented data pipeline that validates order files, detects schema and data-quality issues, transforms valid records, quarantines bad files, and records operational incidents. It is designed around a simple goal: automate repeatable L1 actions while escalating uncertain or unsafe failures to an engineer.

## 1. Architecture at a glance

```text
             ┌──────────────┐
             │ Input CSV/JSON│
             └──────┬───────┘
                    │ S3 event / local CLI
                    v
             ┌──────────────┐
             │ Raw landing  │  S3 raw/ prefix
             └──────┬───────┘
                    v
             ┌──────────────┐       invalid
             │ Validation   │────────────────────┐
             │ schema + DQ  │                    v
             └──────┬───────┘             ┌─────────────┐
                    │ valid               │ Quarantine  │
                    v                      └──────┬──────┘
             ┌──────────────┐                      v
             │ Transform    │              ┌─────────────┐
             │ Python/Spark │              │ Incident log │
             └──────┬───────┘              └──────┬──────┘
                    v                              v
             ┌──────────────┐              ┌─────────────┐
             │ Curated data │              │ Remediation │
             │ S3 curated/  │              │ or escalate │
             └──────────────┘              └─────────────┘
```

### Production AWS mapping

| Concern | AWS component | Repository component |
|---|---|---|
| Raw and curated storage | Amazon S3 | `.runtime/curated` and `.runtime/quarantine` |
| File event | S3 notification/EventBridge | `lambda/ingestion_handler.py` |
| Processing | AWS Glue with PySpark | `src/autolakeops/spark_job.py` |
| Monitoring | CloudWatch Logs and alarms | `terraform/main.tf` |
| Infrastructure | Terraform | `terraform/` |
| CI checks | GitHub Actions | `.github/workflows/ci.yml` |
| Incident state | DynamoDB or an incident API in production | `.runtime/incidents.jsonl` locally |

The local implementation intentionally uses the filesystem so the complete workflow can be tested without AWS charges. The AWS directories provide the deployment direction; IAM policies, encryption, networking, Glue jobs, and production alert integrations should be hardened before a real deployment.

## 2. End-to-end data flow

1. A producer uploads an order file to the raw landing area.
2. An S3 event invokes the ingestion handler.
3. The validator checks required columns, unexpected columns, duplicate IDs, null identifiers, numeric amounts, negative amounts, and date format.
4. Valid records are normalized: strings are trimmed, currency is uppercased, amount is formatted, and `order_month` is derived.
5. The transformed result is written to the curated zone for downstream analytics.
6. Invalid files are copied to quarantine instead of being silently discarded.
7. A structured incident is written with a failure type, severity, status, details, and recommended automated action.
8. Retryable failures use bounded retries with exponential backoff. Deterministic data errors are quarantined and escalated because retrying the same bad input will not fix it.

## 3. Important design decisions

### Idempotency

The input filename maps to a deterministic curated output filename. In a production version, I would add an object-version or event ID table to prevent duplicate event delivery from processing the same object more than once.

### Safe automation boundaries

Automation should handle predictable actions such as validation, quarantine, bounded retry, and incident creation. It should not automatically modify source data or repeatedly retry deterministic failures. This prevents retry storms and preserves a clear manual handoff.

### Data quality before transformation

Validation happens before transformation so bad data does not contaminate the curated zone. Quarantine preserves the original input for debugging, replay, and auditability.

### Observability

Every failure has a type, severity, status, retry count, action, and timestamps. In AWS, these fields would be emitted as structured CloudWatch logs and metrics such as `pipeline_success_count`, `quarantine_count`, and `manual_escalation_count`.

### Cost awareness

S3, Lambda, and Glue are suitable for event-driven workloads, but Glue startup time and repeated scans can be expensive. For larger datasets, I would use partitioned Parquet, incremental processing, Athena partition pruning, and workload-specific Glue sizing.

## 4. Run locally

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

Run the examples:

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

## 5. Design FAQ

This section explains the design in plain language. The local repository is a testable reference implementation; the AWS replacements are described where they matter.

### What happens when a file arrives?

The pipeline treats the file as raw input, validates its contract, and only then transforms it. A valid order is normalized and written to the curated area. A file with missing columns, unexpected columns, duplicate IDs, invalid amounts, or invalid dates is copied to quarantine and reported as an incident.

### Why quarantine instead of delete invalid files?

Quarantine keeps the original file available for debugging, replay, producer feedback, and audit review. It also prevents bad records from entering the curated dataset. In an AWS deployment, the quarantine area would be an S3 prefix with suitable retention and access controls.

### Which failures should be retried?

Temporary processing or input-read failures may succeed later, so the pipeline uses a bounded retry count and exponential backoff. Data-contract failures are deterministic: retrying the same bad file will not fix it. Those files are quarantined and escalated instead of causing a retry loop.

### How would duplicate S3 events be handled?

The local version uses deterministic output names. For production, I would use the S3 object key plus version ID or event ID as an idempotency key, store processing state in DynamoDB, and use conditional writes for `RECEIVED`, `PROCESSING`, `SUCCEEDED`, and `FAILED` transitions.

### What information would operations monitor?

Useful signals include successful and failed runs, processing duration, input and output row counts, quarantine backlog, retry count, and manual escalations. CloudWatch logs, metrics, and alarms would make these signals visible in AWS.

### How would this handle larger datasets?

The local CSV engine is intended for demonstration and testing. For larger workloads, AWS Glue/PySpark would process partitioned Parquet files, avoid collecting data on the driver, use predicate pushdown, and write partitions that Athena can query efficiently. Worker size and job frequency would be chosen from measured workload and cost data.

### What would be secured before production?

I would add least-privilege IAM roles, S3 block-public-access, encryption, TLS-only bucket policies, private networking where needed, secret management, CloudTrail auditing, log redaction, and separate CI/CD deployment roles. Terraform state would use a protected remote backend with locking.

### What does the current version intentionally not claim?

The repository does not claim production AWS execution or a measured 70–85% automation rate. It demonstrates the validation, quarantine, incident, and bounded-remediation mechanisms locally. A production benchmark would classify a representative incident catalog as automatically resolved or manually escalated and report the measured ratio.

## 6. Useful files

- `src/autolakeops/quality.py` — schema and data-quality rules
- `src/autolakeops/transform.py` — normalization and derived fields
- `src/autolakeops/pipeline.py` — orchestration and quarantine behavior
- `src/autolakeops/incidents.py` — incident records and remediation policy
- `src/autolakeops/spark_job.py` — optional PySpark/Glue adapter
- `terraform/` — AWS infrastructure starting point
- `docs/runbook.md` — operational recovery steps
