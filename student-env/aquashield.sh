export PS1="\[\033[01;32m\][AquaShield]\[\033[00m\] \w\$ "

# Compose supplies fixed addresses; ECS supplies task-local loopback addresses.
: "${PLC_HOST:=172.28.0.10}"
: "${PLC_PORT:=502}"
: "${SCORING_URL:=http://172.28.0.99:5000}"
# STUDENT_ID defaults to the container hostname but should be set per learner,
# e.g.  export STUDENT_ID="alice01"   (see /modules/README or the grade command).
: "${STUDENT_ID:=$(hostname)}"
export PLC_HOST PLC_PORT SCORING_URL STUDENT_ID

echo ""
echo "+==============================================+"
echo "|     AquaShield OT Security Workstation       |"
printf '|   Target PLC: %-30s |\n' "${PLC_HOST}:${PLC_PORT}"
printf '|   Scoring:    %-30s |\n' "${SCORING_URL}"
printf '|   Student ID: %-30s |\n' "${STUDENT_ID}"
echo "+==============================================+"
echo "|  recon:   scan | regs | coils                |"
echo "|  grade:   grade        (runs the assessment) |"
echo "|  typed:   submit <module> <answer>           |"
echo "|  score:   score        (leaderboard)         |"
echo "+==============================================+"
echo ""

alias target='echo "${PLC_HOST}"'
alias scan='python3 /opt/tools/scripts/scan_modbus.py'
alias regs='python3 /opt/tools/scripts/read_registers.py'
alias coils='python3 /opt/tools/scripts/read_coils.py'
alias grade='python3 /opt/tools/scripts/grade.py'
alias submit='python3 /opt/tools/scripts/submit_flag.py'
alias score='curl -s "${SCORING_URL}/api/leaderboard" | python3 -m json.tool'
