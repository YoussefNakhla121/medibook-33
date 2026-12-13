"""Data access and price calculation for the Billing Service.

This service owns exactly two tables: insurance_plans and invoices
(ground rule 1). All SQL is parameterized (ground rule 7).
"""
from decimal import Decimal, ROUND_HALF_UP

import mysql.connector
from mysql.connector import errorcode

import config

TWO_PLACES = Decimal("0.01")


def get_connection():
    return mysql.connector.connect(**config.DB_CONFIG)


def money(value):
    """Round a Decimal to 2 decimals the way the spec asks for."""
    return Decimal(value).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def as_json_number(value):
    return round(float(value), 2)


def plan_json(row):
    return {
        "plan_code": row["plan_code"],
        "plan_name": row["plan_name"],
        "coverage_percent": as_json_number(row["coverage_percent"]),
        "max_coverage": as_json_number(row["max_coverage"]),
    }


def invoice_json(row):
    created_at = row.get("created_at")
    return {
        "invoice_id": row["invoice_id"],
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "consultation_fee": as_json_number(row["consultation_fee"]),
        "loyalty_discount": as_json_number(row["loyalty_discount"]),
        "insurance_covered": as_json_number(row["insurance_covered"]),
        "booking_fee": as_json_number(row["booking_fee"]),
        "total": as_json_number(row["total"]),
        "status": row["status"],
        "created_at": created_at.strftime("%Y-%m-%d %H:%M:%S") if created_at else None,
    }


PLAN_COLUMNS = "plan_code, plan_name, coverage_percent, max_coverage"
INVOICE_COLUMNS = (
    "invoice_id, appointment_id, patient_id, consultation_fee, loyalty_discount, "
    "insurance_covered, booking_fee, total, status, created_at"
)


def list_plans():
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT " + PLAN_COLUMNS + " FROM insurance_plans ORDER BY plan_code")
        return [plan_json(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_plan(plan_code):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT " + PLAN_COLUMNS + " FROM insurance_plans WHERE plan_code = %s",
            (plan_code,),
        )
        row = cursor.fetchone()
        return plan_json(row) if row else None
    finally:
        conn.close()


def calculate_breakdown(patient, doctor, plan):
    """The exact calculation of spec section 5.3, in Decimal.

    1. fee               = the doctor's consultation_fee
    2. loyalty_discount  = 10% of fee when completed_visits >= the team threshold
    3. after_discount    = fee - loyalty_discount
    4. insurance_covered = after_discount * coverage_percent / 100, capped at
                           max_coverage; 0 when the patient has no plan
    5. booking_fee       = 20 + T (never covered by insurance)
    6. total             = after_discount - insurance_covered + booking_fee
    """
    fee = money(Decimal(str(doctor["consultation_fee"])))
    completed_visits = int(patient.get("completed_visits") or 0)

    loyalty_discount = Decimal("0.00")
    if completed_visits >= config.LOYALTY_THRESHOLD:
        loyalty_discount = money(
            fee * Decimal(config.LOYALTY_DISCOUNT_PERCENT) / Decimal(100)
        )

    after_discount = fee - loyalty_discount

    insurance_covered = Decimal("0.00")
    if plan is not None:
        coverage_percent = Decimal(str(plan["coverage_percent"]))
        max_coverage = Decimal(str(plan["max_coverage"]))
        insurance_covered = money(after_discount * coverage_percent / Decimal(100))
        if insurance_covered > max_coverage:
            insurance_covered = money(max_coverage)

    booking_fee = money(Decimal(config.BOOKING_FEE))
    total = money(after_discount - insurance_covered + booking_fee)

    return {
        "patient_id": int(patient["patient_id"]),
        "doctor_id": int(doctor["doctor_id"]),
        "consultation_fee": as_json_number(fee),
        "loyalty_discount": as_json_number(loyalty_discount),
        "insurance_plan": patient.get("insurance_plan_code"),
        "insurance_covered": as_json_number(insurance_covered),
        "booking_fee": as_json_number(booking_fee),
        "total": as_json_number(total),
        # internal Decimals used when saving the invoice
        "_fee": fee,
        "_loyalty": loyalty_discount,
        "_covered": insurance_covered,
        "_booking_fee": booking_fee,
        "_total": total,
    }


class InvoiceExists(Exception):
    """This appointment already has an invoice."""


def create_invoice(appointment_id, patient_id, breakdown):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO invoices (appointment_id, patient_id, consultation_fee, "
            "loyalty_discount, insurance_covered, booking_fee, total) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (
                appointment_id,
                patient_id,
                str(breakdown["_fee"]),
                str(breakdown["_loyalty"]),
                str(breakdown["_covered"]),
                str(breakdown["_booking_fee"]),
                str(breakdown["_total"]),
            ),
        )
        conn.commit()
    except mysql.connector.IntegrityError as exc:
        conn.rollback()
        if exc.errno == errorcode.ER_DUP_ENTRY:
            raise InvoiceExists(appointment_id)
        raise
    finally:
        conn.close()
    return get_invoice(appointment_id)


def get_invoice(appointment_id):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT " + INVOICE_COLUMNS + " FROM invoices WHERE appointment_id = %s",
            (appointment_id,),
        )
        row = cursor.fetchone()
        return invoice_json(row) if row else None
    finally:
        conn.close()


def cancel_invoice(appointment_id):
    """ISSUED -> CANCELLED in one guarded statement."""
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "UPDATE invoices SET status = 'CANCELLED' "
            "WHERE appointment_id = %s AND status = 'ISSUED'",
            (appointment_id,),
        )
        changed = cursor.rowcount
        conn.commit()
        cursor.execute(
            "SELECT " + INVOICE_COLUMNS + " FROM invoices WHERE appointment_id = %s",
            (appointment_id,),
        )
        row = cursor.fetchone()
        if row is None:
            return "NOT_FOUND", None
        if changed == 0:
            return "INVALID_STATUS", invoice_json(row)
        return "OK", invoice_json(row)
    finally:
        conn.close()
