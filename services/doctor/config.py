"""Configuration for the Doctor & Schedule Service (port 5002).

Everything environment-specific lives here (ground rule 6: no hard-coded URLs
or database settings scattered in the code).
"""
import os

# --- Team parameters (spec section 3). T = 33 for this team. ---------------
TEAM_NUMBER = 33
CLINIC_NAME = "MediBook-%d" % TEAM_NUMBER
BOOKING_FEE = 20 + TEAM_NUMBER                 # 53.00 EGP, never covered by insurance
LOYALTY_THRESHOLD = 3 + (TEAM_NUMBER % 3)      # 3 completed visits for T = 33
LOYALTY_DISCOUNT_PERCENT = 10                  # 10%

# --- This service ---------------------------------------------------------
SERVICE_NAME = "doctor"
SERVICE_PORT = int(os.environ.get("DOCTOR_PORT", "5002"))

# --- Database -------------------------------------------------------------
DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", "3306")),
    "user": os.environ.get("DB_USER", "clinic_user"),
    "password": os.environ.get("DB_PASSWORD", "clinic_password"),
    "database": os.environ.get("DB_NAME", "clinic_system"),
    # Explicit charset/collation so the same code also works on MariaDB
    # (XAMPP/WAMP), which does not know MySQL 8's utf8mb4_0900_ai_ci.
    "charset": "utf8mb4",
    "collation": "utf8mb4_general_ci",
}

# --- Services this service calls (none: Doctor & Schedule calls nobody) ----
REQUEST_TIMEOUT = 3  # seconds, ground rule 5
