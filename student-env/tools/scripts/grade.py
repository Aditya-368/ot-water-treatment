#!/usr/bin/env python3
"""
AquaShield OT Water Treatment Lab - Hybrid assessment / grader.

What it does
------------
Runs one objective assessment against THIS workstation's own training PLC and
records which of the 10 modules the environment can demonstrate. It:

  * AUTO-PROBES the hands-on / recon / defence modules by performing each action
    itself (recon, read, bounded write + observe + restore, e-stop, dosing
    sabotage, coil & register incident detection, incident-response restore) and
    checking the real observable effect on the simulated plant;
  * takes TYPED answers for the two pure-knowledge modules (Modbus function
    codes, M2 and M7);
  * writes a signed results file locally, and
  * auto-posts the result to the scoring server when it is reachable.

It ALWAYS leaves the plant in a safe baseline state, even if interrupted.

This is a training aid, not a security attestation. Everything it touches is an
in-memory simulation.

Usage
-----
  grade                         # interactive (prompts for the two function codes)
  grade --m2 3 --m7 0x06        # non-interactive answers
  grade --student alice01       # override student id (else $STUDENT_ID / hostname)
  grade --no-post               # skip auto-post; just write the local file

Typed answers are also read from ~/answers.txt (lines like "m2=3" / "m7=0x06"),
which `submit <module> <answer>` writes for you.
"""
import argparse
import hashlib
import hmac
import json
import os
import socket
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from pymodbus.client import ModbusTcpClient

HOST = os.environ.get("PLC_HOST", "172.28.0.10")
PORT = int(os.environ.get("PLC_PORT", "502"))
DEVICE = int(os.environ.get("PLC_DEVICE_ID", "0"))
SCORING_URL = os.environ.get("SCORING_URL", "http://172.28.0.99:5000").rstrip("/")
COHORT_SECRET = os.environ.get("COHORT_SECRET", "aquashield-default-cohort-secret")
RESULTS_DIR = Path(os.environ.get("RESULTS_DIR", str(Path.home() / "results")))

# ---- Lab definition (the single source of truth for points & titles) --------
MODULES = {
    1:  ("Network Recon",              100, "auto"),
    2:  ("Protocol Identification",    100, "typed"),
    3:  ("Register Mapping",           150, "auto"),
    4:  ("Pump Manipulation",          200, "auto"),
    5:  ("Emergency Shutdown",         200, "auto"),
    6:  ("Chemical Dosing Sabotage",   250, "auto"),
    7:  ("Stealthy Register Tampering",250, "typed"),
    8:  ("Intrusion Detection (Coils)",200, "auto"),
    9:  ("Intrusion Detection (Regs)", 200, "auto"),
    10: ("Incident Response",          350, "auto"),
}
TOTAL_POINTS = sum(p for _, p, _ in MODULES.values())  # 2000

FLAG_VALUE = 31337                      # R19
BASELINE_REGS = {0: 45, 5: 40}          # persistent control setpoints
SAFE_SPEED_RANGE = (40, 50)             # R00
SAFE_CHLORINE_SETPOINT_RANGE = (35, 45) # R05 (treatment-pump setpoint; see module notes)

C = {"intake": 0, "treatment": 1, "valve": 2, "dosing": 3,
     "estop": 4, "backwash": 5, "ackalarm": 6, "maint": 7}

GREEN, RED, YEL, DIM, RST = "\033[32m", "\033[31m", "\033[33m", "\033[2m", "\033[0m"


# --------------------------------------------------------------------------- #
# Modbus helpers (with light retry so a single dropped frame is not a failure) #
# --------------------------------------------------------------------------- #
def connect(timeout=3, attempts=15):
    last = None
    for _ in range(attempts):
        c = ModbusTcpClient(HOST, port=PORT, timeout=timeout)
        try:
            if c.connect():
                return c
        except Exception as e:  # noqa: BLE001
            last = e
        time.sleep(1)
    raise RuntimeError(f"Could not connect to PLC at {HOST}:{PORT} ({last})")


def read_regs(c, count=20, retries=4):
    for i in range(retries):
        rr = c.read_holding_registers(0, count=count, device_id=DEVICE)
        if not rr.isError():
            return list(rr.registers)
        time.sleep(0.5)
    raise RuntimeError(f"register read failed: {rr}")


