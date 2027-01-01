"""Score the assistant on tests/questions.csv:  python -m scripts.run_eval  (calls OpenAI)."""
import csv
import statistics
import sys
import time

from epsilon import config
from epsilon.catalog.catalog import Catalog
from epsilon.chat import llm, replies, service


def main():
    if llm.get_client() is None:
        sys.exit("Set AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_API_KEY in .env first.")
    catalog = Catalog()
    with config.QUESTIONS.open(encoding="utf-8-sig", newline="") as f:
        cases = [r for r in csv.DictReader(f) if not r["question"].startswith("#")]
    if not cases:
        sys.exit("Add questions to tests/questions.csv first.")

    found = []      # results for questions that have an answer
    refused = []    # results for questions that have none
    times = []
    for case in cases:
        start = time.perf_counter()
        reply, info = service.respond([{"role": "user", "content": case["question"]}], catalog)
        times.append(time.perf_counter() - start)
        expected = (case["expected"] or "").strip()
        if expected.lower() == "not_found":
            ok = reply == replies.NOT_FOUND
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