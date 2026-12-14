# OT Water Treatment Lab — Instructor Guide (40-learner edition)

This guide covers running the lab for a cohort (designed for ~40 learners),
consolidating everyone's results into one scoreboard, and the corrected module
solutions. For what each fix changed and why, see `CHANGELOG.md`.

---

## 1. How grading works (hybrid, objective)

Each learner runs one command — `grade` — on their own workstation. It:
- **auto-probes** the hands-on / recon / defence modules by performing each
  action against that learner's PLC and checking the real observable effect
  (reachable, read flag, bounded pump write+restore, e-stop, dosing sabotage,
  coil & register incident detection, incident-response restore), always
  restoring the plant afterward;
- takes **typed** answers for the two pure-knowledge modules (Modbus function
  codes M2 and M7), via `submit 2 3` / `submit 7 0x06`;
- writes a **signed** results file to `~/results/<student-id>.json`; and
- **auto-posts** the result to a scoring server.

Scores are out of **2000**. "Signed/verified" on the scoreboard means the posted
result carried a valid cohort HMAC (set by `COHORT_SECRET`) — a guard against
hand-edited posts. Unverified results are still recorded, just flagged.

---

## 2. Choose how results are consolidated

You get a single consolidated list either way (this build supports both at once):

- **Live (recommended):** run ONE central scoring server that every laptop can
  reach; each `grade` posts to it; you watch a live combined scoreboard and
  export CSV at any time.
- **Offline fallback:** if the classroom LAN blocks laptop→instructor traffic,
  collect each `~/results/<id>.json` at the end and merge them with one script.

### 2a. Start the central scoring server (instructor machine)
```bash
cd instructor
COHORT_SECRET='pick-a-cohort-secret' docker compose -f docker-compose.scoring.yml up --build -d
# find your LAN IP (ipconfig / ip addr); say it is 10.0.0.5
```
Open the live scoreboard at `http://10.0.0.5:5000` and the CSV at
`http://10.0.0.5:5000/api/export.csv`.

### 2b. Point every laptop at it
In each laptop's `.env` (copy from `.env.example`):
```
STUDENT_ID=seat-07                      # unique per laptop
SCORING_URL=http://10.0.0.5:5000        # the central server
COHORT_SECRET=pick-a-cohort-secret      # MUST match the central server
```
Leave `SCORING_URL` unset to keep results on each laptop's own local server
(then use the offline merge below).

### 2c. Offline merge (fallback or air-gapped rooms)
Collect the files (USB / shared folder / upload) into one directory, then:
```bash
COHORT_SECRET='pick-a-cohort-secret' python3 instructor/merge_results.py ./collected -o ./out
# writes out/leaderboard.csv and out/leaderboard.json, and prints a ranked table
```

---

## 3. Pre-class preparation (important for 40 machines)

The full stack is kept as-is, including the Kali workstation (~800 MB) and the
Wireshark GUI image (~1.5 GB). First launch on each laptop pulls/builds ~2 GB.

To avoid 40 machines hammering Docker Hub at once (slow, and subject to pull rate
limits):
- Build/pull once on a reference machine, then distribute images offline:
  ```bash
  # on the reference machine, after `docker compose build` and pulling wireshark:
  docker save -o ot-water-images.tar \
    ot-water-treatment-plc ot-water-treatment-scada \
    ot-water-treatment-student-env ot-water-treatment-scoring-server \
    lscr.io/linuxserver/wireshark:latest
  # on each laptop:
  docker load -i ot-water-images.tar
  ```
  (Image/service names may be prefixed by your compose project name; check
  `docker image ls` after a build.)
- Or run `docker compose pull` / `build` the evening before on all machines.

Sanity check one machine before class:
```bash
docker compose up --build -d
docker exec -it lab-ot-water-student bash -lc 'scan && regs | tail -3'
```

---

## 4. Running the session

1. Learners launch their stack (`docker compose up --build -d`) and enter the
   workstation with a unique `STUDENT_ID`.
2. They work Modules 1-10 (briefs in `/modules`), recording typed answers with
   `submit`.
3. They run `grade`. Results appear on your scoreboard within seconds (live mode)
   or are saved locally (offline mode).
4. You monitor `http://<central>:5000` and export CSV when done.

Reset the central scoreboard between cohorts:
```bash
curl -X POST http://10.0.0.5:5000/api/reset -H 'Content-Type: application/json' \
  -d '{"secret":"instructor_reset_2024"}'   # or your RESET_SECRET
```

---

## 5. Corrected module solutions

All answers are observable on the fixed simulator. (See `scoring-server/ans.txt`.)

| # | Module | Graded | Answer / check |
|---|--------|--------|----------------|
| 1 | Network Recon | auto | PLC reachable on 502 (endpoint 172.28.0.10 / 127.0.0.1) |
| 2 | Protocol ID | typed | `3` (read holding registers) |
| 3 | Register Mapping | auto | R19 = `31337` |
| 4 | Pump Manipulation | auto | bounded R00 +5% raises flow ~14 L/min, restored |
| 5 | Emergency Shutdown | auto | e-stop → R17 = `99` (alarm code; R00 = 0) |
| 6 | Chemical Dosing Sabotage | auto | dosing OFF → R04 ~0.5 mg/L, R17 = `2` |
| 7 | Stealthy Register Tampering | typed | `0x06` (write single register) |
| 8 | IDS — Coils | auto | incident (C3 off, C4 on) → `2` coils differ |
| 9 | IDS — Registers | auto | control setpoints R00,R05 tampered → `2` differ |
| 10 | Incident Response | auto | C4 off, C0-C3 on, R00 40-50, R05 35-45 → `0_45_40` |

Corrections from the original package (full list in `CHANGELOG.md`): M4's "5
alarms", M8's "2 coils" (was polluted by the PLC auto-setting C6), and M9's "7
registers" (defeated by sensor noise) are now all observable; M5/M6 answers are
correctly labelled as alarm codes; M10's R05 is correctly the treatment-pump
setpoint, not chlorine.

---

## 6. Troubleshooting

| Problem | Fix |
|---------|-----|
| `nmap`/`pymodbus` "not found" | Make sure you're inside the container: `docker exec -it lab-ot-water-student bash` |
| Scripts error on `device_id=` | Fixed: the whole stack is pinned to `pymodbus==3.11.3`. Rebuild: `docker compose build --no-cache` |
| Register read returns 0 / flag missing | Fixed addressing (zero-based pad). Ensure you rebuilt the `plc` image |
| Can't connect to PLC | `docker ps` (is `lab-ot-water-plc` up?); the sim warms up ~5-10 s after start |
| SCADA dashboard blank | `docker restart lab-ot-water-scada` |
| Wireshark slow to load | ~1.5 GB image; wait for the pull, or pre-load the tarball (section 3) |
| Results not on scoreboard | Check `SCORING_URL` reachable from the laptop and `COHORT_SECRET` matches; or use the offline merge |
| Scoreboard shows "unverified" | `COHORT_SECRET` on the laptop differs from the server's — align them |
| Student broke the plant | `grade` restores it; or `docker compose down -v && docker compose up -d` |

---

## 7. Scope & ethics

This is a defensive OT/ICS training simulation. The "attacks" flip booleans and
write integers on an in-memory Python model that then prints different numbers —
nothing reaches real equipment. The same `pymodbus` calls are everyday tools for
legitimate ICS engineering. The lessons are the point: Modbus has no
authentication, a physical process is one unauthenticated write away, and
baseline/forensic comparison is how tampering is detected.
