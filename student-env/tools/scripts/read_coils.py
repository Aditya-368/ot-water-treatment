#!/usr/bin/env python3
"""Read all coil states from the PLC."""
import os

from pymodbus.client import ModbusTcpClient

client = ModbusTcpClient(
    os.environ.get("PLC_HOST", "172.28.0.10"),
    port=int(os.environ.get("PLC_PORT", "502")),
)
if not client.connect():
    raise SystemExit("Unable to connect to the configured Modbus PLC.")

# pymodbus 3.10 renamed the unit identifier argument from ``slave`` to
# ``device_id``. The image follows Kali rolling, so use the current API.
result = client.read_coils(0, count=8, device_id=0)
if result.isError():
    raise SystemExit(f"Modbus coil read failed: {result}")

names = ["Intake Pump","Treatment Pump","Distribution Valve",
         "Chemical Dosing","Emergency Shutdown","Backwash Cycle",
         "Alarm Acknowledge","Maintenance Mode"]

print("=" * 45)
print("  PLC COIL STATUS")
print("=" * 45)
for i, val in enumerate(result.bits[:8]):
    state = "ON ✅" if val else "OFF ❌"
    print(f"  C{i}  |  {state:>8}  |  {names[i]}")
print("=" * 45)
client.close()
