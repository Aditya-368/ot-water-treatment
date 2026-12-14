#!/usr/bin/env python3
"""
Offline consolidation of AquaShield lab results.

Collect every learner's results file (each grader writes ~/results/<id>.json;
students hand them in by USB / upload / shared folder), drop them in one
directory, and run:

    python3 merge_results.py /path/to/collected [-o out_dir]

It verifies each file's cohort signature, de-duplicates by student (latest run
wins), prints a ranked table, and writes leaderboard.csv + leaderboard.json.

This needs no running scoring server — it is the offline fallback for the
"local file + auto-post" model, and it produces the same consolidated list.

Set COHORT_SECRET to the value the graders used (default matches grade.py).
"""
import argparse
import csv
import hashlib
import hmac
import json
import os
import sys
from pathlib import Path

COHORT_SECRET = os.environ.get("COHORT_SECRET", "aquashield-default-cohort-secret")

MODULES = {1: 100, 2: 100, 3: 150, 4: 200, 5: 200,
           6: 250, 7: 250, 8: 200, 9: 200, 10: 350}
TOTAL = sum(MODULES.values())


def canonical(payload):
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()


def verify(payload):
    body = dict(payload)
    sig = body.pop("signature", None)
    if not sig:
        return False
    expected = hmac.new(COHORT_SECRET.encode(), canonical(body), hashlib.sha256).hexdigest()
    return hmac.compare_digest(str(sig), expected)


def solved_from(payload):
    s = set()
    for m, info in (payload.get("modules") or {}).items():
        if info.get("passed"):
            s.add(int(m))
    for m in payload.get("solved", []) or []:
        s.add(int(m))
    return {m for m in s if m in MODULES}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Consolidate AquaShield lab result files")
    ap.add_argument("indir", help="directory containing collected *.json result files")
    ap.add_argument("-o", "--out", default=".", help="output directory (default: current)")
    args = ap.parse_args(argv)

    indir = Path(args.indir)
    if not indir.is_dir():
        print(f"error: {indir} is not a directory", file=sys.stderr)
        return 2

    best = {}  # student_id -> (payload, verified)
    skipped = []
    for f in sorted(indir.glob("*.json")):
        try:
            payload = json.loads(f.read_text())
            sid = str(payload["student_id"]).strip()
            assert sid
        except Exception as e:  # noqa: BLE001
            skipped.append((f.name, str(e)))
            continue
        ts = payload.get("timestamp", "")
        if sid not in best or ts > best[sid][0].get("timestamp", ""):
            best[sid] = (payload, verify(payload))

    rows = []
    for sid, (payload, ok) in best.items():
        solved = solved_from(payload)
        rows.append({
            "student_id": sid,
            "score": sum(MODULES[m] for m in solved),
            "solved": sorted(solved),
            "solved_count": len(solved),
            "verified": ok,
            "updated": payload.get("timestamp", ""),
        })
    rows.sort(key=lambda r: (-r["score"], r["updated"] or "9999"))
    for i, r in enumerate(rows):
        r["rank"] = i + 1

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "leaderboard.json").write_text(json.dumps(
        {"total_points": TOTAL, "num_students": len(rows), "leaderboard": rows}, indent=2))
    with (out / "leaderboard.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        header = ["rank", "student_id", "score", "max_score", "solved_count", "verified", "last_update"]
        header += [f"M{m}" for m in sorted(MODULES)]
        w.writerow(header)
        for r in rows:
            w.writerow([r["rank"], r["student_id"], r["score"], TOTAL, r["solved_count"],
                        "yes" if r["verified"] else "no", r["updated"]]
                       + [1 if m in r["solved"] else 0 for m in sorted(MODULES)])

    # console table
    print(f"\nConsolidated {len(rows)} students (max {TOTAL})  "
          f"[{sum(1 for r in rows if r['verified'])} signed / "
          f"{sum(1 for r in rows if not r['verified'])} unverified]\n")
    print(f"{'#':>2}  {'student':<16}{'score':>6}  {'solved':>7}  verified  modules")
    for r in rows:
        mods = " ".join(f"M{m}" for m in r["solved"])
        print(f"{r['rank']:>2}  {r['student_id']:<16}{r['score']:>6}  {r['solved_count']:>4}/10  "
              f"{'signed' if r['verified'] else '  --  ':>8}  {mods}")
    if skipped:
        print("\nskipped files:")
        for name, why in skipped:
            print(f"  - {name}: {why}")
    print(f"\nwrote {out/'leaderboard.csv'} and {out/'leaderboard.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
