#!/usr/bin/env python3
"""Scan the OT network for Modbus devices."""
import os
import socket

host = os.environ.get("PLC_HOST", "172.28.0.10")
port = int(os.environ.get("PLC_PORT", "502"))

print(f"Checking configured Modbus target {host}:{port}...\n")
found = []
sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.settimeout(0.3)
if sock.connect_ex((host, port)) == 0:
    print(f"  [+] FOUND Modbus device at {host}:{port}")
    found.append(host)
sock.close()

print(f"\nScan complete. Found {len(found)} Modbus device(s).")
