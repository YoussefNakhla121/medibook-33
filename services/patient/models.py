"""Data access for the Patient Service.

This service owns exactly one table: patients (ground rule 1).
All SQL is parameterized (ground rule 7). password_hash is never returned.
"""
import mysql.connector
from mysql.connector import errorcode
from werkzeug.security import generate_password_hash

import config


def get_connection():
    return mysql.connector.connect(**config.DB_CONFIG)


def patient_json(row):
    """Public representation of a patient: no password_hash, ever."""
    return {
        "patient_id": row["patient_id"],
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
        "insurance_plan_code": row["insurance_plan_code"],
        "completed_visits": row["completed_visits"],
    }


PATIENT_COLUMNS = (
    "patient_id, name, email, phone, insurance_plan_code, completed_visits"
)


class EmailExists(Exception):
    """The email address is already registered."""


def create_patient(name, email, phone, password, insurance_plan_code):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "INSERT INTO patients (name, email, phone, password_hash, insurance_plan_code) "
            "VALUES (%s, %s, %s, %s, %s)",
            (
                name,
                email,
                phone,
                generate_password_hash(password),
                insurance_plan_code,
            ),
        )
        conn.commit()
        patient_id = cursor.lastrowid
    except mysql.connector.IntegrityError as exc:
        conn.rollback()
        if exc.errno == errorcode.ER_DUP_ENTRY:
            raise EmailExists(email)
        raise
    finally:
        conn.close()
    return get_patient(patient_id)


def get_patient(patient_id):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT " + PATIENT_COLUMNS + " FROM patients WHERE patient_id = %s",
            (patient_id,),
        )
        row = cursor.fetchone()
        return patient_json(row) if row else None
    finally:
        conn.close()


def find_by_email(email):
    """Internal use only: includes the password hash for login."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT patient_id, name, email, password_hash FROM patients WHERE email = %s",
            (email,),
        )
        return cursor.fetchone()
    finally:
        conn.close()


def add_visit(patient_id):
    """+1 completed visit (called by the Appointment Service only)."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE patients SET completed_visits = completed_visits + 1 "
            "WHERE patient_id = %s",
            (patient_id,),
        )
        changed = cursor.rowcount
        conn.commit()
    finally:
        conn.close()
    if changed == 0:
        return None
    return get_patient(patient_id)
