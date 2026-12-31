"""Show tokens used per day and save them to CSV:  python usage_report.py"""
import csv
import json
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parent
LOG = ROOT / "audit.log"
OUTPUT = ROOT /"data"/ "usage_report.csv"
KEYS = ("questions", "model_calls", "input_tokens", "cached_tokens", "output_tokens")


def main():
    if not LOG.exists():
        print("No questions logged yet.")
        return
    days = defaultdict(Counter)
    for line in LOG.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        day = days[date.fromtimestamp(row["time"]).isoformat()]
        day["questions"] += 1
        day["model_calls"] += "input_tokens" in row
        for key in ("input_tokens", "cached_tokens", "output_tokens"):
            day[key] += row.get(key, 0)

    print(f"{'Date':<12}{'Questions':>10}{'Model calls':>13}{'Input':>12}{'Cached':>12}{'Output':>10}")
    for name, d in sorted(days.items()):
        print(f"{name:<12}{d['questions']:>10}{d['model_calls']:>13}"
              f"{d['input_tokens']:>12,}{d['cached_tokens']:>12,}{d['output_tokens']:>10,}")

    with OUTPUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("date",) + KEYS)
        for name, d in sorted(days.items()):
            writer.writerow([name] + [d[k] for k in KEYS])
    print(f"\nSaved to {OUTPUT.name}")


if __name__ == "__main__":
    main()