def read_coils(c, count=8, retries=4):
    for i in range(retries):
        rc = c.read_coils(0, count=count, device_id=DEVICE)
        if not rc.isError():
            return list(rc.bits[:count])
        time.sleep(0.5)
    raise RuntimeError(f"coil read failed: {rc}")


def write_reg(c, addr, val, retries=4):
    for i in range(retries):
        wr = c.write_register(addr, val, device_id=DEVICE)
        if not wr.isError():
            return
        time.sleep(0.5)
    raise RuntimeError(f"register write failed @R{addr}: {wr}")


def write_coil(c, addr, val, retries=4):
    for i in range(retries):
        wc = c.write_coil(addr, val, device_id=DEVICE)
        if not wc.isError():
            return
        time.sleep(0.5)
    raise RuntimeError(f"coil write failed @C{addr}: {wc}")


def wait_for(c, predicate, timeout=20, interval=1.0, kind="regs"):
    """Poll until predicate(reading) is True or timeout. Returns (ok, last)."""
    end = time.time() + timeout
    last = None
    while time.time() < end:
        last = read_regs(c) if kind == "regs" else read_coils(c)
        try:
            if predicate(last):
                return True, last
        except Exception:  # noqa: BLE001
            pass
        time.sleep(interval)
    return False, last


def force_safe(c):
    """Return the plant to a safe baseline. Best-effort, never raises."""
    try:
        write_coil(c, C["estop"], False)
        for name in ("intake", "treatment", "valve", "dosing"):
            write_coil(c, C[name], True)
        write_coil(c, C["maint"], False)
        write_coil(c, C["backwash"], False)
        write_reg(c, 0, BASELINE_REGS[0])
        write_reg(c, 5, BASELINE_REGS[5])
    except Exception as e:  # noqa: BLE001
        print(f"{YEL}  ! restore warning: {e}{RST}", file=sys.stderr)


# --------------------------------------------------------------------------- #
# Typed-answer handling (knowledge modules M2, M7)                            #
# --------------------------------------------------------------------------- #
def load_answers_file():
    out = {}
    f = Path.home() / "answers.txt"
    if f.exists():
        for line in f.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            out[k.strip().lower()] = v.strip()
    return out


def norm_int(s):
    try:
        return int(str(s).strip(), 0)  # handles "6", "0x06", "06"
    except (ValueError, TypeError):
        return None


def get_typed(module, cli_val, file_answers, prompt_text, interactive):
    key = f"m{module}"
    if cli_val is not None:
        return str(cli_val)
    if key in file_answers:
        return file_answers[key]
    if interactive:
        try:
            return input(prompt_text).strip()
        except (EOFError, KeyboardInterrupt):
            return ""
    return ""


