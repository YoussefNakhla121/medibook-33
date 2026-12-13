"""Data access for the Doctor & Schedule Service.

This service owns exactly two tables: doctors and slots (ground rule 1).
All SQL is parameterized (ground rule 7).
"""
import datetime

import mysql.connector

import config


def get_connection():
    """One short-lived connection per request."""
    return mysql.connector.connect(**config.DB_CONFIG)


def _time_str(value):
    """MySQL TIME columns arrive as datetime.timedelta: return HH:MM."""
    if isinstance(value, datetime.timedelta):
        total_seconds = int(value.total_seconds())
        return "%02d:%02d" % (total_seconds // 3600, (total_seconds % 3600) // 60)
    if isinstance(value, datetime.time):
        return value.strftime("%H:%M")
    return str(value)[:5]


def doctor_json(row):
    """Serialise a doctors row: DECIMAL -> float, always 2 decimals."""
    return {
        "doctor_id": row["doctor_id"],
        "name": row["name"],
        "specialty": row["specialty"],
        "consultation_fee": round(float(row["consultation_fee"]), 2),
        "room": row["room"],
    }


def slot_json(row):
    """Serialise a slots row: DATE -> YYYY-MM-DD, TIME -> HH:MM."""
    return {
        "slot_id": row["slot_id"],
        "doctor_id": row["doctor_id"],
        "slot_date": row["slot_date"].isoformat(),
        "start_time": _time_str(row["start_time"]),
        "status": row["status"],
    }


DOCTOR_COLUMNS = "doctor_id, name, specialty, consultation_fee, room"
SLOT_COLUMNS = "slot_id, doctor_id, slot_date, start_time, status"


def list_doctors(specialty=None):
    sql = "SELECT " + DOCTOR_COLUMNS + " FROM doctors"
    params = ()
    if specialty:
        sql += " WHERE specialty = %s"
        params = (specialty,)
    sql += " ORDER BY doctor_id"
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params)
        return [doctor_json(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_doctor(doctor_id):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT " + DOCTOR_COLUMNS + " FROM doctors WHERE doctor_id = %s",
            (doctor_id,),
        )
        row = cursor.fetchone()
        return doctor_json(row) if row else None
    finally:
        conn.close()


def list_available_slots(doctor_id, slot_date=None):
    sql = (
        "SELECT " + SLOT_COLUMNS + " FROM slots "
        "WHERE doctor_id = %s AND status = 'AVAILABLE'"
    )
    params = [doctor_id]
    if slot_date:
        sql += " AND slot_date = %s"
        params.append(slot_date)
    sql += " ORDER BY slot_date, start_time"
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, tuple(params))
        return [slot_json(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_slot(slot_id):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT " + SLOT_COLUMNS + " FROM slots WHERE slot_id = %s",
            (slot_id,),
        )
        row = cursor.fetchone()
        return slot_json(row) if row else None
    finally:
        conn.close()


def reserve_slot(slot_id):
    """Book a slot atomically (spec section 5.1).

    One UPDATE that only matches while the slot is still AVAILABLE. The number
    of changed rows decides the outcome, so two patients clicking Book at the
    same moment cannot both win.
    """
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "UPDATE slots SET status = 'BOOKED' "
            "WHERE slot_id = %s AND status = 'AVAILABLE'",
            (slot_id,),
        )
        changed = cursor.rowcount
        conn.commit()
        cursor.execute(
            "SELECT " + SLOT_COLUMNS + " FROM slots WHERE slot_id = %s",
            (slot_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return "NOT_FOUND", None
        if changed == 0:
            return "NOT_AVAILABLE", slot_json(row)
        return "OK", slot_json(row)
    finally:
        conn.close()


def release_slot(slot_id):
    """Return a booked slot to AVAILABLE, again in one guarded statement."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "UPDATE slots SET status = 'AVAILABLE' "
            "WHERE slot_id = %s AND status = 'BOOKED'",
            (slot_id,),
        )
        changed = cursor.rowcount
        conn.commit()
        cursor.execute(
            "SELECT " + SLOT_COLUMNS + " FROM slots WHERE slot_id = %s",
            (slot_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return "NOT_FOUND", None
        if changed == 0:
            return "INVALID_STATUS", slot_json(row)
        return "OK", slot_json(row)
    finally:
        conn.close()
