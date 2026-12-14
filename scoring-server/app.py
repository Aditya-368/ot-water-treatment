#!/usr/bin/env python3
"""
OT Water Treatment Lab - Consolidation / scoring server.

Primary role: aggregate the signed results that each learner's `grade` command
auto-posts, into one consolidated per-student x per-module completion matrix,
with a CSV export for the instructor.

It also keeps a typed-flag endpoint (/api/submit-flag) for the optional
CTF-style flow, using a corrected, observable answer key.

Everything is stored in /data so it survives container restarts.
"""
import csv
import hashlib
import hmac
import io
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, render_template, request, jsonify, Response, url_for
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

COHORT_SECRET = os.environ.get("COHORT_SECRET", "aquashield-default-cohort-secret")
RESET_SECRET = os.environ.get("RESET_SECRET", "instructor_reset_2024")

# Canonical lab definition (must match grade.py).
MODULES = {
    1:  ("Network Recon",               100),
    2:  ("Protocol Identification",     100),
    3:  ("Register Mapping",            150),
    4:  ("Pump Manipulation",           200),
    5:  ("Emergency Shutdown",          200),
    6:  ("Chemical Dosing Sabotage",    250),
    7:  ("Stealthy Register Tampering", 250),
    8:  ("Intrusion Detection (Coils)", 200),
    9:  ("Intrusion Detection (Regs)",  200),
    10: ("Incident Response",           350),
}
POINTS = {m: p for m, (t, p) in MODULES.items()}
TITLES = {m: t for m, (t, p) in MODULES.items()}
TOTAL_POINTS = sum(POINTS.values())  # 2000

# Corrected, observable answer key for the optional typed-flag (CTF) flow.
# Auto-only modules (4, 8, 9) are graded by the `grade` command, not typed.
CTF_ANSWERS = {
    1:  {"172.28.0.10", "127.0.0.1"},
    2:  {"3"},
    3:  {"31337"},
    5:  {"99"},        # alarm code after emergency shutdown (R17)
    6:  {"2"},         # alarm code: chlorine out of range (R17)
    7:  {"0x06", "6"},
    10: {"0_45_40"},
}
AUTO_ONLY = {4, 8, 9}

DATA_DIR = Path(os.environ.get("DATA_DIR", "/data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
STORE_FILE = DATA_DIR / "store.json"

# student_id -> {"grader": <payload|None>, "typed": {module:iso_ts},
#                "verified": bool, "updated": iso}
store = {}


def load_store():
    global store
    if STORE_FILE.exists():
        try:
            store = json.loads(STORE_FILE.read_text())
        except Exception:  # noqa: BLE001
            store = {}


def save_store():
    try:
        STORE_FILE.write_text(json.dumps(store, indent=2))
    except Exception as e:  # noqa: BLE001
        print(f"save error: {e}", flush=True)


def _canonical(payload):
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()


def verify_signature(payload):
    body = dict(payload)
    sig = body.pop("signature", None)
    if not sig:
        return False
    expected = hmac.new(COHORT_SECRET.encode(), _canonical(body), hashlib.sha256).hexdigest()
    return hmac.compare_digest(str(sig), expected)


def solved_for(entry):
    """Union of modules solved via the grader payload and via typed flags."""
    solved = set()
    g = entry.get("grader")
    if g:
        for m, info in g.get("modules", {}).items():
            if info.get("passed"):
                solved.add(int(m))
    solved |= {int(m) for m in entry.get("typed", {}).keys()}
    return solved


def score_for(entry):
    return sum(POINTS[m] for m in solved_for(entry) if m in POINTS)


def ranked():
    rows = []
    for sid, entry in store.items():
        solved = solved_for(entry)
        rows.append({
            "student_id": sid,
            "score": score_for(entry),
            "solved": sorted(solved),
            "solved_count": len(solved),
            "verified": bool(entry.get("verified", False)),
            "updated": entry.get("updated", ""),
        })
    rows.sort(key=lambda r: (-r["score"], r["updated"] or "9999"))
    for i, r in enumerate(rows):
        r["rank"] = i + 1
    return rows


# --------------------------------------------------------------------------- #
# Routes                                                                        #
# --------------------------------------------------------------------------- #
@app.route("/")
def index():
    return render_template("index.html",
                           modules=MODULES, points=POINTS, total_points=TOTAL_POINTS,
                           rows=ranked(), num_students=len(store))


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "students": len(store)})


