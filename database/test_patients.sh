#!/bin/bash
# Creates the three test patients the spec asks for (section 4): one with no
# insurance, one on BASIC and one on GOLD.
#
# Patients must be created through the API, not with SQL, so their passwords
# are hashed. Start the Patient Service (port 5004) and the Billing Service
# (port 5003) first: the Patient Service checks the plan code with Billing.
#
#   bash database/test_patients.sh
set -u
PATIENT_URL=${PATIENT_URL:-http://localhost:5004}

register() {
  echo "-> $1"
  curl -s -X POST "$PATIENT_URL/api/patients/register" \
    -H 'Content-Type: application/json' \
    -d "$2"
  echo
}

register "no insurance" \
  '{"name":"Nour Hassan","email":"nour@example.com","phone":"01000000001","password":"secret1"}'
register "BASIC insurance" \
  '{"name":"Sara Ibrahim","email":"sara@example.com","phone":"01098765432","password":"secret1","insurance_plan_code":"BASIC"}'
register "GOLD insurance" \
  '{"name":"Mona Adel","email":"mona@example.com","phone":"01111111111","password":"secret1","insurance_plan_code":"GOLD"}'