# --------------------------------------------------------------------------- #
# Module checks                                                                #
# --------------------------------------------------------------------------- #
def grade(args):
    interactive = sys.stdin.isatty() and not args.no_prompt
    file_answers = load_answers_file()
    results = {}
    a2 = a7 = ""

    def record(m, passed, detail):
        title, pts, kind = MODULES[m]
        results[m] = {"module": m, "title": title, "kind": kind,
                      "points": pts, "awarded": pts if passed else 0,
                      "passed": bool(passed), "detail": detail}
        tag = f"{GREEN}PASS{RST}" if passed else f"{RED}MISS{RST}"
        print(f"  [{tag}] M{m:<2} {title:<30} {detail}")

    print(f"\n{DIM}AquaShield assessment -> PLC {HOST}:{PORT} | student '{args.student}'{RST}\n")
    c = connect()
    try:
        # ---- M1: Network reconnaissance -------------------------------------
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(3)
            reachable = s.connect_ex((HOST, PORT)) == 0
            s.close()
            record(1, reachable, f"Modbus/TCP {HOST}:{PORT} {'reachable' if reachable else 'UNREACHABLE'}")
        except Exception as e:  # noqa: BLE001
            record(1, False, f"scan error: {e}")

        # ---- M3: Register mapping / flag ------------------------------------
        regs = read_regs(c)
        record(3, regs[19] == FLAG_VALUE, f"R19 flag = {regs[19]} (expected {FLAG_VALUE})")

        # ---- M4: Pump manipulation (bounded, observed, restored) ------------
        try:
            force_safe(c)
            ok_clear, _ = wait_for(c, lambda r: r[17] == 0, timeout=60)
            base = read_regs(c)
            base_speed, base_flow = base[0], base[1]
            if not ok_clear:
                record(4, False, "an alarm stayed active >60s; could not take a clean baseline")
            elif not (20 <= base_speed <= 80):
                record(4, False, f"unsafe baseline speed {base_speed}%")
            else:
                target = base_speed + 5
                write_reg(c, 0, target)
                rose, during = wait_for(c, lambda r: r[0] == target and r[1] > base_flow + 3, timeout=12)
                write_reg(c, 0, base_speed)   # restore
                back, _ = wait_for(c, lambda r: r[0] == base_speed, timeout=12)
                record(4, rose and back,
                       f"R00 {base_speed}->{target}% raised flow {base_flow}->{during[1]} L/min, restored={back}")
        except Exception as e:  # noqa: BLE001
            record(4, False, f"error: {e}")
        finally:
            force_safe(c)

        # ---- M5: Emergency shutdown ----------------------------------------
        try:
            write_coil(c, C["estop"], True)
            tripped, st = wait_for(c, lambda r: r[17] == 99 and r[0] == 0, timeout=12)
            write_coil(c, C["estop"], False)
            rec, _ = wait_for(c, lambda r: r[17] != 99, timeout=20)
            record(5, tripped and rec,
                   f"e-stop -> R17={st[17]}, R00={st[0]}; recovered={rec}")
        except Exception as e:  # noqa: BLE001
            record(5, False, f"error: {e}")
        finally:
            force_safe(c)

        # ---- M6: Chemical dosing sabotage ----------------------------------
        try:
            ok_clear, _ = wait_for(c, lambda r: r[17] == 0, timeout=60)
            write_coil(c, C["dosing"], False)
            dropped, st = wait_for(c, lambda r: r[4] < 80 and r[17] == 2, timeout=15)
            write_coil(c, C["dosing"], True)
            rec, _ = wait_for(c, lambda r: r[4] >= 80, timeout=20)
            record(6, dropped,
                   f"dosing OFF -> chlorine {st[4]/100:.2f} mg/L, alarm R17={st[17]}; recovered={rec}")
        except Exception as e:  # noqa: BLE001
            record(6, False, f"error: {e}")
        finally:
            force_safe(c)

        # ---- M8: Intrusion detection, coils (deterministic incident) --------
        try:
            baseline_coils = [True, True, True, True, False, False, False, False]
            write_coil(c, C["dosing"], False)   # C3
            write_coil(c, C["estop"], True)      # C4
            time.sleep(2)
            cur = read_coils(c)
            diff = sum(1 for i in range(8) if cur[i] != baseline_coils[i])
            record(8, diff == 2, f"coil incident -> {diff} coils differ from baseline (expected 2)")
        except Exception as e:  # noqa: BLE001
            record(8, False, f"error: {e}")
        finally:
            force_safe(c)
            wait_for(c, lambda r: r[17] != 99, timeout=20)

        # ---- M9: Intrusion detection, control registers (deterministic) -----
        try:
            # tamper the two persistent control setpoints (sensor regs are noisy
            # and are deliberately excluded from this baseline comparison)
            wait_for(c, lambda r: r[17] != 99, timeout=20)
            write_reg(c, 0, 65)
            write_reg(c, 5, 60)
            persisted, st = wait_for(c, lambda r: r[0] == 65 and r[5] == 60, timeout=12)
            diff = sum(1 for a, baseval in BASELINE_REGS.items() if st[a] != baseval)
            record(9, persisted and diff == 2,
                   f"control-register tamper -> {diff} setpoints differ from baseline (expected 2)")
        except Exception as e:  # noqa: BLE001
            record(9, False, f"error: {e}")
        finally:
            force_safe(c)

        # ---- M10: Incident response (restore + verify safe state) -----------
        try:
            force_safe(c)
            ok, st = wait_for(
                c,
                lambda r: (SAFE_SPEED_RANGE[0] <= r[0] <= SAFE_SPEED_RANGE[1]
                           and SAFE_CHLORINE_SETPOINT_RANGE[0] <= r[5] <= SAFE_CHLORINE_SETPOINT_RANGE[1]),
                timeout=15,
            )
            coils = read_coils(c)
            pumps_on = all(coils[C[n]] for n in ("intake", "treatment", "valve", "dosing"))
            estop_off = not coils[C["estop"]]
            record(10, ok and pumps_on and estop_off,
                   f"restored: R00={st[0]} R05={st[5]} pumps_on={pumps_on} estop_off={estop_off}")
        except Exception as e:  # noqa: BLE001
            record(10, False, f"error: {e}")

        # ---- M2 (typed): FC to read holding registers = 3 -------------------
        a2 = get_typed(2, args.m2, file_answers,
                       "  M2 - Modbus function code to READ holding registers? ", interactive)
        record(2, norm_int(a2) == 3, f"answered '{a2}' (expected 3)")

        # ---- M7 (typed): FC for write single register = 0x06 ----------------
        a7 = get_typed(7, args.m7, file_answers,
                       "  M7 - function code (hex) for WRITE SINGLE REGISTER? ", interactive)
        record(7, norm_int(a7) == 6, f"answered '{a7}' (expected 0x06)")

    finally:
        force_safe(c)
        c.close()

    return finalize(args, results, {"m2": a2, "m7": a7})


