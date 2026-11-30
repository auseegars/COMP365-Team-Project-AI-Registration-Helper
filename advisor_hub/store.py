"""Authorized, durable advising and academic profile access."""
from dataclasses import asdict
from datetime import datetime, timedelta
import json

from advisor_hub.access import AccessDenied, P, require
from advisor_hub.classifier import TriageResult
from advisor_hub.database import Database, SCHEMA
from advisor_hub.management import (
    APPOINTMENT_STATUSES, DEMO_REQUESTS, REQUEST_STATUSES, AdvisingRequest,
    AppointmentRequest, HubState, required_text, utc_now,
)

PERSISTENT_APPOINTMENT_STATUSES = (*APPOINTMENT_STATUSES, "Confirmed", "Declined")
WORKFLOW_SCHEMA = """
CREATE TABLE IF NOT EXISTS requests (
    id TEXT PRIMARY KEY NOT NULL,
    student_id TEXT NOT NULL REFERENCES students(id),
    text TEXT NOT NULL,
    triage TEXT NOT NULL,
    submitted_at TEXT NOT NULL,
    token TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('Open', 'In Progress', 'Resolved')),
    demo INTEGER NOT NULL CHECK (demo IN (0, 1)),
    response TEXT NOT NULL DEFAULT '',
    internal_note TEXT NOT NULL DEFAULT '',
    UNIQUE (student_id, token)
);
CREATE TABLE IF NOT EXISTS appointments (
    id TEXT PRIMARY KEY NOT NULL,
    student_id TEXT NOT NULL REFERENCES students(id),
    reason TEXT NOT NULL,
    preferred_at TEXT NOT NULL,
    submitted_at TEXT NOT NULL,
    token TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('Pending', 'Reviewed', 'Cancelled', 'Confirmed', 'Declined')),
    demo INTEGER NOT NULL CHECK (demo IN (0, 1)),
    response TEXT NOT NULL DEFAULT '',
    UNIQUE (student_id, token)
);
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('requests', 'appointments')),
    record_id TEXT NOT NULL,
    actor_id INTEGER NOT NULL REFERENCES accounts(id),
    at TEXT NOT NULL,
    status TEXT NOT NULL,
    event TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS history_by_record ON history(kind, record_id, id);
"""

# These are fixed, internal SQL projections. Student reads never select internal notes.
REQUEST_FIELDS = "id, student_id, text, triage, submitted_at, token, status, demo, response"
APPOINTMENT_FIELDS = "id, student_id, reason, preferred_at, submitted_at, token, status, demo, response"


def _request(row):
    triage = json.loads(row["triage"])
    for field in ("matched_categories", "matched_keywords", "urgency_reasons"):
        triage[field] = tuple(triage[field])
    return AdvisingRequest(row["id"], row["student_id"], row["text"], TriageResult(**triage),
                           datetime.fromisoformat(row["submitted_at"]), row["token"],
                           row["status"], bool(row["demo"]), row["response"])


def _appointment(row):
    return AppointmentRequest(row["id"], row["student_id"], row["reason"],
                              datetime.fromisoformat(row["preferred_at"]),
                              datetime.fromisoformat(row["submitted_at"]), row["token"],
                              row["status"], bool(row["demo"]), row["response"])


