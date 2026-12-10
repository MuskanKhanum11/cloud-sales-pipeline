"""Runs the pipeline on a CSV on your laptop. No Azure needed.

    python scripts/run_local.py data/sample_sales.csv
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline.process import process_csv_bytes  # noqa: E402
from pipeline.summary import build_summary  # noqa: E402

if len(sys.argv) != 2:
    sys.exit("Usage: python scripts/run_local.py <path-to-csv>")

result = process_csv_bytes(Path(sys.argv[1]).read_bytes())
out = Path("out")
out.mkdir(exist_ok=True)
result.clean.to_csv(out / "clean.csv", index=False)
result.rejected.to_csv(out / "rejected.csv", index=False)
(out / "summary.json").write_text(json.dumps(build_summary(result.clean), indent=2))

print("\nQuality report")
for key, value in result.stats.items():
    print(f"  {key:15} {value}")
print("\nWhy rows were rejected:")
for reason, count in result.rejected["reason"].value_counts().items():
    print(f"  {count:3}  {reason}")
print("\nFiles written to the 'out' folder: clean.csv, rejected.csv, summary.json")
