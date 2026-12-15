"""Appointment Service (port 5001).

Coordinates a booking, a cancellation, a completed visit and (F2) a
reschedule across Patient, Doctor & Schedule, Billing and Notification
(spec section 6). Owns the appointments table only.
"""
import datetime
import re

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

import clients
import config
import models

app = Flask(__name__)
app.json.sort_keys = False

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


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


class DependencyDown(Exception):
    """A service we depend on could not be reached: answer 503 (ground rule 5)."""

    def __init__(self, message):
        Exception.__init__(self, message)
        self.message = message


# ---------------------------------------------------------------------------
# Small cached readers for the services this service calls
# ---------------------------------------------------------------------------
def _get(service_name, base_url, path, cache, key):
    """GET a JSON object once per request and remember the answer."""
    if key in cache:
        return cache[key]
    try:
        status, body = clients.call("GET", base_url, path)
    except clients.ServiceUnavailable:
        raise DependencyDown(service_name + " is unavailable")
    if status == 404:
        cache[key] = None
    elif status == 200 and isinstance(body, dict):
        cache[key] = body
    else:
        raise DependencyDown(service_name + " is unavailable")
    return cache[key]


def _slot(slot_id, slots):
    return _get(
        "Doctor service",
        config.DOCTOR_SERVICE_URL,
        "/api/slots/%d" % slot_id,
        slots,
        slot_id,
    )


def _doctor(doctor_id, doctors):
    return _get(
        "Doctor service",
        config.DOCTOR_SERVICE_URL,
        "/api/doctors/%d" % doctor_id,
        doctors,
        doctor_id,
    )


def _patient(patient_id, patients):
    return _get(
        "Patient service",
        config.PATIENT_SERVICE_URL,
        "/api/patients/%d" % patient_id,
        patients,
        patient_id,
    )


def _enrich(appointment, slots, doctors, patients=None):
    """Add the doctor, the slot and (for the dashboard) the patient's name.

    The appointments table has no date column, so the date of an appointment
    is always read from the Doctor & Schedule Service (spec section 5.6 F1).
    """
    body = dict(appointment)
    slot = _slot(int(appointment["slot_id"]), slots)
    body["slot"] = None if slot is None else {
        "slot_id": slot["slot_id"],
        "slot_date": slot["slot_date"],
        "start_time": slot["start_time"],
    }
    doctor = _doctor(int(appointment["doctor_id"]), doctors)
    body["doctor"] = None if doctor is None else {
        "doctor_id": doctor["doctor_id"],
        "name": doctor["name"],
        "room": doctor["room"],
    }
    if patients is not None:
        patient = _patient(int(appointment["patient_id"]), patients)
        body["patient_name"] = None if patient is None else patient["name"]
    return body


def _notify(appointment_id, type_):
    """"SENT" when the Notification Service logged the messages, else "FAILED".

    A notification failure never fails the operation itself (spec 6.1 step 7,
    6.2 step 5, 6.3 step 4).
    """
    try:
        status, _ = clients.call(
            "POST",
            config.NOTIFICATION_SERVICE_URL,
            "/api/notifications/send",
            {"appointment_id": appointment_id, "type": type_},
        )
    except clients.ServiceUnavailable:
        return "FAILED"
    return "SENT" if status == 201 else "FAILED"


def _release_slot(slot_id):
    """Return (outcome, detail) for the release call.

    outcome is one of "OK", "MISSING" (no such slot: nothing to free),
    "NOT_BOOKED" (already free) or "DOWN".
    """
    try:
        status, body = clients.call(
            "PUT", config.DOCTOR_SERVICE_URL, "/api/slots/%d/release" % slot_id
        )
    except clients.ServiceUnavailable:
        return "DOWN", None
    if status == 200:
        return "OK", body
    if status == 404:
        return "MISSING", body
    if status == 409:
        return "NOT_BOOKED", body
    return "DOWN", body


def _reserve_slot(slot_id):
    """Return (outcome, detail): "OK", "TAKEN", "MISSING" or "DOWN"."""
    try:
        status, body = clients.call(
            "PUT", config.DOCTOR_SERVICE_URL, "/api/slots/%d/reserve" % slot_id
        )
    except clients.ServiceUnavailable:
        return "DOWN", None
    if status == 200:
        return "OK", body
    if status == 409:
        return "TAKEN", body
    if status == 404:
        return "MISSING", body
    return "DOWN", body


