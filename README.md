# MediBook-33 - Clinic Appointment System

Course project for **IS434 Service-Oriented Architecture**.
A clinic booking and billing system: one Java JSP/Servlet web application and
five Python Flask microservices, each owning its own tables and talking to the
others only through REST APIs with JSON.

---

## Team

> Fill in every name and student ID below before submitting. The repository
> owner keeps the commit history: each student should push their own commits.

| Student | ID | Owns |
|---|---|---|
| Youssef Adel (team leader) | _TODO: student ID_ | JSP web app (`webapp/`), README, Postman collection |
| _TODO: name_ | _TODO: ID_ | Appointment Service (`services/appointment/`) |
| _TODO: name_ | _TODO: ID_ | Doctor & Schedule Service (`services/doctor/`) |
| _TODO: name_ | _TODO: ID_ | Billing Service (`services/billing/`) |
| _TODO: name_ | _TODO: ID_ | Patient Service (`services/patient/`) |
| _TODO: name_ | _TODO: ID_ | Notification Service (`services/notification/`), database |

## Team parameters (section 3), T = 33

These values appear in the code, in the console output and on the invoices.
Each service keeps them in its own `config.py`; the web application keeps them
in `webapp/src/main/resources/config.properties`.

| Parameter | Formula | This team's value |
|---|---|---|
| Clinic name | `MediBook-T` | **MediBook-33** |
| Booking fee (never covered by insurance) | `20 + T` | **53.00 EGP** |
| Loyalty threshold (completed visits) | `3 + (T mod 3)` | **3** |
| Loyalty discount | fixed | **10%** |

## Approach

This team uses the **official approach** of the project document:
`mysql-connector-python` with hand-written, parameterized SQL. The optional
Lab 08 approach (SQLAlchemy, Flask-Migrate, Flask-RESTful) is **not** used, so
each service ships a `models.py` with its SQL and a `migrations/` folder with
the SQL that creates the tables it owns. `database/schema.sql` is the
authoritative full schema for a fresh install.

## Architecture and ports

| Part | Technology | Port |
|---|---|---|
| Web app (UI + API gateway) | Java JSP + Jakarta Servlets, Tomcat 10.x, `java.net.http.HttpClient` | 8080 |
| Appointment Service | Python / Flask | 5001 |
| Doctor & Schedule Service | Python / Flask + MySQL | 5002 |
| Billing Service | Python / Flask + MySQL | 5003 |
| Patient Service | Python / Flask + MySQL | 5004 |
| Notification Service | Python / Flask + MySQL | 5005 |
| Database | MySQL 8.0, database `clinic_system` | 3306 |

Who calls whom:

- Web app -> Doctor & Schedule, Patient, Billing, Appointment
- Appointment -> Patient, Doctor & Schedule, Billing, Notification
- Billing -> Doctor & Schedule, Patient
- Patient -> Billing (only to validate an insurance plan code), Appointment
  (only for `GET /api/patients/{id}/appointments`)
- Notification -> Appointment, Patient, Doctor & Schedule, Billing
- Doctor & Schedule -> nobody

**No service ever reads another service's tables.**

## Repository structure

```
medibook-33/
  README.md
  database/
    schema.sql                  full schema, one database, tables grouped by owner
    sample_data.sql             5 doctors, 20 slots, 3 insurance plans
    test_patients.sh            creates the 3 test patients through the API
  services/
    appointment/                app.py  config.py  models.py  clients.py
                                requirements.txt  migrations/
    doctor/                     app.py  config.py  models.py
                                requirements.txt  migrations/
    billing/                    app.py  config.py  models.py  clients.py
                                requirements.txt  migrations/
    patient/                    app.py  config.py  models.py  clients.py
                                requirements.txt  migrations/
    notification/               app.py  config.py  models.py  clients.py
                                requirements.txt  migrations/
  webapp/                       Maven WAR project (JSP + Jakarta Servlets)
    pom.xml
    src/main/resources/config.properties
    src/main/java/eg/edu/medibook/client/       ApiClient, ApiException, ServiceDownException
    src/main/java/eg/edu/medibook/config/       AppConfig
    src/main/java/eg/edu/medibook/servlet/      Register, Login, Doctor, Slot, Quote, Book,
                                                MyAppointments, Cancel, DoctorDashboard,
                                                Complete, Reschedule, AuthFilter, BaseServlet
    src/main/java/eg/edu/medibook/util/         Html, Money
    src/main/webapp/*.jsp                       register, login, index, slots, book,
                                                confirmation, my-appointments, doctor,
                                                reschedule, error
  postman/
    medibook-33.postman_collection.json   74 requests, error cases included
```

