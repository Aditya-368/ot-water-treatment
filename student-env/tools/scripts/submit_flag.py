#!/usr/bin/env python3
"""
Record a typed answer for a knowledge module so the grader picks it up.

    submit 2 3          # Module 2 answer = 3
    submit 7 0x06       # Module 7 answer = 0x06

Answers are stored in ~/answers.txt as "m<module>=<answer>". The `grade`
command reads them automatically. With --post, the answer is also sent to the
scoring server's typed-flag endpoint (useful if you run the CTF-style flow).
"""
import argparse
import os
import sys
from pathlib import Path

SCORING_URL = os.environ.get("SCORING_URL", "http://172.28.0.99:5000").rstrip("/")
STUDENT_ID = os.environ.get("STUDENT_ID") or os.uname().nodename
ANSWERS = Path.home() / "answers.txt"


def load():
    d = {}
    if ANSWERS.exists():
        for line in ANSWERS.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                d[k.strip().lower()] = v.strip()
    return d


def save(d):
    ANSWERS.write_text("".join(f"{k}={v}\n" for k, v in sorted(d.items())))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Record a typed answer for a lab module")
    ap.add_argument("module", type=int, help="module number (e.g. 2 or 7)")
    ap.add_argument("answer", help="your answer (e.g. 3 or 0x06)")
    ap.add_argument("--post", action="store_true", help="also POST to the scoring server")
    args = ap.parse_args(argv)

    d = load()
    d[f"m{args.module}"] = args.answer
    save(d)
    print(f"recorded m{args.module}={args.answer} -> {ANSWERS}")
    print("run `grade` when you are ready to be assessed.")

    if args.post:
        try:
            import requests
            r = requests.post(f"{SCORING_URL}/api/submit-flag",
                              json={"student_id": STUDENT_ID, "module": args.module,
                                    "flag": args.answer}, timeout=5)
            print(f"server: {r.json().get('message', r.status_code)}")
        except Exception as e:  # noqa: BLE001
            print(f"(could not reach scoring server: {e})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
