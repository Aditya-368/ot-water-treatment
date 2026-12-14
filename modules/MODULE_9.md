# Module 9: Intrusion Detection — Registers

**NARRATIVE:**
"Coils are half the picture," your team leader says. "The registers hold the operational data — pump speeds, setpoints. If an attacker nudged any of those, find every one. But don't get fooled by the sensors: they move on their own."

---

## OBJECTIVES

By the end of this module, you will:
- [ ] Read all holding registers from the PLC
- [ ] Separate *control setpoints* from *noisy process sensors*
- [ ] Count how many control setpoints were tampered from baseline

---

## LEARNING CONCEPTS

**Signal vs noise.** Sensor registers R01-R18 (flow, pH, turbidity, TDS,
conductivity, DO, ORP, filter ΔP, …) are recomputed every 1-second scan from the
process model plus Gaussian noise, so they differ from any static default on
almost every read — a fixed "N registers changed" count over them is meaningless.

**Watch the control setpoints.** The values an attacker actually drives, and
which persist until overwritten, are:

| Register | Meaning            | Safe baseline |
|----------|--------------------|---------------|
| R00      | Intake pump speed  | 45            |
| R05      | Treatment pump speed | 40          |

```bash
python3 /opt/tools/scripts/read_registers.py   # inspect R00 and R05 vs baseline
```

**The incident.** The scripted tamper writes R00=65 and R05=60 — **2** control
setpoints differ from baseline.

> Correction from the original: the old "7 registers changed" answer was not
> reproducible because of sensor noise. The module now scopes the count to the
> persistent control setpoints, which is both reproducible and the real lesson —
> stealthy setpoint edits hide among noisy process values.

---

## HOW THIS IS GRADED  (AUTO)

`grade` writes the control-setpoint tamper, confirms it persisted, verifies that
exactly 2 setpoints differ from baseline, then restores R00=45 and R05=40.

---

## NOTES
- **Time Estimate:** 15 min · **Difficulty:** Hard · **Prerequisite:** Module 8
- **Tools:** `python3`, `pymodbus`, `read_registers.py`