@app.route("/api/result", methods=["POST"])
def api_result():
    """Accept a signed grader result and upsert it (latest run wins)."""
    payload = request.get_json(silent=True) or {}
    sid = str(payload.get("student_id", "")).strip()
    if not sid:
        return jsonify({"status": "error", "message": "student_id required"}), 400
    if "modules" not in payload:
        return jsonify({"status": "error", "message": "malformed result"}), 400

    verified = verify_signature(payload)
    entry = store.setdefault(sid, {"grader": None, "typed": {}, "verified": False, "updated": ""})
    entry["grader"] = payload
    entry["verified"] = verified
    entry["updated"] = datetime.now(timezone.utc).isoformat()
    save_store()

    rank = next((r["rank"] for r in ranked() if r["student_id"] == sid), None)
    return jsonify({"status": "ok", "verified": verified,
                    "score": score_for(entry), "rank": rank})


@app.route("/api/submit-flag", methods=["POST"])
def submit_flag():
    """Optional typed-flag (CTF) flow. Fixed contract: reads `flag`."""
    data = request.get_json(silent=True) or {}
    sid = str(data.get("student_id", "")).strip()
    try:
        module = int(data.get("module", 0))
    except (TypeError, ValueError):
        module = 0
    flag = str(data.get("flag", "")).strip()

    if not sid:
        return jsonify({"status": "error", "message": "student_id required"}), 400
    if module not in MODULES:
        return jsonify({"status": "error", "message": f"invalid module {module}"}), 400
    if module in AUTO_ONLY:
        return jsonify({"status": "auto_only",
                        "message": f"Module {module} is graded by the `grade` command, not typed."})
    if not flag:
        return jsonify({"status": "error", "message": "flag required"}), 400

    correct = flag.casefold() in {a.casefold() for a in CTF_ANSWERS.get(module, set())}
    if not correct:
        return jsonify({"status": "incorrect", "message": "Incorrect. Try again."})

    entry = store.setdefault(sid, {"grader": None, "typed": {}, "verified": False, "updated": ""})
    already = str(module) in entry["typed"]
    entry["typed"][str(module)] = datetime.now(timezone.utc).isoformat()
    entry["updated"] = datetime.now(timezone.utc).isoformat()
    save_store()
    return jsonify({
        "status": "already_solved" if already else "success",
        "message": ("Already recorded." if already
                    else f"Correct! +{POINTS[module]} pts ({TITLES[module]})"),
        "points_earned": 0 if already else POINTS[module],
        "total_points": score_for(entry),
    })


@app.route("/api/leaderboard")
def api_leaderboard():
    return jsonify({"total_points": TOTAL_POINTS, "num_students": len(store),
                    "leaderboard": ranked()})


@app.route("/api/export.csv")
def export_csv():
    buf = io.StringIO()
    w = csv.writer(buf)
    header = ["rank", "student_id", "score", "max_score", "solved_count", "verified", "last_update"]
    header += [f"M{m}" for m in sorted(MODULES)]
    w.writerow(header)
    for r in ranked():
        row = [r["rank"], r["student_id"], r["score"], TOTAL_POINTS, r["solved_count"],
               "yes" if r["verified"] else "no", r["updated"]]
        row += [1 if m in r["solved"] else 0 for m in sorted(MODULES)]
        w.writerow(row)
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=leaderboard.csv"})


@app.route("/modules/<path:filename>")
def view_module(filename):
    # view_md.html fetches /static/modules/<filename> (mounted read-only)
    return render_template("view_md.html", filename=filename)


@app.route("/api/reset", methods=["POST"])
def reset():
    data = request.get_json(silent=True) or {}
    if data.get("secret") != RESET_SECRET:
        return jsonify({"error": "invalid reset secret"}), 403
    global store
    store = {}
    save_store()
    return jsonify({"status": "reset complete"})


if __name__ == "__main__":
    load_store()
    app.run(host="0.0.0.0", port=5000, debug=False)