def _restore_status(appointment_id, from_status, to_status="CONFIRMED"):
    """Compensation: put the appointment back the way it was."""
    try:
        return models.claim_status(appointment_id, from_status, to_status)
    except Exception:
        app.logger.exception(
            "compensation failed: appointment %s could not go back to %s",
            appointment_id,
            to_status,
        )
        return False


# ---------------------------------------------------------------------------
# Booking (spec 6.1)
# ---------------------------------------------------------------------------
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
        _compensate_booking(appointment, slot_id)
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Booking could not be completed: the billing service is unavailable. "
            "The slot was released and the appointment cancelled.",
            503,
        )

    # Step 7: notification. If it fails the booking still succeeds.
    notification = _notify(appointment["appointment_id"], "CONFIRMED")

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


def _compensate_booking(appointment, slot_id):
    """Undo a half-finished booking: release the slot, cancel the appointment.

    A booking must never leave a slot BOOKED with no appointment, or an
    appointment with no invoice (spec section 6).
    """
    outcome, _ = _release_slot(slot_id)
    if outcome == "DOWN":
        app.logger.error("compensation failed: slot %s could not be released", slot_id)
    try:
        models.set_status(appointment["appointment_id"], "CANCELLED")
    except Exception:
        app.logger.exception(
            "compensation failed: appointment %s could not be cancelled",
            appointment["appointment_id"],
        )


# ---------------------------------------------------------------------------
# Cancel (spec 6.2)
# ---------------------------------------------------------------------------
@app.put("/api/appointments/<int:appointment_id>/cancel")
def cancel_appointment(appointment_id):
    """Steps of spec 6.2, with compensation when a dependency fails.

    The appointment, its slot and its invoice have to agree with each other:
    a CANCELLED appointment must not keep its slot BOOKED and must not keep a
    live invoice. So when Doctor & Schedule or Billing cannot be reached the
    cancellation is rolled back and the caller gets a clean 503 to retry.
    """
    appointment = models.get_appointment(appointment_id)
    if appointment is None:
        return error_response(
            "NOT_FOUND", "Appointment %d does not exist" % appointment_id, 404
        )
    if appointment["status"] != "CONFIRMED":
        return error_response(
            "INVALID_STATUS",
            "Appointment %d is %s; only a CONFIRMED appointment can be cancelled"
            % (appointment_id, appointment["status"]),
            409,
        )

    # Step 2: CONFIRMED -> CANCELLED, guarded, so a double click cannot win twice.
    if not models.claim_status(appointment_id, "CONFIRMED", "CANCELLED"):
        return error_response(
            "INVALID_STATUS",
            "Appointment %d is no longer CONFIRMED" % appointment_id,
            409,
        )

    slot_id = int(appointment["slot_id"])

    # Step 3: give the slot back.
    outcome, _ = _release_slot(slot_id)
    if outcome == "DOWN":
        _restore_status(appointment_id, "CANCELLED")
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Cancellation could not be completed: the doctor service is unavailable. "
            "The appointment is still CONFIRMED, please try again.",
            503,
        )

    # Step 4: cancel the invoice.
    try:
        status, invoice_body = clients.call(
            "PUT",
            config.BILLING_SERVICE_URL,
            "/api/billing/invoices/%d/cancel" % appointment_id,
        )
    except clients.ServiceUnavailable:
        status, invoice_body = None, None
    if status not in (200, 404, 409):
        # Billing is down (or answered garbage): put the slot and the status back.
        restored = _re_reserve(slot_id) and _restore_status(appointment_id, "CANCELLED")
        if not restored:
            return error_response(
                "SERVICE_UNAVAILABLE",
                "Appointment %d was cancelled but its invoice could not be cancelled "
                "because the billing service is unavailable." % appointment_id,
                503,
            )
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Cancellation could not be completed: the billing service is unavailable. "
            "The slot is booked again and the appointment is still CONFIRMED, "
            "please try again.",
            503,
        )

    # Step 5: tell the patient. A failure here does not fail the cancellation.
    notification = _notify(appointment_id, "CANCELLED")

    # Step 6: the updated appointment.
    updated = models.get_appointment(appointment_id)
    body = dict(updated)
    body["notification"] = notification
    return jsonify(body), 200


