import csv
import json
from datetime import datetime
from pathlib import Path

# Get the project root directory
ROOT = Path(__file__).resolve().parent.parent

# Read audit log from project root
LOG = ROOT / "audit.log"

# Save report inside the data folder
OUTPUT = ROOT / "data" / "prompt_usage.csv"


def main():

    if not LOG.exists():
        print("No audit log found.")
        return

    records = []

    for line in LOG.read_text(encoding="utf-8").splitlines():

        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue

        input_tokens = row.get("input_tokens", 0)
        output_tokens = row.get("output_tokens", 0)

        records.append({
            "timestamp": datetime.fromtimestamp(
                row["time"]
            ).isoformat(timespec="seconds"),

            "response_type": row.get("kind", ""),

            "input_tokens": input_tokens,

            "output_tokens": output_tokens,

            "cached_tokens": row.get("cached_tokens", 0),

            "total_tokens": input_tokens + output_tokens
        })

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT.open("w", newline="", encoding="utf-8") as f:

        writer = csv.DictWriter(
            f,
            fieldnames=[
                "timestamp",
                "response_type",
                "input_tokens",
                "output_tokens",
                "cached_tokens",
                "total_tokens"
            ]
        )

        writer.writeheader()
        writer.writerows(records)

    print(f"Saved {len(records)} records to {OUTPUT}")


if __name__ == "__main__":
    main()