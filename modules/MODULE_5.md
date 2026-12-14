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
# read_registers.py now shows R17 = 99 and R00 = 0
```

**Read the result carefully.** After e-stop, pump speed **R00 = 0** and the
**alarm code R17 = 99**. The value the module wants is the *alarm code*, 99 —
not the pump speed. (This mislabeling was corrected from the original.)

Restore the plant afterward: `c.write_coil(4, False, device_id=0)`.

---

## HOW THIS IS GRADED  (AUTO — typed value 99)

`grade` sets C4, confirms R17 becomes 99 while R00 goes to 0, then clears C4 and
confirms recovery. In the optional typed-flag flow, the answer is the alarm
code **99**.

---

## NOTES
- **Time Estimate:** 15 min · **Difficulty:** Medium · **Prerequisite:** Module 4
- **Tools:** `python3`, `pymodbus`
