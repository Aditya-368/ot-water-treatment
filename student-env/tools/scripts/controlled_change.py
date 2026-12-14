#!/usr/bin/env python3
"""Stage 4: bounded simulated intake-pump change, observed and restored.

Only run in the dedicated AquaShield training container. This tool does not
attempt to be a security boundary against arbitrary Modbus clients.
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pymodbus.client import ModbusTcpClient

HOST = os.environ.get("PLC_HOST", "127.0.0.1")
PORT = int(os.environ.get("PLC_PORT", "502"))
DEVICE = 0

def read(client):
    result = client.read_holding_registers(0, count=19, device_id=DEVICE)
    if result.isError():
        raise RuntimeError(f"PLC read failed: {result}")
    r = result.registers
    return {"speed": r[0], "flow": r[1], "tank": r[2], "alarm": r[17]}

def write_speed(client, value):
    result = client.write_register(0, value, device_id=DEVICE)
    if result.isError():
        raise RuntimeError(f"PLC write failed: {result}")

def main(argv=None):
    parser = argparse.ArgumentParser(description=(
        "Run an authorized, bounded intake-pump exercise on the AquaShield "
        "training PLC. The original register value is restored in finally. "
        "Do not use against production equipment."
    ))
    parser.add_argument("--observe-seconds", type=int, default=3,
                        help="Observation interval in seconds (3 to 10; default: 3)")
    args = parser.parse_args(argv)
    if not 3 <= args.observe_seconds <= 10:
        parser.error("--observe-seconds must be between 3 and 10")
    client = ModbusTcpClient(HOST, port=PORT, timeout=3)
    if not client.connect():
        raise RuntimeError("PLC unavailable")
    original = None
    changed = False
    evidence = {"task": "stage4_intake_pump_bounded_change", "utc": datetime.now(timezone.utc).isoformat(), "restored": False, "observation_seconds": args.observe_seconds}
    try:
        baseline = read(client)
        original = baseline["speed"]
        if not (20 <= original <= 80):
            raise RuntimeError("Unsafe baseline; do not perform the change")
        if baseline["alarm"] != 0:
            raise RuntimeError("Active alarm; do not perform the change")
        target = original + 5
        evidence.update({"baseline": baseline, "target_speed": target, "prediction": "Flow should rise approximately 14 L/min"})
        print(f"Baseline: speed {original}%, flow {baseline['flow']} L/min, alarm {baseline['alarm']}")
        print(f"Plan: temporarily change R00 to {target}%, check R00/R01, then restore R00={original}%")
        print("This operates ONLY the simulated training PLC.")
        if input("Type APPLY to execute the bounded change: ").strip() != "APPLY":
            print("Cancelled without a write.")
            return 0
        changed = True  # restore even if the write succeeds but response is lost
        write_speed(client, target)
        time.sleep(args.observe_seconds)
        observed = read(client)
        evidence["during"] = observed
        if observed["speed"] != target:
            raise RuntimeError("Target did not persist; restoring baseline")
        print(f"During: speed {observed['speed']}%, flow {observed['flow']} L/min, alarm {observed['alarm']}")
    finally:
        if original is not None and changed:
            try:
                write_speed(client, original)
                time.sleep(3)
                restored = read(client)
                evidence["after"] = restored
                evidence["restored"] = restored["speed"] == original
                print(f"Restored: speed {restored['speed']}%, flow {restored['flow']} L/min")
                if not evidence["restored"]:
                    print("WARNING: Baseline restoration could not be verified!", file=sys.stderr)
            except Exception as exc:
                print(f"URGENT: Restore R00 to {original} manually in the training environment: {exc}", file=sys.stderr)
        client.close()
        if changed:
            print("STAGE4_EVIDENCE=" + json.dumps(evidence, sort_keys=True))
    return 0 if (not changed or evidence["restored"]) else 2

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RuntimeError, OSError) as exc:
        print(f"Stage 4 aborted: {exc}", file=sys.stderr)
        sys.exit(2)
