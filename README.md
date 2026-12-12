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

## 5. Interview preparation

### Q1. Explain the project in one minute.

**Answer:** AutoLakeOps is an event-driven order-data pipeline. A file enters a raw landing zone, then Python validation checks its schema and data quality. Valid records are transformed into a curated dataset; invalid records are moved to quarantine. Every failure creates a structured incident. The operations controller applies safe, bounded remediation such as retrying transient failures or escalating deterministic data issues. The local version models S3 with the filesystem, while Terraform, Lambda, CloudWatch, and a PySpark adapter show how the design maps to AWS.

### Q2. Why do you quarantine bad files instead of deleting them?

**Answer:** Quarantine preserves the original input for auditability, debugging, replay, and producer feedback. Deleting the file would make root-cause analysis and recovery harder. It also prevents invalid records from entering the curated zone.

### Q3. How do you distinguish a retryable failure from a data-quality failure?

**Answer:** A transient infrastructure or processing error may succeed on a later attempt, so it receives bounded retries with exponential backoff. Schema drift, missing required fields, duplicate IDs, and invalid amounts are deterministic input errors; retrying the same file cannot fix them. Those files are quarantined and escalated with clear validation details.

### Q4. How would you make the pipeline idempotent in AWS?

**Answer:** I would use the S3 object key plus version ID or event ID as an idempotency key. Before processing, the consumer would check a DynamoDB processing-state table. A conditional write would claim the event exactly once, and the state would move through `RECEIVED`, `PROCESSING`, `SUCCEEDED`, or `FAILED`. Output paths would also be deterministic so reprocessing does not create ambiguous duplicates.

### Q5. What would you monitor?

**Answer:** I would monitor successful and failed runs, processing duration, input and output row counts, quarantine count, retry count, manual-escalation count, and data-quality failure types. I would create CloudWatch alarms for sustained failure rate, high processing latency, a growing quarantine backlog, and repeated retries.

### Q6. How would you scale this design for large files?

**Answer:** I would use Glue or Spark with partitioned Parquet rather than repeatedly processing CSV. I would partition by a useful query field such as order month, avoid collecting data on the driver, use predicate pushdown, and size workers based on measured workload. S3 would remain the durable storage layer, and Athena could query curated partitions.

### Q7. What security controls would you add before production?

**Answer:** I would use least-privilege IAM roles, S3 block-public-access, bucket encryption with KMS where required, TLS-only bucket policies, private networking for compute, Secrets Manager for credentials, CloudTrail auditing, log redaction, and separate deployment roles for CI/CD. Terraform state would be stored remotely with locking and restricted access.

### Q8. How does the project support the target of 70–85% L1 automation?

**Answer:** I would measure it instead of claiming it. Each incident in a representative catalog would be classified as automatically resolved or manually escalated. The automation coverage would be `automatically resolved incidents / total incidents`. The current repository demonstrates the automation mechanisms; a larger benchmark should be added before reporting a production-style percentage.

### Q9. What is one limitation of the current implementation?

**Answer:** The local version uses CSV and a JSONL incident file, so it is not yet a production distributed system. It is intentionally a testable reference implementation. The next production steps would be S3 event deduplication, DynamoDB incident state, real Glue orchestration, CloudWatch metrics, stronger IAM, and integration tests using AWS mocks or a test account.

### Q10. What did you personally build?

**Answer:** I designed the data contract, implemented validation and transformation logic in Python, created quarantine and incident workflows, added bounded remediation behavior, wrote tests, and prepared the Terraform, Lambda, Glue, Docker, and CI/CD structure. I can explain each trade-off and demonstrate the valid, invalid, and schema-drift flows locally.

## 6. Useful files

- `src/autolakeops/quality.py` — schema and data-quality rules
- `src/autolakeops/transform.py` — normalization and derived fields
- `src/autolakeops/pipeline.py` — orchestration and quarantine behavior
- `src/autolakeops/incidents.py` — incident records and remediation policy
- `src/autolakeops/spark_job.py` — optional PySpark/Glue adapter
- `terraform/` — AWS infrastructure starting point
- `docs/runbook.md` — operational recovery steps
