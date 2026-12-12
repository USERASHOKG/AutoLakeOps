import argparse
import json
from pathlib import Path
from .pipeline import Pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="AutoLakeOps pipeline operations CLI")
    sub = parser.add_subparsers(dest="command", required=True)
    process = sub.add_parser("process")
    process.add_argument("input_file", type=Path)
    process.add_argument("--workdir", type=Path, default=Path(".runtime"))
    benchmark = sub.add_parser("benchmark")
    benchmark.add_argument("--workdir", type=Path, default=Path(".runtime"))
    args = parser.parse_args()
    if args.command == "process":
        result = Pipeline(args.workdir).process(args.input_file)
        print(json.dumps(result.as_dict(), indent=2))
        return
    cases = ["valid_orders.csv", "invalid_orders.csv", "schema_drift_orders.csv"]
    root = Path(__file__).resolve().parents[2] / "sample_data"
    results = [Pipeline(args.workdir).process(root / case).status for case in cases]
    automated = sum(status in {"SUCCEEDED", "QUARANTINED"} for status in results)
    print(json.dumps({"scenarios": len(results), "automated": automated, "automation_coverage": automated / len(results)}, indent=2))
