# Operations Runbook

## Schema drift

1. Confirm the file in the quarantine prefix.
2. Compare its header with `EXPECTED_COLUMNS`.
3. Update the contract only after producer approval.
4. Replay the file after validation.

## Transient processing failure

The controller retries bounded transient failures with exponential backoff. If all retries fail, the incident becomes `MANUAL_INTERVENTION_REQUIRED`.

## Data-quality failure

Do not retry invalid records. Inspect the validation errors, correct the source file, and replay it. The original file remains in quarantine for auditability.