## How to run

### 1. Database

```bash
mysql -u root -p < database/schema.sql
mysql -u root -p < database/sample_data.sql
```

`schema.sql` also creates the limited user the services log in with:

```sql
CREATE USER 'clinic_user'@'localhost' IDENTIFIED BY 'clinic_password';
GRANT SELECT, INSERT, UPDATE ON clinic_system.* TO 'clinic_user'@'localhost';
```

Change that password in production, and set the same value in each
`services/*/config.py` (or through the `DB_PASSWORD` environment variable).

### 2. Services

Install the requirements once per service and start each in its own terminal:

```bash
cd services/doctor        && pip install -r requirements.txt && python app.py
cd services/billing       && pip install -r requirements.txt && python app.py
cd services/patient       && pip install -r requirements.txt && python app.py
cd services/notification  && pip install -r requirements.txt && python app.py
cd services/appointment   && pip install -r requirements.txt && python app.py
```

Check them with `curl http://localhost:5001/health` (and 5002 - 5005).

Every setting can be overridden with environment variables instead of editing
`config.py`: `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`,
`DOCTOR_SERVICE_URL`, `PATIENT_SERVICE_URL`, `BILLING_SERVICE_URL`,
`APPOINTMENT_SERVICE_URL`, `NOTIFICATION_SERVICE_URL`.

### 3. Test patients

```bash
bash database/test_patients.sh
```

Creates one patient with no insurance, one on BASIC and one on GOLD (password
`secret1` for all three). They must be created through the API so the
passwords are hashed.

### 4. Web application (Tomcat 10.x)

```bash
cd webapp
mvn clean package
cp target/medibook-33.war <TOMCAT>/webapps/
<TOMCAT>/bin/startup.sh
```

Open <http://localhost:8080/medibook-33/>. The service URLs live in
`webapp/src/main/resources/config.properties`; change them there, not in the
Java code.

In an IDE (NetBeans / IntelliJ / Eclipse) you can also import `webapp/` as a
Maven project and deploy it to a Tomcat 10.1 server from the IDE.

### 5. Postman

Import `postman/medibook-33.postman_collection.json`, keep the five collection
variables (`doctorUrl`, `patientUrl`, `billingUrl`, `appointmentUrl`,
`notificationUrl`) and run the folders in order 1 to 6. Each request's
description says which status and error code to expect. Folder 6 (phase 3)
works on the appointments folder 4 created.

## Endpoints

### Doctor & Schedule Service (5002)

| Method | Path | Errors |
|---|---|---|
| GET | `/health` | |
| GET | `/api/doctors?specialty=ENT` | |
| GET | `/api/doctors/{doctor_id}` | 404 |
| GET | `/api/doctors/{doctor_id}/slots?date=2026-12-27` | 400, 404 |
| GET | `/api/slots/{slot_id}` | 404 |
| PUT | `/api/slots/{slot_id}/reserve` | 404, 409 `SLOT_NOT_AVAILABLE` |
| PUT | `/api/slots/{slot_id}/release` | 404, 409 `INVALID_STATUS` |

Reserving is **one** statement, so two patients clicking Book at the same
moment cannot both win:

```sql
UPDATE slots SET status='BOOKED' WHERE slot_id=%s AND status='AVAILABLE'
```

The number of changed rows decides between 404, 409 and success.

### Patient Service (5004)

| Method | Path | Errors |
|---|---|---|
| GET | `/health` | |
| POST | `/api/patients/register` | 400, 409 `EMAIL_EXISTS`, 503 |
| POST | `/api/patients/login` | 400, 401 `INVALID_CREDENTIALS` |
| GET | `/api/patients/{patient_id}` | 404 |
| GET | `/api/patients/{patient_id}/appointments` | 404, 503 |
| PUT | `/api/patients/{patient_id}/visits` | 404 |

`.../appointments` returns `{"patient": {...}, "appointments": [...]}`: the
profile plus the list from Appointment `GET /api/appointments?patient_id=`.
The Patient Service never reads the `appointments` table; if the Appointment
Service is down it answers 503.

Passwords are stored with `werkzeug.security.generate_password_hash` and never
returned.

### Billing Service (5003)

| Method | Path | Errors |
|---|---|---|
| GET | `/health` | |
| GET | `/api/billing/plans` | |
| GET | `/api/billing/plans/{plan_code}` | 404 |
| POST | `/api/billing/quote` | 400, 404, 503 |
| POST | `/api/billing/invoices` | 400, 404, 409, 503 |
| GET | `/api/billing/invoices/{appointment_id}` | 404 |
| PUT | `/api/billing/invoices/{appointment_id}/cancel` | 404, 409 |

The calculation (section 5.3), in `Decimal` and rounded to 2 decimals:

1. `fee` = the doctor's `consultation_fee` (from Doctor & Schedule)
2. `loyalty_discount` = 10% of `fee` when the patient has at least **3**
   completed visits (from Patient), otherwise 0
3. `after_discount` = `fee - loyalty_discount`
4. `insurance_covered` = `after_discount * coverage_percent / 100`, capped at
   `max_coverage`; 0 when the patient has no plan
5. `booking_fee` = **53.00 EGP**, never covered by insurance
6. `total` = `after_discount - insurance_covered + booking_fee`

Worked example with this team's parameters: Dr. Mona Khaled (600.00), a GOLD
patient with 3 completed visits: 600 - 60 = 540, 80% of 540 is 432, so
540 - 432 + 53 = **161.00 EGP**.

### Appointment Service (5001)

| Method | Path | Errors |
|---|---|---|
| GET | `/health` | |
| POST | `/api/appointments/book` | 400, 404, 409 `SLOT_NOT_AVAILABLE`, 503 |
| GET | `/api/appointments/{appointment_id}` | 404, 503 |
| GET | `/api/appointments?patient_id=3` | 400, 503 |
| GET | `/api/appointments?doctor_id=1&date=2026-12-27` | 400, 503 |
| PUT | `/api/appointments/{appointment_id}/cancel` | 404, 409 `INVALID_STATUS`, 503 |
| PUT | `/api/appointments/{appointment_id}/complete` | 404, 409 `INVALID_STATUS`, 503 |
| PUT | `/api/appointments/{appointment_id}/reschedule` | 400, 404, 409, 503 |

Every appointment the service returns carries its `doctor` and its `slot`,
because the `appointments` table has no date column: the date and time always
come from the Doctor & Schedule Service. The `?doctor_id=&date=` form is the
F1 dashboard query; those rows also carry the patient's name.

Booking runs the eight steps of section 6.1. If Billing cannot create the
invoice, the slot is released and the appointment is set to `CANCELLED` before
the service answers 503, so a booking never leaves a slot `BOOKED` without an
appointment or an appointment without an invoice.

### Notification Service (5005)

| Method | Path | Errors |
|---|---|---|
| GET | `/health` | |
| POST | `/api/notifications/send` | 400, 404, 503 |
| GET | `/api/notifications?patient_id=3` | 400 |