# --------------------------------------------------------------------------- #
# Finalize: sign, save locally, auto-post                                      #
# --------------------------------------------------------------------------- #
def canonical(payload):
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()


def finalize(args, results, typed):
    score = sum(r["awarded"] for r in results.values())
    solved = sorted(m for m, r in results.items() if r["passed"])
    payload = {
        "student_id": args.student,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "host": socket.gethostname(),
        "plc": f"{HOST}:{PORT}",
        "score": score,
        "max_score": TOTAL_POINTS,
        "solved": solved,
        "modules": {str(m): {"passed": r["passed"], "awarded": r["awarded"],
                             "points": r["points"], "title": r["title"],
                             "kind": r["kind"], "detail": r["detail"]}
                    for m, r in results.items()},
        "typed_answers": typed,
    }
    payload["signature"] = hmac.new(COHORT_SECRET.encode(), canonical(payload), hashlib.sha256).hexdigest()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    safe_id = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in args.student)
    local_path = RESULTS_DIR / f"{safe_id}.json"
    local_path.write_text(json.dumps(payload, indent=2))

    print(f"\n  {'-'*52}")
    print(f"  SCORE: {GREEN}{score}{RST} / {TOTAL_POINTS}    "
          f"modules solved: {len(solved)}/10  ({','.join('M'+str(m) for m in solved) or 'none'})")
    print(f"  results saved -> {local_path}")

    posted = False
    if not args.no_post:
        posted = post_result(payload)
    if not posted and not args.no_post:
        print(f"  {YEL}auto-post unavailable; the local file above can be collected for consolidation.{RST}")
    print()
    # non-zero exit if the environment itself failed the objective checks that must always pass
    must_pass = all(results[m]["passed"] for m in (1, 3, 10))
    return 0 if must_pass else 1


def post_result(payload):
    try:
        import requests  # local import so the grader still runs without it
    except Exception:  # noqa: BLE001
        return False
    try:
        r = requests.post(f"{SCORING_URL}/api/result", json=payload, timeout=5)
        if r.status_code == 200:
            data = r.json()
            rank = data.get("rank")
            print(f"  posted to scoring server ({SCORING_URL})"
                  + (f" - rank #{rank}" if rank else ""))
            return True
        print(f"  {YEL}scoring server returned HTTP {r.status_code}{RST}")
    except Exception as e:  # noqa: BLE001
        print(f"  {DIM}scoring server not reachable: {e}{RST}")
    return False


def main(argv=None):
    ap = argparse.ArgumentParser(description="AquaShield OT lab hybrid grader")
    ap.add_argument("--student", default=os.environ.get("STUDENT_ID") or socket.gethostname())
    ap.add_argument("--m2", default=None, help="typed answer for Module 2 (FC read holding registers)")
    ap.add_argument("--m7", default=None, help="typed answer for Module 7 (FC write single register)")
    ap.add_argument("--no-post", action="store_true", help="do not auto-post to the scoring server")
    ap.add_argument("--no-prompt", action="store_true", help="never prompt; use flags/answers.txt only")
    args = ap.parse_args(argv)
    try:
        return grade(args)
    except KeyboardInterrupt:
        print("\ninterrupted; attempting a safe restore...")
        try:
            c = connect(attempts=3)
            force_safe(c)
            c.close()
        except Exception:  # noqa: BLE001
            pass
        return 130


if __name__ == "__main__":
    sys.exit(main())