def _re_reserve(slot_id):
    """Compensation helper: take the slot back after it was released."""
    outcome, _ = _reserve_slot(slot_id)
    if outcome == "OK":
        return True
    if outcome == "TAKEN":
        app.logger.error(
            "compensation incomplete: slot %s was taken again by another booking", slot_id
        )
    return False


# ---------------------------------------------------------------------------
# Complete (spec 6.3)
# ---------------------------------------------------------------------------
@app.put("/api/appointments/<int:appointment_id>/complete")
def complete_appointment(appointment_id):
    """Steps of spec 6.3.

    Marking the visit and counting it for the loyalty discount belong
    together: if the Patient Service cannot add the visit, the appointment
    goes back to CONFIRMED and the caller gets a 503 to retry, so a COMPLETED
    visit is never one the patient did not get credit for.
    """
    appointment = models.get_appointment(appointment_id)
    if appointment is None:
        return error_response(
            "NOT_FOUND", "Appointment %d does not exist" % appointment_id, 404
        )
    if appointment["status"] != "CONFIRMED":
        return error_response(
            "INVALID_STATUS",
            "Appointment %d is %s; only a CONFIRMED appointment can be completed"
            % (appointment_id, appointment["status"]),
            409,
        )

    # Step 2: CONFIRMED -> COMPLETED.
    if not models.claim_status(appointment_id, "CONFIRMED", "COMPLETED"):
        return error_response(
            "INVALID_STATUS",
            "Appointment %d is no longer CONFIRMED" % appointment_id,
            409,
        )

    # Step 3: count the visit, which is how the loyalty discount is reached.
    patient_id = int(appointment["patient_id"])
    try:
        status, _ = clients.call(
            "PUT", config.PATIENT_SERVICE_URL, "/api/patients/%d/visits" % patient_id
        )
    except clients.ServiceUnavailable:
        _restore_status(appointment_id, "COMPLETED")
        return error_response(
            "SERVICE_UNAVAILABLE",
            "The visit could not be counted: the patient service is unavailable. "
            "The appointment is still CONFIRMED, please try again.",
            503,
        )
    if status == 404:
        _restore_status(appointment_id, "COMPLETED")
        return error_response("NOT_FOUND", "Patient %d does not exist" % patient_id, 404)
    if status != 200:
        _restore_status(appointment_id, "COMPLETED")
        return error_response(
            "SERVICE_UNAVAILABLE",
            "The visit could not be counted: the patient service is unavailable. "
            "The appointment is still CONFIRMED, please try again.",
            503,
        )

    # Step 4: tell the patient. A failure here does not fail the completion.
    notification = _notify(appointment_id, "COMPLETED")

    # Step 5: the updated appointment.
    updated = models.get_appointment(appointment_id)
    body = dict(updated)
    body["notification"] = notification
    return jsonify(body), 200


