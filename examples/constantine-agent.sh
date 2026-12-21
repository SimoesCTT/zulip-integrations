#!/bin/sh
# Constantine fleet status reporter (READ-ONLY: reports status, never
# receives or executes robot commands).
# Usage: CONSTANTINE_URL=https://bots.example.com/incoming/constantine \
#        INCOMING_SECRET=... ROBOT=arm-01 STATE=running BATTERY=73 \
#        ESTOP=false ./constantine-agent.sh
set -eu
: "${CONSTANTINE_URL:?}" "${INCOMING_SECRET:?}" "${ROBOT:?}"
STATE="${STATE:-idle}"; BATTERY="${BATTERY:-100}"; ESTOP="${ESTOP:-false}"
curl -fsS -X POST "$CONSTANTINE_URL" \
  -H "Content-Type: application/json" \
  -H "X-SimoesCTT-Secret: $INCOMING_SECRET" \
  -d "{\"robot_id\":\"$ROBOT\",\"state\":\"$STATE\",\"battery_percent\":$BATTERY,\"fault_codes\":[],\"estop\":$ESTOP}"
echo
