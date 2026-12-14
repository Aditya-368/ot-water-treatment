#!/bin/sh
set -eu

# The orchestrator supplies a unique password for every ECS task. The fallback
# keeps the local Compose lab usable while production never relies on it.
: "${STUDENT_PASSWORD:=student}"
printf 'student:%s\n' "$STUDENT_PASSWORD" | chpasswd

# sshd starts a clean login environment for the learner, so task-level ECS
# variables are not inherited by the interactive shell. Persist the safe,
# task-local endpoint values in a profile snippet before accepting SSH.
: "${PLC_HOST:=127.0.0.1}"
: "${PLC_PORT:=502}"
: "${SCORING_URL:=http://127.0.0.1:5000}"
cat > /etc/profile.d/ot-water-runtime.sh <<EOF
export PLC_HOST='$PLC_HOST'
export PLC_PORT='$PLC_PORT'
export SCORING_URL='$SCORING_URL'
EOF
chmod 0644 /etc/profile.d/ot-water-runtime.sh

exec /usr/sbin/sshd -D -e
