"""Data access for the Notification Service.

This service owns exactly one table: notification_log (ground rule 1).
All SQL is parameterized (ground rule 7).
"""
import mysql.connector

import config

LOG_COLUMNS = (
    "notification_id, appointment_id, patient_id, channel, type, message, sent_at"
)


def get_connection():
    return mysql.connector.connect(**config.DB_CONFIG)


def log_json(row):
    sent_at = row.get("sent_at")
    return {
        "notification_id": row["notification_id"],
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "channel": row["channel"],
        "type": row["type"],
        "message": row["message"],
        "sent_at": sent_at.strftime("%Y-%m-%d %H:%M:%S") if sent_at else None,
    }


def save_messages(appointment_id, patient_id, type_, email_text, sms_text):
    """Insert the two rows (EMAIL and SMS) in one transaction."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO notification_log (appointment_id, patient_id, channel, type, message) "
            "VALUES (%s, %s, %s, %s, %s)",
            (appointment_id, patient_id, "EMAIL", type_, email_text),
        )
        cursor.execute(
            "INSERT INTO notification_log (appointment_id, patient_id, channel, type, message) "
            "VALUES (%s, %s, %s, %s, %s)",
            (appointment_id, patient_id, "SMS", type_, sms_text),
        )
        conn.commit()
        return 2
    finally:
        conn.close()


def list_by_patient(patient_id):
    """Newest first."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT " + LOG_COLUMNS + " FROM notification_log "
            "WHERE patient_id = %s ORDER BY sent_at DESC, notification_id DESC",
            (patient_id,),
        )
        return [log_json(row) for row in cursor.fetchall()]
    finally:
        conn.close()
