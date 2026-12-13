"""Notification Service (port 5005).

Builds and "sends" the patient's messages. Email and SMS are simulated by
printing to the console, and every message is logged (spec section 5.5).
"""
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

import clients
import config
import models

app = Flask(__name__)
app.json.sort_keys = False

ALLOWED_TYPES = ("CONFIRMED", "CANCELLED", "COMPLETED", "RESCHEDULED")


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
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value > 0 else None
    if isinstance(value, str) and value.isdigit():
        number = int(value)
        return number if number > 0 else None
    return None


def _money(value):
    return "%.2f" % round(float(value), 2)


class Downstream(Exception):
    def __init__(self, message):
        Exception.__init__(self, message)
        self.message = message


def _fetch(method, base_url, path, payload=None):
    """Call a dependency, mapping 404 to NOT_FOUND and transport errors to 503."""
    try:
        return clients.call(method, base_url, path, payload)
    except clients.ServiceUnavailable:
        raise Downstream("A service this notification depends on is unavailable")


def _first_name(name):
    return (name or "").strip().split(" ")[0] if (name or "").strip() else "patient"


def _build_messages(type_, appointment, patient, doctor, slot, total):
    """The EMAIL and SMS texts of spec section 5.5."""
    clinic = config.CLINIC_NAME
    appointment_id = appointment["appointment_id"]
    date = slot["slot_date"]
    time = slot["start_time"]
    room = doctor.get("room") or "-"
    name = patient["name"]
    greeting = _first_name(name)

    if type_ == "CONFIRMED":
        subject = "[%s] Appointment #%d confirmed" % (clinic, appointment_id)
        body = (
            "Dear %s, your appointment with %s is on %s at %s, room %s. "
            "Amount due: %s EGP." % (greeting, doctor["name"], date, time, room, _money(total))
        )
        sms = "%s: Appt #%d confirmed %s %s. Pay %s EGP." % (
            clinic,
            appointment_id,
            date,
            time,
            _money(total),
        )
    elif type_ == "CANCELLED":
        subject = "[%s] Appointment #%d cancelled" % (clinic, appointment_id)
        body = (
            "Dear %s, your appointment with %s on %s at %s has been cancelled. "
            "You can book another slot at any time." % (greeting, doctor["name"], date, time)
        )
        sms = "%s: Appt #%d cancelled %s %s." % (clinic, appointment_id, date, time)
    elif type_ == "COMPLETED":
        subject = "[%s] Appointment #%d completed" % (clinic, appointment_id)
        body = (
            "Dear %s, thank you for visiting %s on %s at %s. "
            "This visit counts towards your loyalty discount." % (greeting, doctor["name"], date, time)
        )
        sms = "%s: Appt #%d completed %s %s. Thank you." % (clinic, appointment_id, date, time)
    else:  # RESCHEDULED (F2, bonus)
        subject = "[%s] Appointment #%d rescheduled" % (clinic, appointment_id)
        body = (
            "Dear %s, your appointment with %s has been moved to %s at %s, room %s."
            % (greeting, doctor["name"], date, time, room)
        )
        sms = "%s: Appt #%d rescheduled to %s %s." % (clinic, appointment_id, date, time)

    email_text = "Subject: %s\nBody: %s" % (subject, body)
    return email_text, sms


@app.post("/api/notifications/send")
def send():
    """The five steps of spec section 5.5."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response("VALIDATION_ERROR", "Request body must be a JSON object", 400)
    appointment_id = _positive_int(body.get("appointment_id"))
    type_ = body.get("type")
    if appointment_id is None:
        return error_response("VALIDATION_ERROR", "appointment_id must be a positive integer", 400)
    if not isinstance(type_, str) or type_.upper() not in ALLOWED_TYPES:
        return error_response(
            "VALIDATION_ERROR",
            "type must be one of " + ", ".join(ALLOWED_TYPES),
            400,
        )
    type_ = type_.upper()

    try:
        # 1. Appointment: patient_id, doctor_id, slot_id.
        status, appointment = _fetch(
            "GET", config.APPOINTMENT_SERVICE_URL, "/api/appointments/%d" % appointment_id
        )
        if status == 404:
            return error_response(
                "NOT_FOUND", "Appointment %d does not exist" % appointment_id, 404
            )
        if status != 200 or not isinstance(appointment, dict):
            raise Downstream("The appointment service is unavailable")

        # 2. Patient: name, email, phone.
        status, patient = _fetch(
            "GET",
            config.PATIENT_SERVICE_URL,
            "/api/patients/%d" % int(appointment["patient_id"]),
        )
        if status == 404:
            return error_response(
                "NOT_FOUND",
                "Patient %d does not exist" % int(appointment["patient_id"]),
                404,
            )
        if status != 200 or not isinstance(patient, dict):
            raise Downstream("The patient service is unavailable")

        # 3. Doctor & Schedule twice: the doctor, then the slot.
        status, doctor = _fetch(
            "GET",
            config.DOCTOR_SERVICE_URL,
            "/api/doctors/%d" % int(appointment["doctor_id"]),
        )
        if status != 200 or not isinstance(doctor, dict):
            if status == 404:
                return error_response(
                    "NOT_FOUND",
                    "Doctor %d does not exist" % int(appointment["doctor_id"]),
                    404,
                )
            raise Downstream("The doctor service is unavailable")

        status, slot = _fetch(
            "GET",
            config.DOCTOR_SERVICE_URL,
            "/api/slots/%d" % int(appointment["slot_id"]),
        )
        if status != 200 or not isinstance(slot, dict):
            if status == 404:
                return error_response(
                    "NOT_FOUND", "Slot %d does not exist" % int(appointment["slot_id"]), 404
                )
            raise Downstream("The doctor service is unavailable")

        # 4. For CONFIRMED only: the invoice total.
        total = 0
        if type_ == "CONFIRMED":
            status, invoice = _fetch(
                "GET",
                config.BILLING_SERVICE_URL,
                "/api/billing/invoices/%d" % appointment_id,
            )
            if status != 200 or not isinstance(invoice, dict):
                raise Downstream("The billing service is unavailable")
            total = invoice["total"]
    except Downstream as failure:
        return error_response("SERVICE_UNAVAILABLE", failure.message, 503)

    # 5. Print both messages and log the two rows.
    email_text, sms_text = _build_messages(type_, appointment, patient, doctor, slot, total)
    print("EMAIL TO: %s" % patient["email"], flush=True)
    for line in email_text.split("\n"):
        print(line, flush=True)
    print("SMS TO: %s | %s" % (patient["phone"], sms_text), flush=True)

    logged = models.save_messages(
        appointment_id, int(patient["patient_id"]), type_, email_text, sms_text
    )
    return jsonify({"logged": logged}), 201


@app.get("/api/notifications")
def list_notifications():
    patient_id = _positive_int(request.args.get("patient_id"))
    if patient_id is None:
        return error_response(
            "VALIDATION_ERROR", "patient_id query parameter is required", 400
        )
    return jsonify(models.list_by_patient(patient_id)), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.SERVICE_PORT, threaded=True)
