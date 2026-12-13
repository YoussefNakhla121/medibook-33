"""Doctor & Schedule Service (port 5002).

Owns the doctors and slots tables and calls no other service.
Endpoints: spec section 5.1.
"""
import datetime
import re

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

import config
import models

app = Flask(__name__)
app.json.sort_keys = False

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def error_response(code, message, status):
    """The one error format every service returns (ground rule 3)."""
    return jsonify({"error": {"code": code, "message": message}}), status


@app.errorhandler(HTTPException)
def handle_http_exception(exc):
    """Never answer with an HTML error page (ground rule 5)."""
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


@app.get("/api/doctors")
def get_doctors():
    specialty = request.args.get("specialty")
    return jsonify(models.list_doctors(specialty)), 200


@app.get("/api/doctors/<int:doctor_id>")
def get_doctor(doctor_id):
    doctor = models.get_doctor(doctor_id)
    if doctor is None:
        return error_response("NOT_FOUND", "Doctor %d does not exist" % doctor_id, 404)
    return jsonify(doctor), 200


@app.get("/api/doctors/<int:doctor_id>/slots")
def get_doctor_slots(doctor_id):
    date = request.args.get("date")
    if date is not None:
        if not DATE_RE.match(date):
            return error_response("VALIDATION_ERROR", "date must be YYYY-MM-DD", 400)
        try:
            datetime.date.fromisoformat(date)
        except ValueError:
            return error_response("VALIDATION_ERROR", "date is not a real date", 400)
    if models.get_doctor(doctor_id) is None:
        return error_response("NOT_FOUND", "Doctor %d does not exist" % doctor_id, 404)
    return jsonify(models.list_available_slots(doctor_id, date)), 200


@app.get("/api/slots/<int:slot_id>")
def get_slot(slot_id):
    slot = models.get_slot(slot_id)
    if slot is None:
        return error_response("NOT_FOUND", "Slot %d does not exist" % slot_id, 404)
    return jsonify(slot), 200


@app.put("/api/slots/<int:slot_id>/reserve")
def reserve_slot(slot_id):
    outcome, slot = models.reserve_slot(slot_id)
    if outcome == "NOT_FOUND":
        return error_response("NOT_FOUND", "Slot %d does not exist" % slot_id, 404)
    if outcome == "NOT_AVAILABLE":
        return error_response("SLOT_NOT_AVAILABLE", "Slot %d is already booked" % slot_id, 409)
    return jsonify(slot), 200


@app.put("/api/slots/<int:slot_id>/release")
def release_slot(slot_id):
    outcome, slot = models.release_slot(slot_id)
    if outcome == "NOT_FOUND":
        return error_response("NOT_FOUND", "Slot %d does not exist" % slot_id, 404)
    if outcome == "INVALID_STATUS":
        return error_response("INVALID_STATUS", "Slot %d is not booked" % slot_id, 409)
    return jsonify(slot), 200


if __name__ == "__main__":
    # threaded=True keeps the service answering while it is itself waiting on
    # another service (the Appointment <-> Notification call back in 6.1).
    app.run(host="0.0.0.0", port=config.SERVICE_PORT, threaded=True)
