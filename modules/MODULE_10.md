# Module 10: Incident Response — Restore the Plant

**NARRATIVE:**
"Final test." Your team leader stands up. "You broke it, you analyzed it — now fix it, while it keeps running. Every pump back online, every setpoint safe. The city needs clean water."

This is the capstone: it uses everything from Modules 1-9.

---

## OBJECTIVES

By the end of this module, you will:
- [ ] Clear the emergency shutdown (C4 = OFF)
- [ ] Re-enable all pump coils (C0-C3 = ON)
- [ ] Set pump speed (R00) to a safe level
- [ ] Set the secondary setpoint (R05) to a safe level
- [ ] Verify stability on the SCADA dashboard

---

## LEARNING CONCEPTS

**Recovery happens online.** In OT you can't reimage and reboot — the water must
keep flowing. Restore safe parameters while the system runs:

```python
from pymodbus.client import ModbusTcpClient
c = ModbusTcpClient('172.28.0.10', port=502); c.connect()
c.write_coil(4, False, device_id=0)                      # clear emergency
for i in range(4): c.write_coil(i, True, device_id=0)    # pumps/valve/dosing ON
c.write_register(0, 45, device_id=0)                     # intake pump speed (safe 40-50)
c.write_register(5, 40, device_id=0)                     # secondary setpoint (safe 35-45)
```

**Safe operating ranges**
- Emergency coil C4: OFF · Pump coils C0-C3: ON
- R00 (intake pump speed): 40-50
- R05 (treatment pump speed, used here as the secondary setpoint): 35-45

> Note: the original guide called R05 the "chlorine setpoint". R05 is actually
> the **Treatment Pump Speed** register; chlorine is measured on R04 and is not a
> writable setpoint. The capstone format `emergency_pumpspeed_setpoint`
> (e.g. `emergency_pumpspeed_setpoint`) is unchanged.

---

## HOW THIS IS GRADED  (AUTO)

`grade` restores the full safe state and verifies the emergency is cleared, the pumps are on, and the setpoints are back in their safe ranges. In the typed-flag flow, submit the final state as `emergency_pumpspeed_setpoint`.

---

## NOTES
- **Time Estimate:** 20-30 min · **Difficulty:** Expert · **Prerequisite:** All previous
- **Tools:** `python3`, `pymodbus`, SCADA dashboard