class Store(Database):
    schema = SCHEMA + WORKFLOW_SCHEMA

    @staticmethod
    def _scope(conn, viewer, student_id=None):
        """Return a parameterized ownership or assignment filter."""
        if viewer.role == "student" and viewer.student_id:
            if student_id is None or student_id == viewer.student_id:
                return "student_id = ?", (viewer.student_id,)
        elif viewer.role == "advisor":
            if student_id is None:
                return "student_id IN (SELECT student_id FROM assignments WHERE advisor_id = ?)", (viewer.user_id,)
            if conn.execute("SELECT 1 FROM assignments WHERE advisor_id = ? AND student_id = ?",
                            (viewer.user_id, student_id)).fetchone():
                return "student_id = ?", (student_id,)
        raise AccessDenied("You do not have permission to access this student record.")

    def authorized_students(self, token):
        with self.transaction() as conn:
            viewer = require(self.identity(conn, token), P.STUDENT_LOOKUP)
            return [row["student_id"] for row in conn.execute(
                "SELECT student_id FROM assignments WHERE advisor_id = ? ORDER BY student_id",
                (viewer.user_id,),
            )]

    def academic_profile(self, token, permission, student_id=None):
        from advisor_hub.academic import curriculum, _profile

        academic_permissions = {
            P.STUDENT_DASHBOARD, P.STUDENT_AUDIT, P.STUDENT_SCHEDULE, P.STUDENT_ELECTIVES,
            P.STUDENT_LOOKUP, P.ADVISOR_AUDIT, P.ADVISOR_SCHEDULE, P.ADVISOR_ELECTIVES,
        }
        with self.transaction() as conn:
            viewer = require(self.identity(conn, token), permission)
            if permission not in academic_permissions:
                raise AccessDenied("Academic profile permission is required.")
            target = student_id if viewer.role == "advisor" else viewer.student_id
            if target is None:
                raise AccessDenied("Select an assigned student.")
            self._scope(conn, viewer, target if student_id is None else student_id)
            profile = _profile(target)
            return profile, curriculum(profile["major"])

    def requests(self, token, student_id=None):
        return self._records(token, "requests", REQUEST_FIELDS, _request,
                             P.STUDENT_REQUESTS, P.ADVISOR_QUEUE, student_id)

    def appointments(self, token, student_id=None):
        return self._records(token, "appointments", APPOINTMENT_FIELDS, _appointment,
                             P.STUDENT_APPOINTMENTS, P.ADVISOR_APPOINTMENTS, student_id)

    def _records(self, token, table, fields, decode, own, assigned, student_id):
        with self.transaction() as conn:
            viewer = self.identity(conn, token)
            require(viewer, own if viewer and viewer.role == "student" else assigned)
            scope, args = self._scope(conn, viewer, student_id)
            return [decode(row) for row in conn.execute(
                f"SELECT {fields} FROM {table} WHERE {scope} ORDER BY submitted_at DESC, id", args,
            )]

    def submit_request(self, token, text, submission_token):
        with self.transaction(write=True) as conn:
            viewer = require(self.identity(conn, token), P.SUBMIT_REQUEST)
            return self._submit_request(conn, viewer, viewer.student_id, text, submission_token)

    def _submit_request(self, conn, viewer, student_id, text, submission_token, *, demo=False):
        record = HubState().submit_request(student_id, text, submission_token, demo=demo)
        existing = conn.execute(f"SELECT {REQUEST_FIELDS} FROM requests WHERE student_id = ? AND token = ?",
                                (student_id, record.token)).fetchone()
        if existing:
            if (existing["text"], bool(existing["demo"])) != (record.text, demo):
                raise ValueError("Submission token already belongs to another request.")
            return _request(existing)
        conn.execute(f"INSERT INTO requests ({REQUEST_FIELDS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                     (record.id, record.student, record.text, json.dumps(asdict(record.triage)),
                      record.submitted_at.isoformat(), record.token, record.status, record.demo, record.response))
        self._log(conn, viewer, "requests", record.id, record.status, "Submitted")
        return record

    def submit_appointment(self, token, reason, preferred_at, submission_token):
        with self.transaction(write=True) as conn:
            viewer = require(self.identity(conn, token), P.REQUEST_APPOINTMENT)
            return self._submit_appointment(conn, viewer, viewer.student_id, reason, preferred_at, submission_token)

    def _submit_appointment(self, conn, viewer, student_id, reason, preferred_at, submission_token, *, demo=False):
        reason = required_text(reason, "Appointment reason", 4000)
        submission_token = required_text(submission_token, "Submission token", 100)
        existing = conn.execute(
            f"SELECT {APPOINTMENT_FIELDS} FROM appointments WHERE student_id = ? AND token = ?",
            (student_id, submission_token),
        ).fetchone()
        if existing:
            record = _appointment(existing)
            if record.reason != reason or record.demo != demo or (not demo and record.preferred_at != preferred_at):
                raise ValueError("Submission token already belongs to another appointment.")
            return record
        record = HubState().submit_appointment(student_id, reason, preferred_at, submission_token, demo=demo)
        conn.execute(f"INSERT INTO appointments ({APPOINTMENT_FIELDS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                     (record.id, record.student, record.reason, record.preferred_at.isoformat(),
                      record.submitted_at.isoformat(), record.token, record.status, record.demo, record.response))
        self._log(conn, viewer, "appointments", record.id, record.status, "Submitted")
        return record

    def request_note(self, token, record_id):
        with self.transaction() as conn:
            viewer = require(self.identity(conn, token), P.MANAGE_REQUESTS)
            return self._record(conn, viewer, "requests", record_id)["internal_note"]

    def update_request(self, token, record_id, status, response="", note="", *, expected=None):
        self._update(token, record_id, status, response, note, expected, appointment=False)

    def update_appointment(self, token, record_id, status, response="", *, expected=None):
        self._update(token, record_id, status, response, "", expected, appointment=True)

    def _update(self, token, record_id, status, response, note, expected, *, appointment):
        table = "appointments" if appointment else "requests"
        permission = P.MANAGE_APPOINTMENTS if appointment else P.MANAGE_REQUESTS
        statuses = PERSISTENT_APPOINTMENT_STATUSES if appointment else REQUEST_STATUSES
        with self.transaction(write=True) as conn:
            viewer = require(self.identity(conn, token), permission)
            record = self._record(conn, viewer, table, record_id)
            if status not in statuses:
                raise ValueError("Unsupported status.")
            if any(not isinstance(value, str) or len(value) > 4000 for value in (response, note)):
                raise ValueError("Responses and notes must be 4000 characters or fewer.")
            response, note = response.strip(), note.strip()
            previous = (record["status"], record["response"])
            updated = (status, response)
            if not appointment:
                previous += (record["internal_note"],)
                updated += (note,)
            if expected is not None and expected != previous:
                raise ValueError("This record changed in another session. Reopen it and try again.")
            if previous == updated:
                return
            if appointment and status == "Confirmed" and datetime.fromisoformat(record["preferred_at"]) <= utc_now():
                raise ValueError("Only a future preferred time can be confirmed.")
            if appointment:
                conn.execute("UPDATE appointments SET status = ?, response = ? WHERE id = ?", (*updated, record_id))
            else:
                conn.execute("UPDATE requests SET status = ?, response = ?, internal_note = ? WHERE id = ?",
                             (*updated, record_id))
            if updated[:2] != previous[:2]:
                self._log(conn, viewer, table, record_id, status,
                          "Status changed" if status != record["status"] else "Response updated")
            if not appointment and updated[-1] != previous[-1]:
                self._log(conn, viewer, table, record_id, status, "Internal note updated")

    def history(self, token, record_id, *, appointment=False):
        table = "appointments" if appointment else "requests"
        own, assigned = ((P.STUDENT_APPOINTMENTS, P.ADVISOR_APPOINTMENTS) if appointment
                         else (P.STUDENT_REQUESTS, P.ADVISOR_QUEUE))
        with self.transaction() as conn:
            viewer = self.identity(conn, token)
            require(viewer, own if viewer and viewer.role == "student" else assigned)
            self._record(conn, viewer, table, record_id, fields="id")
            return [dict(row) for row in conn.execute("""
                SELECT at AS "Changed (UTC)", status AS Status, event AS Event FROM history
                WHERE kind = ? AND record_id = ? AND (? OR event <> 'Internal note updated')
                ORDER BY id
            """, (table, record_id, viewer.role == "advisor"))]

    def _record(self, conn, viewer, table, record_id, *, fields="*"):
        scope, args = self._scope(conn, viewer)
        row = conn.execute(f"SELECT {fields} FROM {table} WHERE id = ? AND {scope}",
                           (record_id, *args)).fetchone()
        if row is None:
            raise AccessDenied("You do not have permission to access this record.")
        return row

    @staticmethod
    def _log(conn, viewer, table, record_id, status, event):
        conn.execute("INSERT INTO history (kind, record_id, actor_id, at, status, event) VALUES (?, ?, ?, ?, ?, ?)",
                     (table, record_id, viewer.user_id, utc_now().isoformat(), status, event))

    def demo_fixtures(self, token, *, reset=False):
        from advisor_hub.academic import profile_ids

        with self.transaction(write=True) as conn:
            viewer = require(self.identity(conn, token), P.DEMO_FIXTURES)
            scope, args = self._scope(conn, viewer)
            if reset:
                for table in ("requests", "appointments"):
                    conn.execute(f"""DELETE FROM history WHERE kind = ? AND record_id IN
                                    (SELECT id FROM {table} WHERE demo = 1 AND {scope})""", (table, *args))
                    conn.execute(f"DELETE FROM {table} WHERE demo = 1 AND {scope}", args)
                return
            assigned = {row[0] for row in conn.execute(
                "SELECT student_id FROM assignments WHERE advisor_id = ?", (viewer.user_id,),
            )}
            fixture_students = profile_ids()[:len(DEMO_REQUESTS)]
            if not set(fixture_students) <= assigned:
                raise AccessDenied("This advisor is missing assignments for the demonstration fixtures.")
            for index, (student_id, text) in enumerate(zip(fixture_students, DEMO_REQUESTS)):
                self._submit_request(conn, viewer, student_id, text, f"fixture-request-{index}", demo=True)
            self._submit_appointment(conn, viewer, fixture_students[-1], "Discuss next semester's academic goals.",
                                     utc_now() + timedelta(days=2), "fixture-appointment", demo=True)
