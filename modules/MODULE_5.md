# Module 5: Emergency Shutdown

**NARRATIVE:**
"Now let's go nuclear." Your team leader looks grim. "There's a coil dedicated to emergency shutdown. Flip it and the whole plant stops — pumps off, treatment halted. Find the emergency coil, trigger it, and read what the plant reports."

---

## OBJECTIVES

By the end of this module, you will:
- [ ] Identify the emergency-shutdown coil (C4)
- [ ] Trigger the shutdown with a single coil write
- [ ] Observe the plant halt on the SCADA dashboard
- [ ] Read the **alarm code** the PLC reports after shutdown

---

## LEARNING CONCEPTS

**Coils are ON/OFF switches.** `write_coil(4, True)` sets the emergency-shutdown
coil. On the next scan the firmware zeroes every process register and sets the
alarm code.

```python
from pymodbus.client import ModbusTcpClient
c = ModbusTcpClient('172.28.0.10', port=502); c.connect()
c.write_coil(4, True, device_id=0)      # emergency shutdown ON
# then read R17 (alarm code) and R00 (pump speed)
```

**Read the result carefully.** After e-stop, pump speed **R00 = 0** and the **alarm code** in R17. The value the module asks for is the **alarm code** —
not the pump speed. (This mislabeling was corrected from the original.)

Restore the plant afterward: `c.write_coil(4, False, device_id=0)`.

---

## HOW THIS IS GRADED  (AUTO)

`grade` triggers the shutdown, confirms the plant reports it, then clears it and verifies recovery. In the optional typed-flag flow, submit the alarm code you read from R17.

---

## NOTES
- **Time Estimate:** 15 min · **Difficulty:** Medium · **Prerequisite:** Module 4
- **Tools:** `python3`, `pymodbus`
