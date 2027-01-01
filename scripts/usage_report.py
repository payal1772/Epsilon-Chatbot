"""Report token use from the audit log:  python -m scripts.usage_report

Prints a daily summary and saves two CSV files in data/: one per day and one per request.
"""
import csv
from collections import Counter, defaultdict
from datetime import datetime

from epsilon import audit, config

TOKENS = ("input_tokens", "cached_tokens", "output_tokens")
DAY_FIELDS = ("date", "questions", "model_calls") + TOKENS
REQUEST_FIELDS = ("timestamp", "response_type", "input_tokens", "output_tokens",
                  "cached_tokens", "total_tokens")


def by_request(entries):
    for e in entries:
        tokens = {key: e.get(key, 0) for key in TOKENS}
        yield {"timestamp": datetime.fromtimestamp(e["time"]).isoformat(timespec="seconds"),
               "response_type": e.get("kind", ""),
               **tokens,
               "total_tokens": tokens["input_tokens"] + tokens["output_tokens"]}


def by_day(entries):
    days = defaultdict(Counter)
    for e in entries:
        day = days[datetime.fromtimestamp(e["time"]).date().isoformat()]
        day["questions"] += 1
        day["model_calls"] += "input_tokens" in e
        for key in TOKENS:
            day[key] += e.get(key, 0)
    return [{"date": date, **{k: d[k] for k in DAY_FIELDS[1:]}} for date, d in sorted(days.items())]


def save_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {len(rows)} rows to {path.relative_to(config.ROOT)}")


def main():
    if not config.AUDIT_LOG.exists():
        print("No questions logged yet.")
        return
    entries = list(audit.read())
    days = by_day(entries)

    print(f"{'Date':<12}{'Questions':>10}{'Model calls':>13}{'Input':>12}{'Cached':>12}{'Output':>10}")
    for d in days:
        print(f"{d['date']:<12}{d['questions']:>10}{d['model_calls']:>13}"
              f"{d['input_tokens']:>12,}{d['cached_tokens']:>12,}{d['output_tokens']:>10,}")
    print()
    save_csv(config.USAGE_BY_DAY, DAY_FIELDS, days)
    save_csv(config.USAGE_BY_REQUEST, REQUEST_FIELDS, list(by_request(entries)))


if __name__ == "__main__":
    main()