One `send` calls Appointment, Patient, Doctor & Schedule twice (doctor, then
slot) and, for `CONFIRMED`, Billing; then it prints the EMAIL and the SMS and
writes **two** rows to `notification_log`. Example console output:

```
EMAIL TO: sara@example.com
Subject: [MediBook-33] Appointment #15 confirmed
Body: Dear Sara, your appointment with Dr. Mona Khaled is on 2026-12-27 at 10:30, room A-101. Amount due: 161.00 EGP.
SMS TO: 01098765432 | MediBook-33: Appt #15 confirmed 2026-12-27 10:30. Pay 161.00 EGP.
```

`type` is `CONFIRMED`, `CANCELLED`, `COMPLETED` or `RESCHEDULED`.

### Web application (8080)

| Page | Servlet | Service it calls |
|---|---|---|
| `register.jsp` | `RegisterServlet` | Patient register (+ Billing plans for the dropdown) |
| `login.jsp` | `LoginServlet` | Patient login, stores `patient_id` in the session |
| `index.jsp` | `DoctorServlet` | Doctor & Schedule `/api/doctors` |
| `slots.jsp` | `SlotServlet` | Doctor & Schedule `.../slots`, grouped by date |
| `book.jsp` | `QuoteServlet` | Billing quote (price breakdown) |
| `confirmation.jsp` | `BookServlet` | Appointment book |
| `my-appointments.jsp` | `MyAppointmentsServlet` | Patient `.../appointments`; `CancelServlet` calls Appointment cancel, `RescheduleServlet` calls Appointment reschedule |
| `doctor.jsp` (F1) | `DoctorDashboardServlet` | Appointment `?doctor_id=&date=`; `CompleteServlet` calls Appointment complete |
| `reschedule.jsp` (F2) | `RescheduleServlet` | Appointment reschedule + Doctor & Schedule free slots |
| `error.jsp` | used by every servlet | shows the service's `error.message` |

JSP pages never call Flask directly. Every call goes through a servlet, JSON is
built and parsed with Gson, every reply's HTTP status is checked, and an
unreachable service shows "This service is temporarily unavailable, please try
again". Money is shown with two decimals and the currency (`161.00 EGP`).

## The phase 3 flows, and what happens when a service is down

The three flows below are the whole of section 6. Each one keeps the
appointment, its slot and its invoice in agreement with each other.

### Cancel (section 6.2)

1. Load the appointment: 404 when it does not exist, 409 `INVALID_STATUS`
   unless it is `CONFIRMED`.
2. `CONFIRMED -> CANCELLED` in one guarded statement
   (`UPDATE ... WHERE appointment_id=%s AND status='CONFIRMED'`), so two clicks
   on Cancel cannot both win.
3. Release the slot, so someone else can book it.
4. Cancel the invoice.
5. Send the `CANCELLED` notification.
6. Answer 200 with the updated appointment.

**Failure handling.** The notification in step 5 never fails the cancellation:
the response is still 200 with `"notification": "FAILED"`. Steps 3 and 4 are
different, because a `CANCELLED` appointment that keeps its slot `BOOKED` and
a live invoice is exactly the inconsistency section 6 warns about, so:

- Doctor & Schedule unreachable at step 3: the status goes back to
  `CONFIRMED` and the caller gets 503 `SERVICE_UNAVAILABLE` to retry.
- Billing unreachable at step 4: the slot is reserved again, the status goes
  back to `CONFIRMED`, and the caller gets 503. Nothing changed.

A cancelled slot can be booked again, and the demo shows exactly that: cancel
appointment 1, then book slot 1 again.

### Complete (section 6.3)

1. Load the appointment: 404, or 409 `INVALID_STATUS` unless `CONFIRMED`.
2. `CONFIRMED -> COMPLETED`, again guarded.
3. `PUT /api/patients/{id}/visits`, which is how a patient reaches the loyalty
   discount.
4. Send the `COMPLETED` notification.
5. Answer 200.

