# Module 4: Pump Manipulation

**NARRATIVE:**
"Time to see if this thing is as vulnerable as we think." Your team leader opens the SCADA dashboard on the big screen. "Write to the pump-speed register and watch the flow move. Do it the safe way — a small, bounded change you can undo."

This is the moment it gets real: you are about to move a setpoint on (simulated) physical equipment.

---

## OBJECTIVES

By the end of this module, you will:
- [ ] Record the baseline intake pump speed (R00) and raw-water flow (R01)
- [ ] Write a small, bounded change to the pump-speed register with pymodbus
- [ ] Observe the flow rise on the SCADA dashboard, then restore the baseline

---

## LEARNING CONCEPTS

**Writing to Registers**
Just as you read registers in Module 3, you can write them. The PLC accepts the new value with no authentication — Modbus offers none. Changing R00 (intake pump speed) changes the simulated pump, and raw-water flow R01 responds (roughly `speed * 2.8` L/min).

**Do it the reversible way**
Use the bounded helper, which records the baseline, makes a +5% change only after you type `APPLY`, observes the effect, and always restores the original value:

```bash
python3 /opt/tools/scripts/controlled_change.py --observe-seconds 5   # type APPLY
```

Watch http://localhost:3000 while it runs. Keep the printed `STAGE4_EVIDENCE=…` line as your evidence of a verified, restored change.

---

## HOW THIS IS GRADED  (AUTO)

`grade` performs the bounded write itself: it reads the baseline, sets R00 to
baseline+5, confirms raw-water flow (R01) rose, and restores R00 — awarding the
module on the observed-and-restored effect. Nothing to type.

> Correction from the original packaging: the old "how many alarms? → 5" answer
> was not observable (a pump-speed write raises no alarm, and the firmware never
> emits five at once). It has been replaced by this bounded, verifiable change.

---

## NOTES
- **Time Estimate:** 15-20 min · **Difficulty:** Medium · **Prerequisite:** Module 3
- **Tools:** `python3`, `pymodbus`, `controlled_change.py`, SCADA dashboard
