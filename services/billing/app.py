"""Billing Service (port 5003).

Calculates what the patient pays and keeps invoices.
Endpoints: spec section 5.3.
"""
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

import clients
import config
import models

app = Flask(__name__)
app.json.sort_keys = False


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


def _positive_int(value):
    """Accept 3 or "3"; reject 0, -1, 2.5, "abc", None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value > 0 else None
    if isinstance(value, str) and value.isdigit():
        number = int(value)
        return number if number > 0 else None
    return None


class Downstream(Exception):
    """A dependency failed in a way we report as 404 or 503."""

    def __init__(self, code, message):
        Exception.__init__(self, message)
        self.code = code
        self.message = message


def _fetch_patient_and_doctor(patient_id, doctor_id):
    """Both lookups the calculation needs, with the section 5.3 error mapping."""
    try:
        status, doctor = clients.call(
            "GET", config.DOCTOR_SERVICE_URL, "/api/doctors/%d" % doctor_id
        )
    except clients.ServiceUnavailable:
        raise Downstream("SERVICE_UNAVAILABLE", "Doctor service is unavailable")
    if status == 404:
        raise Downstream("NOT_FOUND", "Doctor %d does not exist" % doctor_id)
    if status != 200 or not isinstance(doctor, dict):
        raise Downstream("SERVICE_UNAVAILABLE", "Doctor service is unavailable")

    try:
        status, patient = clients.call(
            "GET", config.PATIENT_SERVICE_URL, "/api/patients/%d" % patient_id
        )
    except clients.ServiceUnavailable:
        raise Downstream("SERVICE_UNAVAILABLE", "Patient service is unavailable")
    if status == 404:
        raise Downstream("NOT_FOUND", "Patient %d does not exist" % patient_id)
    if status != 200 or not isinstance(patient, dict):
        raise Downstream("SERVICE_UNAVAILABLE", "Patient service is unavailable")

    return patient, doctor


def _breakdown(patient, doctor):
    """Read the patient's plan from our own table, then calculate."""
    plan = None
    plan_code = patient.get("insurance_plan_code")
    if plan_code:
        plan = models.get_plan(plan_code)
    return models.calculate_breakdown(patient, doctor, plan)


def _public(breakdown):
    return {key: value for key, value in breakdown.items() if not key.startswith("_")}


@app.get("/api/billing/plans")
def list_plans():
    """All insurance plans: the JSP register dropdown needs the list.

    Phase 1 asks for Billing GET /plans; section 5.3 spells out only
    /api/billing/plans/{plan_code}. Both are implemented.
    """
    return jsonify(models.list_plans()), 200


@app.get("/api/billing/plans/<plan_code>")
def get_plan(plan_code):
    plan = models.get_plan(plan_code.upper())
    if plan is None:
        return error_response("NOT_FOUND", "Plan %s does not exist" % plan_code, 404)
    return jsonify(plan), 200


@app.post("/api/billing/quote")
def quote():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response("VALIDATION_ERROR", "Request body must be a JSON object", 400)
    patient_id = _positive_int(body.get("patient_id"))
    doctor_id = _positive_int(body.get("doctor_id"))
    if patient_id is None:
        return error_response("VALIDATION_ERROR", "patient_id must be a positive integer", 400)
    if doctor_id is None:
        return error_response("VALIDATION_ERROR", "doctor_id must be a positive integer", 400)

    try:
        patient, doctor = _fetch_patient_and_doctor(patient_id, doctor_id)
    except Downstream as failure:
        status = 404 if failure.code == "NOT_FOUND" else 503
        return error_response(failure.code, failure.message, status)

    return jsonify(_public(_breakdown(patient, doctor))), 200


@app.post("/api/billing/invoices")
def create_invoice():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response("VALIDATION_ERROR", "Request body must be a JSON object", 400)
    appointment_id = _positive_int(body.get("appointment_id"))
    patient_id = _positive_int(body.get("patient_id"))
    doctor_id = _positive_int(body.get("doctor_id"))
    if appointment_id is None:
        return error_response("VALIDATION_ERROR", "appointment_id must be a positive integer", 400)
    if patient_id is None:
        return error_response("VALIDATION_ERROR", "patient_id must be a positive integer", 400)
    if doctor_id is None:
        return error_response("VALIDATION_ERROR", "doctor_id must be a positive integer", 400)

    existing = models.get_invoice(appointment_id)
    if existing is not None:
        return error_response(
            "INVALID_STATUS",
            "Appointment %d already has invoice %d" % (appointment_id, existing["invoice_id"]),
            409,
        )

    try:
        patient, doctor = _fetch_patient_and_doctor(patient_id, doctor_id)
    except Downstream as failure:
        status = 404 if failure.code == "NOT_FOUND" else 503
        return error_response(failure.code, failure.message, status)

    breakdown = _breakdown(patient, doctor)
    try:
        invoice = models.create_invoice(appointment_id, patient_id, breakdown)
    except models.InvoiceExists:
        return error_response(
            "INVALID_STATUS", "Appointment %d already has an invoice" % appointment_id, 409
        )
    return jsonify(invoice), 201


@app.get("/api/billing/invoices/<int:appointment_id>")
def get_invoice(appointment_id):
    invoice = models.get_invoice(appointment_id)
    if invoice is None:
        return error_response(
            "NOT_FOUND", "Appointment %d has no invoice" % appointment_id, 404
        )
    return jsonify(invoice), 200


@app.put("/api/billing/invoices/<int:appointment_id>/cancel")
def cancel_invoice(appointment_id):
    outcome, invoice = models.cancel_invoice(appointment_id)
    if outcome == "NOT_FOUND":
        return error_response(
            "NOT_FOUND", "Appointment %d has no invoice" % appointment_id, 404
        )
    if outcome == "INVALID_STATUS":
        return error_response(
            "INVALID_STATUS",
            "Invoice for appointment %d is already cancelled" % appointment_id,
            409,
        )
    return jsonify(invoice), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.SERVICE_PORT, threaded=True)
