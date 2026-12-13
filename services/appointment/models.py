"""Data access for the Appointment Service.

This service owns exactly one table: appointments (ground rule 1).
Slots, patients, invoices and notifications belong to other services and are
only ever reached over HTTP. All SQL is parameterized (ground rule 7).
"""
import mysql.connector

import config

APPOINTMENT_COLUMNS = (
    "appointment_id, patient_id, doctor_id, slot_id, reason, status, "
    "created_at, updated_at"
)


def get_connection():
    return mysql.connector.connect(**config.DB_CONFIG)


def appointment_json(row):
    created_at = row.get("created_at")
    updated_at = row.get("updated_at")
    return {
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "doctor_id": row["doctor_id"],
        "slot_id": row["slot_id"],
        "reason": row["reason"],
        "status": row["status"],
        "created_at": created_at.strftime("%Y-%m-%d %H:%M:%S") if created_at else None,
        "updated_at": updated_at.strftime("%Y-%m-%d %H:%M:%S") if updated_at else None,
    }


def create_appointment(patient_id, doctor_id, slot_id, reason):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO appointments (patient_id, doctor_id, slot_id, reason, status) "
            "VALUES (%s, %s, %s, %s, 'CONFIRMED')",
            (patient_id, doctor_id, slot_id, reason),
        )
        conn.commit()
        appointment_id = cursor.lastrowid
    finally:
        conn.close()
    return get_appointment(appointment_id)


def get_appointment(appointment_id):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT " + APPOINTMENT_COLUMNS + " FROM appointments WHERE appointment_id = %s",
            (appointment_id,),
        )
        row = cursor.fetchone()
        return appointment_json(row) if row else None
    finally:
        conn.close()


def list_by_patient(patient_id):
    """Newest first (spec 5.4)."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT " + APPOINTMENT_COLUMNS + " FROM appointments "
            "WHERE patient_id = %s ORDER BY created_at DESC, appointment_id DESC",
            (patient_id,),
        )
        return [appointment_json(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def set_status(appointment_id, status):
    """Used by the booking compensation path (spec 6.1 step 6).

    Cancel and complete are Phase 3 endpoints; this helper exists now because
    a booking that cannot get an invoice must be rolled back to CANCELLED.
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE appointments SET status = %s WHERE appointment_id = %s",
            (status, appointment_id),
        )
        conn.commit()
    finally:
        conn.close()
    return get_appointment(appointment_id)
