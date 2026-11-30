"""Run the synthetic claims through a running extraction service and score the results.

Start the service with no LLM key so the worst case (OCR + regex fallback) is measured:
    HF_API_KEY= uvicorn main:app --port 5000
Then, from Python-Service/benchmarks:
    python generate_samples.py && python run_benchmark.py
"""
import json
import os
import re
import statistics as st
import time

import httpx

URL = os.environ.get("EXTRACT_URL", "http://localhost:5000/extract")
HERE = os.path.dirname(os.path.abspath(__file__))
FIELDS = ["policy_number", "patient_name", "hospital_name", "admission_date",
          "discharge_date", "claimed_amount", "final_bill_amount", "bill_number"]


def norm(v):
    return str(v).replace(",", "").strip().lower() if v is not None else ""


def name_norm(s):
    s = re.sub(r"[^a-z0-9 ]", " ", (s or "").strip().lower())
    return re.sub(r"\s+", " ", s).strip()


def same_entity(left, right):
    """Python port of RuleEngineServiceImpl.likelySameEntity (RULE_005)."""
    a, b = name_norm(left), name_norm(right)
    if not a or not b:
        return False
    if a == b or a in b or b in a:
        return True
    ta, tb = set(a.split()), set(b.split())
    common = len(ta & tb)
    return (common >= 2 and common / min(len(ta), len(tb)) >= 0.8) or \
           (common >= 3 and common / max(len(ta), len(tb)) >= 0.6)


def main():
    truth = json.load(open(os.path.join(HERE, "truth.json")))
    correct, times, caught, false_flags = 0, [], 0, 0
    for t in truth:
        cid = t["claim_id"]
        body = {"claim_id": cid, "documents": [
            {"type": "CLAIM_FORM", "path": os.path.join(HERE, "docs", f"{cid}_form.pdf")},
            {"type": "DISCHARGE_SUMMARY_AND_FINAL_BILL", "path": os.path.join(HERE, "docs", f"{cid}_bill.png")},
        ]}
        start = time.perf_counter()
        data = httpx.post(URL, json=body, timeout=120).json().get("data") or {}
        times.append(time.perf_counter() - start)
        for field in FIELDS:
            expected, got = norm(t["expect"][field]), norm(data.get(field))
            correct += bool(got) and (got == expected or expected in got)
        flagged = not same_entity(data.get("claim_form_patient_name"), data.get("combined_patient_name"))
        if t["mismatch"]:
            caught += flagged
        else:
            false_flags += flagged
    planted = sum(t["mismatch"] for t in truth)
    print(f"claims: {len(truth)}")
    print(f"field accuracy: {correct}/{len(truth) * len(FIELDS)} = {100 * correct / (len(truth) * len(FIELDS)):.1f}%")
    print(f"time per claim: median {st.median(times):.2f}s, max {max(times):.2f}s")
    print(f"planted name mismatches caught: {caught}/{planted}")
    print(f"clean claims sent to manual review: {false_flags}/{len(truth) - planted}")


if __name__ == "__main__":
    main()