**Failure handling.** The notification failure is tolerated (200,
`"notification": "FAILED"`). A Patient Service failure is not: marking a visit
completed while the visit was not counted would cost the patient a loyalty
credit, so the status goes back to `CONFIRMED` and the caller gets 503.

### Reschedule (F2, bonus)

`PUT /api/appointments/{id}/reschedule` with `new_slot_id`, same doctor only,
`CONFIRMED` appointments only: reserve the new slot, release the old one,
update `slot_id`, then notify with `RESCHEDULED`. The invoice does not change,
because the doctor and the fee stay the same. If releasing the old slot fails,
the new slot is released again and the caller gets 503, so a reschedule never
leaves two slots booked or none.

## Ground rules (section 3) - where each one lives

| Rule | How it is honoured |
|---|---|
| Each service owns its tables | `models.py` of each service only ever names its own tables; everything else is an HTTP call (`clients.py`) |
| JSON everywhere, money 2 decimals, dates `YYYY-MM-DD`, times `HH:MM` | every response is JSON; `Decimal` values are converted with `round(float(x), 2)`; `date.isoformat()`; TIME `timedelta` converted to `HH:MM` |
| One error format | `{"error": {"code": ..., "message": ...}}` from `error_response()` in each service, including for 404/405/500 |
| `/health` on every service | returns `{"service": "<name>", "status": "UP"}` |
| Calls between services use `timeout=3`, 503 when a service is down | `clients.call()` passes `timeout=config.REQUEST_TIMEOUT`; `ServiceUnavailable` becomes 503 `SERVICE_UNAVAILABLE` |
| No hard-coded URLs | `config.py` per service, `config.properties` for the web app |
| Parameterized SQL only | every statement uses `%s` placeholders and a parameter tuple |
| Passwords hashed, never returned | `generate_password_hash` / `check_password_hash`; `patient_json()` has no hash field |

## Status

Built: **phase 1, phase 2 and phase 3, including the optional F2 reschedule.**

- Phase 1: database + sample data, Doctor & Schedule Service (all endpoints,
  atomic reserve), Patient Service (register, login, profile, visits),
  Billing `GET /plans` and `/plans/{code}`, `/health` on all five services,
  JSP register / login / index / slots.
- Phase 2: Billing quote + invoices, Appointment book + the two GET endpoints,
  Notification Service, JSP book + confirmation, Postman collection.
- Phase 3: cancel and complete with the compensation paths above, the clean 503
  answers when a service is down, Patient `.../appointments`, JSP
  `my-appointments` and `error`, the F1 doctor dashboard, the F2 reschedule
  page, and the phase 3 requests in the Postman collection.

## Notes and assumptions

- `GET /api/billing/plans` is added next to `GET /api/billing/plans/{plan_code}`
  because phase 1 asks for it and the register dropdown needs the list.
- A duplicate invoice for one appointment answers `409 INVALID_STATUS`; the
  project document says 409 but does not name a code for that case.
- `reason` is part of the booking body, so a booking without it is a 400.
- The Notification Service needs the invoice for a `CONFIRMED` message. If
  Billing cannot answer, `send` answers 503, and the booking itself still
  succeeds with `"notification": "FAILED"`.
- Section 5.4 lists 404 and 409 as the errors of `cancel` and `complete`, and
  ground rule 5 adds 503 for a dependency that is down. The two rules are
  honoured together: the operation is rolled back and the caller gets a clean
  503 it can retry.
- `GET /api/appointments/{id}` and the list endpoints call the Doctor &
  Schedule Service for the slot, so they answer 503 rather than returning an
  appointment with no date when that service is down.
- The web app has an `error.jsp` that every servlet forwards to: the service's
  own `error.message` for a 4xx/5xx, and "This service is temporarily
  unavailable, please try again" when a service cannot be reached.
- The doctor dashboard is reachable from the navigation bar and needs a
  logged-in session like every other page; the project document does not ask
  for a separate doctor login, so any signed-in user can open it.