# ---------------------------------------------------------------------------
# Reschedule (F2, bonus)
# ---------------------------------------------------------------------------
@app.put("/api/appointments/<int:appointment_id>/reschedule")
def reschedule_appointment(appointment_id):
    """Move a CONFIRMED appointment to another slot of the same doctor.

    Spec section 5.6 F2: reserve the new slot first, then release the old one,
    then update the appointment, then notify with RESCHEDULED. The invoice does
    not change because the doctor and the fee stay the same.
    """
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return error_response("VALIDATION_ERROR", "Request body must be a JSON object", 400)
    new_slot_id = _positive_int(body.get("new_slot_id"))
    if new_slot_id is None:
        return error_response(
            "VALIDATION_ERROR", "new_slot_id must be a positive integer", 400
        )

    appointment = models.get_appointment(appointment_id)
    if appointment is None:
        return error_response(
            "NOT_FOUND", "Appointment %d does not exist" % appointment_id, 404
        )
    if appointment["status"] != "CONFIRMED":
        return error_response(
            "INVALID_STATUS",
            "Appointment %d is %s; only a CONFIRMED appointment can be rescheduled"
            % (appointment_id, appointment["status"]),
            409,
        )

    old_slot_id = int(appointment["slot_id"])
    if new_slot_id == old_slot_id:
        return error_response(
            "VALIDATION_ERROR",
            "Appointment %d is already booked on slot %d" % (appointment_id, new_slot_id),
            400,
        )

    slots = {}
    try:
        new_slot = _slot(new_slot_id, slots)
    except DependencyDown as failure:
        return error_response("SERVICE_UNAVAILABLE", failure.message, 503)
    if new_slot is None:
        return error_response(
            "NOT_FOUND", "Slot %d does not exist" % new_slot_id, 404
        )
    if int(new_slot["doctor_id"]) != int(appointment["doctor_id"]):
        return error_response(
            "VALIDATION_ERROR",
            "A reschedule keeps the same doctor: slot %d belongs to doctor %d"
            % (new_slot_id, int(new_slot["doctor_id"])),
            400,
        )

    # 1. Reserve the new slot.
    outcome, _ = _reserve_slot(new_slot_id)
    if outcome == "TAKEN":
        return error_response(
            "SLOT_NOT_AVAILABLE", "Slot %d is already booked" % new_slot_id, 409
        )
    if outcome == "MISSING":
        return error_response("NOT_FOUND", "Slot %d does not exist" % new_slot_id, 404)
    if outcome != "OK":
        return error_response("SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503)

    # 2. Release the old slot. If that fails, undo step 1.
    released, _ = _release_slot(old_slot_id)
    if released == "DOWN":
        _release_slot(new_slot_id)
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Reschedule could not be completed: the doctor service is unavailable. "
            "The appointment is unchanged, please try again.",
            503,
        )

    # 3. Point the appointment at the new slot.
    try:
        moved = models.set_slot(appointment_id, new_slot_id)
    except Exception:
        app.logger.exception("reschedule failed while saving appointment %s", appointment_id)
        moved = False
    if not moved:
        # Put everything back: the old slot booked again, the new one free.
        _release_slot(new_slot_id)
        _reserve_slot(old_slot_id)
        return error_response(
            "SERVICE_UNAVAILABLE",
            "Reschedule could not be saved. The appointment is unchanged, please try again.",
            503,
        )

    # 4. Tell the patient (a failure here does not fail the reschedule).
    notification = _notify(appointment_id, "RESCHEDULED")

    updated = models.get_appointment(appointment_id)
    body = dict(updated)
    body["notification"] = notification
    return jsonify(body), 200


# ---------------------------------------------------------------------------
# Reads
# ---------------------------------------------------------------------------
@app.get("/api/appointments/<int:appointment_id>")
def get_appointment(appointment_id):
    appointment = models.get_appointment(appointment_id)
    if appointment is None:
        return error_response(
            "NOT_FOUND", "Appointment %d does not exist" % appointment_id, 404
        )
    try:
        body = _enrich(appointment, {}, {})
    except DependencyDown as failure:
        return error_response("SERVICE_UNAVAILABLE", failure.message, 503)
    return jsonify(body), 200


@app.get("/api/appointments")
def list_appointments():
    """`?patient_id=` for one patient, `?doctor_id=&date=` for the F1 dashboard.

    Every row is enriched with its doctor and its slot, because the
    appointments table has no date column: the date always comes from the
    Doctor & Schedule Service.
    """
    patient_id = _positive_int(request.args.get("patient_id"))
    doctor_id = _positive_int(request.args.get("doctor_id"))
    date = request.args.get("date")

    if patient_id is None and doctor_id is None:
        return error_response(
            "VALIDATION_ERROR",
            "patient_id or doctor_id query parameter is required",
            400,
        )
    if date is not None:
        if not DATE_RE.match(date) or not _is_real_date(date):
            return error_response("VALIDATION_ERROR", "date must be YYYY-MM-DD", 400)

    if patient_id is not None:
        appointments = models.list_by_patient(patient_id)
    else:
        appointments = models.list_by_doctor(doctor_id)

    slots = {}
    doctors = {}
    patients = {} if doctor_id is not None else None
    try:
        enriched = []
        for appointment in appointments:
            body = _enrich(appointment, slots, doctors, patients)
            if date is not None:
                slot = body["slot"]
                if slot is None or slot["slot_date"] != date:
                    continue
            enriched.append(body)
    except DependencyDown as failure:
        return error_response("SERVICE_UNAVAILABLE", failure.message, 503)

    return jsonify(enriched), 200


def _is_real_date(value):
    try:
        datetime.date.fromisoformat(value)
        return True
    except ValueError:
        return False


if __name__ == "__main__":
    # threaded=True keeps the service answering while it is itself waiting on
    # another service (the Appointment <-> Notification call back in 6.1).
    app.run(host="0.0.0.0", port=config.SERVICE_PORT, threaded=True)
