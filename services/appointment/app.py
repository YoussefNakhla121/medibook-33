"""Appointment Service (port 5001).

Coordinates a booking across Patient, Doctor & Schedule, Billing and
Notification (spec section 6.1). Owns the appointments table only.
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
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value > 0 else None
    if isinstance(value, str) and value.isdigit():
        number = int(value)
        return number if number > 0 else None
    return None


@app.post("/api/appointments/book")
def book():
    """The eight steps of spec section 6.1, in order."""
    body = request.get_json(silent=True)

    # Step 1: validate the body.
    if not isinstance(body, dict):
        return error_response("VALIDATION_ERROR", "Request body must be a JSON object", 400)
    patient_id = _positive_int(body.get("patient_id"))
    doctor_id = _positive_int(body.get("doctor_id"))
    slot_id = _positive_int(body.get("slot_id"))
    reason = body.get("reason")
    missing = []
    if patient_id is None:
        missing.append("patient_id")
    if doctor_id is None:
        missing.append("doctor_id")
    if slot_id is None:
        missing.append("slot_id")
    if not isinstance(reason, str):
        missing.append("reason")
    if missing:
        return error_response(
            "VALIDATION_ERROR",
            "These fields are missing or invalid: " + ", ".join(missing),
            400,
        )
    reason = reason.strip()[:255]

    # Step 2: the patient must exist (Patient Service owns patients).
    try:
        status, patient = clients.call(
            "GET", config.PATIENT_SERVICE_URL, "/api/patients/%d" % patient_id
        )
    except clients.ServiceUnavailable:
        return error_response("SERVICE_UNAVAILABLE", "Patient service is unavailable", 503)
    if status == 404:
        return error_response("NOT_FOUND", "Patient %d does not exist" % patient_id, 404)
    if status != 200:
        return error_response("SERVICE_UNAVAILABLE", "Patient service is unavailable", 503)

    # Step 3: the slot must exist and belong to the requested doctor.
    try:
        status, slot = clients.call(
            "GET", config.DOCTOR_SERVICE_URL, "/api/slots/%d" % slot_id
        )
    except clients.ServiceUnavailable:
        return error_response("SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503)
    if status == 404:
        return error_response("NOT_FOUND", "Slot %d does not exist" % slot_id, 404)
    if status != 200 or not isinstance(slot, dict):
        return error_response("SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503)
    if int(slot["doctor_id"]) != doctor_id:
        return error_response(
            "VALIDATION_ERROR",
            "Slot %d belongs to doctor %d, not doctor %d"
            % (slot_id, int(slot["doctor_id"]), doctor_id),
            400,
        )

    # The booking response carries the doctor's name and room.
    try:
        status, doctor = clients.call(
            "GET", config.DOCTOR_SERVICE_URL, "/api/doctors/%d" % doctor_id
        )
    except clients.ServiceUnavailable:
        return error_response("SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503)
    if status == 404:
        return error_response("NOT_FOUND", "Doctor %d does not exist" % doctor_id, 404)
    if status != 200 or not isinstance(doctor, dict):
        return error_response("SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503)

    # Step 4: reserve the slot atomically. Two patients cannot both win.
    try:
        status, reserve_body = clients.call(
            "PUT", config.DOCTOR_SERVICE_URL, "/api/slots/%d/reserve" % slot_id
        )
    except clients.ServiceUnavailable:
        return error_response("SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503)
    if status == 409:
        return error_response(
            "SLOT_NOT_AVAILABLE", "Slot %d is already booked" % slot_id, 409
        )
    if status == 404:
        return error_response("NOT_FOUND", "Slot %d does not exist" % slot_id, 404)
    if status != 200:
        return error_response("SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503)

    # Step 5: save the appointment in our own table.
    appointment = models.create_appointment(patient_id, doctor_id, slot_id, reason)

    # Step 6: the invoice. If Billing fails we compensate and answer 503.
    try:
        status, invoice = clients.call(
            "POST",
            config.BILLING_SERVICE_URL,
            "/api/billing/invoices",
            {
                "appointment_id": appointment["appointment_id"],
                "patient_id": patient_id,
                "doctor_id": doctor_id,
            },
        )
    except clients.ServiceUnavailable:
        status, invoice = None, None

    if status != 201 or not isinstance(invoice, dict):
        _compensate(appointment, slot_id)
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Booking could not be completed: the billing service is unavailable. "
            "The slot was released and the appointment cancelled.",
            503,
        )

    # Step 7: notification. If it fails the booking still succeeds.
    notification = "FAILED"
    try:
        status, _ = clients.call(
            "POST",
            config.NOTIFICATION_SERVICE_URL,
            "/api/notifications/send",
            {"appointment_id": appointment["appointment_id"], "type": "CONFIRMED"},
        )
        if status == 201:
            notification = "SENT"
    except clients.ServiceUnavailable:
        notification = "FAILED"

    # Step 8: the booking response of spec section 5.4.
    return jsonify(
        {
            "appointment_id": appointment["appointment_id"],
            "status": appointment["status"],
            "doctor": {
                "doctor_id": doctor["doctor_id"],
                "name": doctor["name"],
                "room": doctor["room"],
            },
            "slot": {
                "slot_id": slot["slot_id"],
                "slot_date": slot["slot_date"],
                "start_time": slot["start_time"],
            },
            "invoice": {
                "total": invoice["total"],
                "insurance_covered": invoice["insurance_covered"],
                "booking_fee": invoice["booking_fee"],
            },
            "notification": notification,
        }
    ), 201


def _compensate(appointment, slot_id):
    """Undo a half-finished booking: release the slot, cancel the appointment.

    A booking must never leave a slot BOOKED with no appointment, or an
    appointment with no invoice (spec section 6).
    """
    try:
        clients.call("PUT", config.DOCTOR_SERVICE_URL, "/api/slots/%d/release" % slot_id)
    except clients.ServiceUnavailable:
        app.logger.error("compensation failed: slot %s could not be released", slot_id)
    try:
        models.set_status(appointment["appointment_id"], "CANCELLED")
    except Exception:
        app.logger.exception(
            "compensation failed: appointment %s could not be cancelled",
            appointment["appointment_id"],
        )


@app.get("/api/appointments/<int:appointment_id>")
def get_appointment(appointment_id):
    appointment = models.get_appointment(appointment_id)
    if appointment is None:
        return error_response(
            "NOT_FOUND", "Appointment %d does not exist" % appointment_id, 404
        )
    return jsonify(appointment), 200


@app.get("/api/appointments")
def list_appointments():
    patient_id = _positive_int(request.args.get("patient_id"))
    if patient_id is None:
        return error_response(
            "VALIDATION_ERROR", "patient_id query parameter is required", 400
        )
    return jsonify(models.list_by_patient(patient_id)), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.SERVICE_PORT, threaded=True)
