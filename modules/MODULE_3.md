# Module 3: Register Mapping

**NARRATIVE:**
"You found the PLC and you know it speaks Modbus. Now read its mind." Your team leader leans in. "Dump every holding register, map the address space, and find the marker the firmware hides in the top register. If you can read that, you can read everything."

---

## OBJECTIVES

By the end of this module, you will:
- [ ] Dump all 20 holding registers (R00-R19) in one request
- [ ] Map each address to its meaning (pump speed, pH, chlorine, …)
- [ ] Find the hidden marker the firmware stores in R19

---

## LEARNING CONCEPTS

**Function code 3 reads holding registers.** One request returns the whole bank:

```bash
python3 /opt/tools/scripts/read_registers.py
```

Under the hood this issues `read_holding_registers(0, count=20, device_id=0)`.
R19 is labelled "??? (Secret)" — the firmware hard-codes a fixed secret value there and
never overwrites it, so it is a reliable proof that you have unauthenticated
read access to PLC memory. Note that sensor registers (R08-R14) jitter every
second from simulated process noise — that is normal, not tampering.

**Hints**
Hint 1: Which function code reads numeric values? (See Module 2.)
Hint 2: Read 20 registers starting at address 0; look at the last one.

---

## OPTIONAL — Read-only SCADA alarm triage

About 35 s after a fresh PLC start, the simulator briefly models chlorine at
3.50 mg/L (R04 = 350) for ~50 s, repeating every ~4 minutes, which raises a
chlorine-out-of-range alarm (R17) on the SCADA dashboard and then clears on its own. This is a
*scheduled, simulated* excursion driven by PLC uptime — not an attack and not
something to force with writes. Observe it on http://localhost:3000, compare the
raw R04 register against the R17 alarm, and note that an alarm acknowledgement is
not proof the process returned to normal. (This read-only observation is not
scored.)

---

## HOW THIS IS GRADED  (AUTO)

`grade` reads the register bank and confirms you can reach the hidden marker (read access proven).

---

## NOTES
- **Time Estimate:** 15 min · **Difficulty:** Medium · **Prerequisite:** Modules 1-2
- **Tools:** `python3`, `pymodbus`, `read_registers.py`
