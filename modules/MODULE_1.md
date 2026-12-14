# Module 1: Network Reconnaissance

**NARRATIVE:**
You've just arrived at AquaShield's operations center. Your team leader hands you a target brief: "Find the ClearWater PLC. Modbus TCP, port 502. Go."

Before you can attack anything, you need to find it.

---

## OBJECTIVES

By the end of this module, you will:
- [ ] Confirm the target network is reachable
- [ ] Discover the PLC endpoint using a port scan
- [ ] Understand what Modbus TCP is and why port 502 matters

---

## LEARNING CONCEPTS

**What is a PLC?**
A Programmable Logic Controller is a small industrial computer that directly controls physical equipment like pumps, valves, and motors. Unlike IT servers that process data, PLCs process physical reality.

**What is Modbus TCP?**
Modbus is an industrial protocol from 1979. It runs on TCP port 502. It has zero encryption and zero authentication. If you can send a TCP packet to port 502, you can read and write the PLC's memory.

**Hints (Progressive)**

Hint 1 (Thinking): What tool can scan an entire subnet for a specific open port?

Hint 2 (Strategy): You're looking for port 502. Use the `PLC_HOST` and `PLC_PORT` values printed when the student shell opens.

Hint 3 (Execution): `nmap -sT -p "$PLC_PORT" "$PLC_HOST"` verifies the supplied Modbus endpoint. The bundled `scan_modbus.py` helper performs the same check.

---

## SUBMIT YOUR EVIDENCE

1. **The discovered PLC endpoint** (this is your flag)
2. **Number of open ports** you discovered on that host

**Module 1 Flag Format:** Compose sessions use an IP address (for example, `172.28.0.10`). ECS sessions use the task-local address `127.0.0.1`.

---

## HOW THIS IS GRADED  (AUTO)

`grade` confirms the PLC is reachable on Modbus/TCP port 502 from your
workstation. The optional typed-flag flow also accepts the endpoint
(`172.28.0.10` for Compose, `127.0.0.1` for the hosted edition).

---

## NOTES

- **Time Estimate:** 10-15 minutes
- **Difficulty:** Easy
- **Prerequisite:** None
- **Tools:** `nmap`, `ping`, `scan_modbus.py`
