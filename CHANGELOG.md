# CHANGELOG — corrected OT Water Treatment lab

Everything here was fixed against the original package. Each lab-logic fix was
verified by actually running the simulator, SCADA, scoring server and grader
against each other (see "Verification" at the end).

## Critical — why it crashed

1. **pymodbus version conflict (whole stack).**
   The PLC and SCADA pinned `pymodbus==3.6.9` (client arg `slave=`), but every
   student script and the SCADA poller call the newer `device_id=` (needs
   3.10+). There is **no** single version where the original code runs: on
   3.6–3.9 the scripts fail; on 3.10+ the simulator fails because
   `ModbusSlaveContext` was removed. 
   *Fix:* standardized the entire stack on **`pymodbus==3.11.3`** and ported the
   simulator to the 3.11 server API (`ModbusDeviceContext`,
   `ModbusServerContext(devices=…)`). Pinned it in all three places
   (`vulnerable-services/plc`, `vulnerable-services/scada`, `student-env`;
   the student image no longer installs pymodbus unpinned).

2. **Zero-based addressing lost.**
   pymodbus 3.10+ dropped `zero_mode=True` and reinstated the classic +1
   datastore offset, so Modbus address 0 read datastore index 1 — the `31337`
   flag at R19 would silently read as `0`, and every register would be off by
   one. *Fix:* each data block is built with one leading pad element so address
   N maps to logical register/coil N again. Verified R00=45, R04=150, R19=31337.

3. **Scoring web UI was a different lab.**
   `scoring-server/templates/index.html` was a "SecureGuard Red Team / TechCorp"
   front-end (FTP/MySQL/admin-console, 5 modules) whose JS posted
   `submitted_flag` while the backend read `flag`, and the index route passed
   variables the template never used — so web submission could not work at all.
   *Fix:* rebuilt the scoring server and UI for THIS lab (10 modules,
   per-student × per-module completion matrix, CSV export).

## Content — answers that weren't observable (now corrected)

4. **M4 "5 alarms" retired.** A pump-speed write raises no alarm and the firmware
   never emits five at once. Replaced with a bounded, auto-restoring pump change
   graded on the observed flow rise.
5. **M5 / M6 mislabels.** After e-stop, pump speed R00 = 0; the `99` is the alarm
   code R17. With dosing off, chlorine ≈ 0.5 mg/L; the `2` is the alarm code R17.
   Modules now label these as alarm codes.
6. **M8 baseline pollution fixed.** The PLC auto-set coil C6 (Alarm Acknowledge)
   on any alarm and never cleared it, so the coil-diff was never just the
   attacker's edits. The firmware no longer touches C6; the incident now yields a
   reproducible diff of 2.
7. **M9 "7 registers" retired.** Sensor registers are rewritten every scan with
   noise, so a fixed default-diff is impossible. M9 now scopes the count to the
   persistent control setpoints (R00, R05) — reproducible, and the real lesson.
8. **M10 register mislabel.** The "chlorine setpoint" was written to R05, which is
   the Treatment Pump Speed register (chlorine is R04). Documented correctly; the
   `0_45_40` capstone format is unchanged.
9. **E-stop uptime bug.** The e-stop branch wrote raw seconds to R18 while the
   normal loop wrote minutes; now both write minutes.

## Packaging / consistency

10. **Missing `submit_flag.py` added** (referenced by the old docs, absent from
    the package) — now records typed answers for the grader.
11. **Path drift fixed.** Docs referenced both `/tools/scripts` and
    `/opt/tools/scripts`; only the latter exists. Docs standardized on
    `/opt/tools/scripts`, and a `/tools -> /opt/tools` symlink is added in the
    student image so old paths still resolve.
12. **Module 3 file mismatch.** The file shipped as the hosted "SCADA alarm
    triage" stage while the 10-module scoreboard uses Module 3 = Register
    Mapping. Rewritten as Register Mapping, with the alarm triage kept as an
    optional read-only observation.
13. **Stale bytecode removed** (`__pycache__`/`*.pyc` from the original zip).

## New for the 40-learner workflow

- **`grade` (student-env/tools/scripts/grade.py)** — hybrid auto-probe + typed
  grader; signs results, saves locally, auto-posts.
- **`/api/result`** on the scoring server — accepts signed grader posts, verifies
  the cohort HMAC, upserts latest run.
- **Consolidated scoreboard + `/api/export.csv`** — per-student × per-module
  matrix and CSV.
- **`instructor/merge_results.py`** — offline consolidation of collected result
  files (no server needed).
- **`instructor/docker-compose.scoring.yml`** — standalone central scoring
  server for the cohort.
- **`.env.example`** — per-laptop `STUDENT_ID`, central `SCORING_URL`, shared
  `COHORT_SECRET`.

## Verification performed

Ran the fixed `simulator.py` on pymodbus 3.11.3 and drove the real scripts and
grader against it:
- `read_registers.py` → R00=45 … R19=31337 (addressing correct);
- `read_coils.py` → baseline C0-C3 ON, C4-C7 OFF, C6 clean (no auto-ack);
- `controlled_change.py` → bounded +5% change, flow rose, restored, evidence JSON;
- `scan_modbus.py` → device found; `test_alarm_scenario.py` → 3/3 pass;
- SCADA `app.py` → `/api/status` online, reads registers/coils correctly;
- `grade.py` → all 10 modules PASS 2000/2000 for a full run; partial run
  (wrong M7) → 1750/9, correctly ranked; plant left clean after every run;
- scoring server → live matrix, signed vs forged (`verified` flag), CSV export;
- `merge_results.py` → consolidated collected files offline.
`docker compose config` validates for both compose files; all Python compiles.

> Not verifiable in the build sandbox: a full `docker build`/`up`, because the
> sandbox cannot reach Docker Hub to pull the base images (python-slim, Kali,
> Wireshark). The container layer is declarative and the exact pinned
> dependencies were installed and exercised natively; build on a machine with
> internet (or pre-load images per the Instructor Guide).
