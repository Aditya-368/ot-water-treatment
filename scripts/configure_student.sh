#!/usr/bin/env bash
# AquaShield OT Water Treatment Lab
# Student-side setup for the instructor's CENTRAL scoring server.
#
# INSTRUCTOR: edit CENTRAL_SCORING_URL below before committing this script.
# Do NOT put COHORT_SECRET in this public script or in GitHub.
#
# Students run from anywhere:
#   bash scripts/configure_student.sh

set -Eeuo pipefail

# EDIT THIS before publishing the script:
CENTRAL_SCORING_URL="http://10.220.251.10:5000"

CONTAINER_NAME="lab-ot-water-student"

say()  { printf '\n[INFO] %s\n' "$*"; }
warn() { printf '\n[WARN] %s\n' "$*" >&2; }
die()  { printf '\n[ERROR] %s\n' "$*" >&2; exit 1; }

# Locate the repository from this script's location.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/.." && pwd)"

cd "$REPO_ROOT"

[[ -d .git ]] || die "Could not find the Git repository at: $REPO_ROOT"
command -v git >/dev/null 2>&1 || die "Git is not installed."
command -v docker >/dev/null 2>&1 || die "Docker is not installed. Install/start Docker before running this script."
docker compose version >/dev/null 2>&1 || die "Docker Compose v2 is unavailable. Check: docker compose version"

[[ "$CENTRAL_SCORING_URL" != *"REPLACE_WITH_INSTRUCTOR_LAN_IP"* ]] || \
  die "Instructor: edit CENTRAL_SCORING_URL in scripts/configure_student.sh before publishing it."

# Pull the latest repository version. Local .env is not overwritten by Git.
say "Updating the lab repository from GitHub..."
git pull --ff-only

# Ask for a unique ID for this learner/device.
printf '\nEnter your assigned student ID (example: seat-07): '
read -r STUDENT_ID
[[ -n "${STUDENT_ID//[[:space:]]/}" ]] || die "Student ID cannot be empty."
[[ "$STUDENT_ID" =~ ^[A-Za-z0-9._-]+$ ]] || \
  die "Use only letters, numbers, dot, underscore or hyphen in the student ID."

# Ask for the shared secret privately. It must match the instructor server.
printf 'Enter the cohort secret provided by your instructor: '
read -r -s COHORT_SECRET
printf '\n'
[[ -n "$COHORT_SECRET" ]] || die "Cohort secret cannot be empty."

# Confirm that the central server is reachable from the student's host.
say "Checking instructor server: ${CENTRAL_SCORING_URL}/api/health"
python3 - "$CENTRAL_SCORING_URL" <<'PY'
import json, sys, urllib.request
url = sys.argv[1].rstrip("/") + "/api/health"
try:
    with urllib.request.urlopen(url, timeout=6) as response:
        data = json.loads(response.read().decode())
    if data.get("status") != "ok":
        raise RuntimeError(f"Unexpected health response: {data}")
    print(f"[OK] Instructor scoring server reachable: {data}")
except Exception as exc:
    print(f"[ERROR] Cannot reach instructor scoring server at {url}: {exc}", file=sys.stderr)
    print("Check classroom Wi-Fi, instructor IP, port 5000 and firewall.", file=sys.stderr)
    sys.exit(1)
PY

# Back up an existing .env, then update only the three required settings.
if [[ -f .env ]]; then
  backup=".env.backup.$(date +%Y%m%d-%H%M%S)"
  cp -p .env "$backup"
  say "Backed up existing .env to $backup"
fi

export STUDENT_ID COHORT_SECRET
export SCORING_URL="$CENTRAL_SCORING_URL"
umask 077

python3 <<'PY'
import os
from pathlib import Path

path = Path(".env")
lines = path.read_text().splitlines() if path.exists() else []
values = {
    "STUDENT_ID": os.environ["STUDENT_ID"],
    "SCORING_URL": os.environ["SCORING_URL"],
    "COHORT_SECRET": os.environ["COHORT_SECRET"],
}
seen = set()
out = []
for line in lines:
    stripped = line.lstrip()
    key = stripped[1:].lstrip().split("=", 1)[0].strip() if stripped.startswith("#") and "=" in stripped else (
        stripped.split("=", 1)[0].strip() if "=" in stripped else None
    )
    if key in values:
        if key not in seen:
            out.append(f"{key}={values[key]}")
            seen.add(key)
        # Drop duplicate definitions so Compose has one unambiguous value.
    else:
        out.append(line)

for key, value in values.items():
    if key not in seen:
        out.append(f"{key}={value}")

path.write_text("\n".join(out) + "\n")
path.chmod(0o600)
PY

say "Configured .env (the cohort secret is not printed)."
say "Recreating the student workspace so it receives the updated settings..."
docker compose up -d --force-recreate student-env

# Verify that the running student container has the expected non-secret settings.
docker exec "$CONTAINER_NAME" sh -lc \
  'printf "STUDENT_ID=%s\nSCORING_URL=%s\n" "$STUDENT_ID" "$SCORING_URL"' \
  || die "Could not inspect $CONTAINER_NAME. Check: docker compose ps"

# Verify connectivity from inside the student container (not just from the host).
say "Checking instructor server from inside the student container..."
docker exec "$CONTAINER_NAME" python3 -c \
  'import json,os,urllib.request; u=os.environ["SCORING_URL"].rstrip("/")+"/api/health"; d=json.load(urllib.request.urlopen(u,timeout=8)); print("[OK] Container can reach instructor server:",d)' \
  || die "The student container cannot reach the instructor server. Check LAN routing/firewall and try again."

cat <<EOF

[READY] This laptop is configured for the class-wide scoreboard.

Student ID : $STUDENT_ID
Score URL  : $CENTRAL_SCORING_URL

When you have completed the lab, submit/update your score by running:
  docker exec -it $CONTAINER_NAME bash
Then, inside the container:
  grade

Do not share your cohort secret with anyone outside this class.
EOF
