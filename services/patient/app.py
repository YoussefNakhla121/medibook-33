"""Patient Service (port 5004).

Manages patient accounts, login and visit history.
Endpoints: spec section 5.2.
"""
import re

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash

import clients
import config
import models

app = Flask(__name__)
app.json.sort_keys = False

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+$")
PHONE_RE = re.compile(r"^01\d{9}$")
MIN_PASSWORD_LENGTH = 6


def error_response(code, message, status):
    return jsonify({"error": {"code": code, "message": message}}), status


@app.errorhandler(HTTPException)
def handle_http_exception(exc):
    if exc.code == 404:
        return error_response("NOT_FOUND", "Resource not found", 404)
    if exc.code == 405:
        return error_response("METHOD_NOT_ALLOWED", "Method not allowed", 405)
    return error_response("HTTP_ERROR", exc.description or "Request failed", exc.code or 500)


@app.errorhandler(Exception)
def handle_unexpected(exc):
    app.logger.exception("unexpected error")
    return error_response("INTERNAL_ERROR", "Unexpected server error", 500)


@app.get("/health")
def health():
    return jsonify({"service": config.SERVICE_NAME, "status": "UP"})


def _validate_registration(body):
    """Return an error message, or None when the body is valid."""
    if not isinstance(body, dict):
        return "Request body must be a JSON object"
    name = body.get("name")
    email = body.get("email")
    phone = body.get("phone")
    password = body.get("password")
    if not isinstance(name, str) or not name.strip():
        return "name is required"
    if not isinstance(email, str) or not EMAIL_RE.match(email.strip()):
        return "email must contain @"
    if not isinstance(phone, str) or not PHONE_RE.match(phone.strip()):
        return "phone must be 11 digits starting with 01"
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        return "password must be at least 6 characters"
    plan = body.get("insurance_plan_code")
    if plan is not None and not isinstance(plan, str):
        return "insurance_plan_code must be a string"
    return None


@app.post("/api/patients/register")
def register():
    body = request.get_json(silent=True)
    problem = _validate_registration(body)
    if problem:
        return error_response("VALIDATION_ERROR", problem, 400)

    name = body["name"].strip()
    email = body["email"].strip()
    phone = body["phone"].strip()
    password = body["password"]
    plan_code = body.get("insurance_plan_code")
    if isinstance(plan_code, str) and plan_code.strip():
        plan_code = plan_code.strip().upper()
    else:
        plan_code = None

    if plan_code is not None:
        try:
            status, _ = clients.call(
                "GET", config.BILLING_SERVICE_URL, "/api/billing/plans/" + plan_code
            )
        except clients.ServiceUnavailable:
            return error_response(
                "SERVICE_UNAVAILABLE", "Billing service is unavailable", 503
            )
        if status == 404:
            return error_response(
                "VALIDATION_ERROR", "Insurance plan %s does not exist" % plan_code, 400
            )
        if status != 200:
            return error_response(
                "SERVICE_UNAVAILABLE", "Billing service is unavailable", 503
            )

    try:
        patient = models.create_patient(name, email, phone, password, plan_code)
    except models.EmailExists:
        return error_response("EMAIL_EXISTS", "Email %s is already registered" % email, 409)
    return jsonify(patient), 201


@app.post("/api/patients/login")
def login():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response("VALIDATION_ERROR", "Request body must be a JSON object", 400)
    email = body.get("email")
    password = body.get("password")
    if not isinstance(email, str) or not email.strip():
        return error_response("VALIDATION_ERROR", "email is required", 400)
    if not isinstance(password, str) or not password:
        return error_response("VALIDATION_ERROR", "password is required", 400)

    row = models.find_by_email(email.strip())
    if row is None or not check_password_hash(row["password_hash"], password):
        return error_response("INVALID_CREDENTIALS", "Wrong email or password", 401)
    return jsonify({"patient_id": row["patient_id"], "name": row["name"]}), 200


@app.get("/api/patients/<int:patient_id>")
def get_patient(patient_id):
    patient = models.get_patient(patient_id)
    if patient is None:
        return error_response("NOT_FOUND", "Patient %d does not exist" % patient_id, 404)
    return jsonify(patient), 200


@app.put("/api/patients/<int:patient_id>/visits")
def add_visit(patient_id):
    patient = models.add_visit(patient_id)
    if patient is None:
        return error_response("NOT_FOUND", "Patient %d does not exist" % patient_id, 404)
    return jsonify(patient), 200


@app.get("/api/patients/<int:patient_id>/appointments")
def get_patient_appointments(patient_id):
    """Profile plus the patient's appointments (spec 5.2).

    The appointments belong to the Appointment Service, so this service asks
    for them over HTTP and never reads the appointments table (ground rule 1).
    """
    patient = models.get_patient(patient_id)
    if patient is None:
        return error_response("NOT_FOUND", "Patient %d does not exist" % patient_id, 404)

    try:
        status, appointments = clients.call(
            "GET",
            config.APPOINTMENT_SERVICE_URL,
            "/api/appointments?patient_id=%d" % patient_id,
        )
    except clients.ServiceUnavailable:
        return error_response(
            "SERVICE_UNAVAILABLE", "Appointment service is unavailable", 503
        )
    if status != 200 or not isinstance(appointments, list):
        return error_response(
            "SERVICE_UNAVAILABLE", "Appointment service is unavailable", 503
        )

    return jsonify({"patient": patient, "appointments": appointments}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.SERVICE_PORT, threaded=True)
