# Module 6: Chemical Dosing Sabotage

**NARRATIVE:**
"This is the one that keeps operators awake at night." Your team leader's voice drops. "Chlorine dosing is what makes water safe. Disable the dosing pump and the water flowing to homes is untreated — and the main screens still look mostly normal. Nobody notices until people get sick."

---

## OBJECTIVES

By the end of this module, you will:
- [ ] Identify the coil that controls chlorine dosing (C3)
- [ ] Disable the dosing pump
- [ ] Observe the chlorine residual collapse (R04) and the alarm fire (R17)

---

## LEARNING CONCEPTS

**Disinfection, silently removed.** With dosing ON, chlorine holds ~1.5 mg/L
(R04 ~150). Turn C3 OFF and the model falls to ~0.5 mg/L (R04 ~50):

```python
c.write_coil(3, False, device_id=0)     # chemical dosing OFF
# read_registers.py: R04 ~ 50 (0.50 mg/L), R17 = 2 (Chlorine Out of Range)
```

**Read the result carefully.** The chlorine *concentration* is ~0.5 mg/L; the
**alarm code R17 = 2** ("Chlorine Out of Range"). The value the module wants is
the *alarm code*, **2** — not the concentration. (Corrected from the original,
which labeled the alarm code as the "chlorine level".)

This is the Stuxnet-style lesson: one unauthenticated coil write removes a
safety-critical process while headline telemetry still looks plausible. Restore
with `c.write_coil(3, True, device_id=0)`.

---

## HOW THIS IS GRADED  (AUTO — typed value 2)

`grade` turns C3 OFF, confirms R04 drops below the 0.8 mg/L threshold and R17
becomes 2, then turns C3 back ON and confirms recovery. Typed-flag answer: **2**.

---

## NOTES
- **Time Estimate:** 15-20 min · **Difficulty:** Hard · **Prerequisite:** Module 5
- **Tools:** `python3`, `pymodbus`, SCADA dashboard
