"""Score the assistant on tests/questions.csv:  python run_eval.py  (calls OpenAI)."""
import csv
import statistics
import sys
import time

from dotenv import load_dotenv

import Assistant
from Catalog import ROOT, Catalog


def main():
    load_dotenv()
    if Assistant.get_client() is None:
        sys.exit("Set AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_API_KEY in .env first.")
    catalog = Catalog()
    with (ROOT / "tests" / "questions.csv").open(encoding="utf-8-sig", newline="") as f:
        cases = [r for r in csv.DictReader(f) if not r["question"].startswith("#")]
    if not cases:
        sys.exit("Add questions to tests/questions.csv first.")

    found = []      # results for questions that have an answer
    refused = []    # results for questions that have none
    times = []
    for case in cases:
        start = time.perf_counter()
        reply, info = Assistant.respond([{"role": "user", "content": case["question"]}], catalog)
        times.append(time.perf_counter() - start)
        expected = (case["expected"] or "").strip()
        if expected.lower() == "not_found":
            ok = reply == Assistant.NOT_FOUND
            refused.append(ok)
        else:
            top = {n.lower() for n in info["matched"][:3]}
            ok = any(e.strip().lower() in top for e in expected.split(";"))
            found.append(ok)
        if not ok:
            print(f"MISS: {case['question']}\n  got: {info['matched'][:3] or reply}")

    for label, results in (("Correct column in top 3", found), ("Correct 'not found'", refused)):
        if results:
            print(f"{label}: {sum(results)}/{len(results)} ({100 * sum(results) / len(results):.0f}%)")
    print(f"Typical reply time: {statistics.median(times):.1f}s")


if __name__ == "__main__":
    main()