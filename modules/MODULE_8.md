# Module 8: Intrusion Detection — Coils

**NARRATIVE:**
"We've done enough damage. Now switch sides." Your team leader pulls up a fresh terminal. "You're the plant's analyst. Someone tampered with the system. Figure out WHAT changed — start with the coils."

---

## OBJECTIVES

By the end of this module, you will:
- [ ] Read all 8 coil values from the PLC
- [ ] Compare them against the known-good baseline
- [ ] Count how many coils were changed by the incident

---

## LEARNING CONCEPTS

**Baseline comparison is step one.** The known-good coil baseline is:

```
C0 Intake ON  C1 Treatment ON  C2 Valve OPEN  C3 Dosing ON
C4 E-Stop OFF C5 Backwash OFF  C6 AlarmAck OFF C7 Maint OFF
```
i.e. `[ON, ON, ON, ON, OFF, OFF, OFF, OFF]`.

```bash
python3 /opt/tools/scripts/read_coils.py      # dump C0-C7, compare to baseline
```

**The incident.** The scripted incident disables dosing (C3 OFF) and triggers
the e-stop (C4 ON) — exactly **2** coils differ from baseline.

> Correction from the original: the PLC used to auto-set C6 (Alarm Acknowledge)
> whenever any alarm fired and never cleared it, which silently inflated this
> count. The firmware no longer touches C6, so the baseline diff is clean and
> the answer (2) is reproducible. A real analyst must still know which coils the
> process itself may toggle.

---

## HOW THIS IS GRADED  (AUTO)

`grade` establishes the incident (C3 OFF, C4 ON), reads the 8 coils, confirms
exactly 2 differ from baseline, then restores. Nothing to type.

---

## NOTES
- **Time Estimate:** 15 min · **Difficulty:** Hard · **Prerequisite:** Modules 4-6
- **Tools:** `python3`, `pymodbus`, `read_coils.py`
