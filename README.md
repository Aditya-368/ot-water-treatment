# Lab: OT Water Treatment Plant — AquaShield Security Assessment
## ClearWater Municipal Utilities

A hands-on OT/ICS security lab. You assess an intentionally insecure Modbus-TCP
PLC that drives a **simulated** water treatment plant: map the network, read and
write PLC memory, watch the physical process react on the SCADA dashboard, then
switch to the defender's seat and restore safe operation.

> Training simulation only. No physical equipment, chemicals, or infrastructure
> exist — every "attack" acts on an in-memory Python model.

Target network: `172.28.0.0/16` · PLC: `172.28.0.10:502` (Modbus TCP)

> **Workshop materials** (slides, walkthrough video, tutorial links) are in
> [`workshop/`](./workshop/) — see [`workshop/TUTORIALS.md`](./workshop/TUTORIALS.md).

---

## Getting started

### 1. Launch the lab
```bash
docker compose up --build -d
```
Give it ~60 seconds the first time (image builds + plant warm-up).

Services on your machine:
- SCADA dashboard — http://localhost:3000
- Scoreboard — http://localhost:5000
- Wireshark — https://localhost:3001

### 2. Set your identity and enter the workstation
```bash
# put your id in .env first (copy .env.example to .env and set STUDENT_ID),
# or export it for this shell:
docker exec -it -e STUDENT_ID="your-name" lab-ot-water-student bash
```
You land in a Kali shell with `nmap`, `python3`, and `pymodbus`, plus helper
aliases: `scan`, `regs`, `coils`, `grade`, `submit`, `score`.

### 3. Work the 10 modules
Briefs are in `/modules/` in the container, or at http://localhost:5000/modules/MODULE_1.md.

| # | Module | Pts | Graded |
|---|--------|-----|--------|
| 1 | Network Recon | 100 | auto |
| 2 | Protocol Identification | 100 | typed |
| 3 | Register Mapping | 150 | auto |
| 4 | Pump Manipulation | 200 | auto |
| 5 | Emergency Shutdown | 200 | auto |
| 6 | Chemical Dosing Sabotage | 250 | auto |
| 7 | Stealthy Register Tampering | 250 | typed |
| 8 | Intrusion Detection (Coils) | 200 | auto |
| 9 | Intrusion Detection (Registers) | 200 | auto |
| 10 | Incident Response | 350 | auto |

For the two **typed** (knowledge) modules, record your answers as you go:
```bash
submit 2 3
submit 7 0x06
```

### 4. Get graded
```bash
grade
```
`grade` runs the whole assessment against your PLC: it checks reachability and
read access, performs the bounded pump change, the e-stop and dosing scenarios,
the coil/register incident detection, and the incident-response restore —
verifying the real effect each time and **leaving the plant safe**. It then:
- prints your per-module result and score (out of 2000),
- saves a signed results file to `~/results/<your-id>.json`, and
- posts your result to the scoreboard automatically.

Re-run `grade` as often as you like; the latest run counts.

### 5. Watch the scoreboard
http://localhost:5000 shows every participant's per-module completion matrix and
score. `score` prints the leaderboard JSON from the shell.

---

## Resetting the lab
```bash
docker compose down -v && docker compose up --build -d
```

## Notes
- **Modbus has no authentication** — if you can reach port 502 you can read and
  write the PLC. That is the whole point.
- **Watch the SCADA dashboard while you work** — you'll see the process react.
- The `grade` command always restores the plant; if you break something badly by
  hand, just run `grade` (or reset as above).
