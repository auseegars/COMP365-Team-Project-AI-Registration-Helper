"""Service-level verification for the presentation authentication boundary."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import sqlite3

import pytest

from advisor_hub import database
from advisor_hub.access import AccessDenied, Identity, P, require
from advisor_hub.management import utc_now
from advisor_hub.session import SESSION_KEY, authenticated_identity, sign_in, sign_out
from advisor_hub.store import Store
from advisor_hub.tests.support import provision_test_accounts

HOLD = "I have a registration hold and registration closes tomorrow."


@pytest.fixture(scope="module")
def prototype(tmp_path_factory):
    return provision_test_accounts(tmp_path_factory.mktemp("role-access") / "test.sqlite3")


@pytest.fixture
def isolated(tmp_path):
    return provision_test_accounts(tmp_path / "test.sqlite3")


@pytest.mark.parametrize(("username", "role", "student"), [
    ("student_demo", "student", "SYN-CS-01"),
    ("student_demo_2", "student", "SYN-CS-02"),
    ("advisor_demo", "advisor", None),
])
def test_login_resolves_trusted_account(prototype, username, role, student):
    store, passwords = prototype
    token = store.login(username, passwords[username])
    identity = store.current_identity(token)
    assert (identity.username, identity.role, identity.student_id) == (username, role, student)
    assert identity.user_id > 0
    store.logout(token)


@pytest.mark.parametrize(("username", "password"), [
    ("student_demo", "incorrect"),
    ("unknown_user", "incorrect"),
    ("", "incorrect"),
    ("student_demo", ""),
    (None, None),
    ("' OR 1=1 --", "incorrect"),
])
def test_missing_and_invalid_credentials(prototype, username, password):
    store, _ = prototype
    assert store.login(username, password) is None


def test_hashes_and_constraints(prototype):
    store, passwords = prototype
    with store.transaction(write=True) as conn:
        accounts = conn.execute("SELECT * FROM accounts").fetchall()
        assert len({a["salt"] for a in accounts}) == len(accounts)
        for account in accounts:
            password = passwords[account["username"]]
            assert len(account["salt"]) == 16
            assert account["password_hash"] != password.encode()
            assert account["iterations"] == 600_000
            assert account["password_hash"] == database.password_hash(
                password, account["salt"], account["iterations"])
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("UPDATE accounts SET role = ? WHERE username = ?", ("admin", "student_demo"))
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("UPDATE accounts SET role = ? WHERE username = ?", ("advisor", "student_demo"))


def test_failed_attempt_limit_shared_across_sessions(isolated, monkeypatch):
    store, passwords = isolated
    now = [1_000_000]
    monkeypatch.setattr(database, "time", lambda: now[0])
    for _ in range(database.ACCOUNT_LIMIT):
        assert store.login("student_demo", "incorrect") is None
    other = Store(store.path)
    assert other.login("student_demo", passwords["student_demo"]) is None
    assert other.login("student_demo_2", passwords["student_demo_2"])
    now[0] += database.ACCOUNT_WINDOW
    assert other.login("student_demo", passwords["student_demo"])


def test_service_wide_throttle_covers_rotating_usernames(isolated, monkeypatch):
    store, passwords = isolated
    now = [1_000_000]
    monkeypatch.setattr(database, "time", lambda: now[0])
    monkeypatch.setattr(database, "GLOBAL_LIMIT", 2)
    assert not store.login("unknown_1", "incorrect")
    assert not store.login("unknown_2", "incorrect")
    assert not store.login("student_demo", passwords["student_demo"])
    now[0] += database.GLOBAL_WINDOW
    assert store.login("student_demo", passwords["student_demo"])


def test_logout_and_account_switch_clear_private_state(prototype):
    store, passwords = prototype
    state = {"schedule_result": "previous account", "role": "advisor"}
    assert sign_in(store, state, "student_demo", passwords["student_demo"])
    token = state[SESSION_KEY]
    assert set(state) == {SESSION_KEY}
    assert authenticated_identity(store, state).role == "student"
    state["information_history"] = ["private"]
    assert not sign_in(store, state, "advisor_demo", "incorrect")
    assert state == {}
    assert store.current_identity(token) is None
    assert sign_in(store, state, "advisor_demo", passwords["advisor_demo"])
    state["selected_student"] = "SYN-CS-01"
    advisor_token = state[SESSION_KEY]
    sign_out(store, state)
    assert not state and store.current_identity(advisor_token) is None


@pytest.mark.parametrize("absolute", [False, True])
def test_session_expiration_cleanup(isolated, monkeypatch, absolute):
    store, passwords = isolated
    now = [1_000_000]
    monkeypatch.setattr(database, "time", lambda: now[0])
    state = {}
    assert sign_in(store, state, "student_demo", passwords["student_demo"])
    token = state[SESSION_KEY]
    state["elective_result"] = "private"
    if absolute:
        deadline = now[0] + database.SESSION_SECONDS
        while now[0] + database.IDLE_SECONDS - 1 < deadline:
            now[0] += database.IDLE_SECONDS - 1
            assert authenticated_identity(store, state)
        now[0] = deadline
    else:
        now[0] += database.IDLE_SECONDS
    with pytest.raises(AccessDenied):
        store.requests(token)
    assert authenticated_identity(store, state) is None
    assert state == {}


def test_role_checks_fail_closed(prototype):
    store, passwords = prototype
    student = store.login("student_demo", passwords["student_demo"])
    advisor = store.login("advisor_demo", passwords["advisor_demo"])
    assert require(store.current_identity(student), P.STUDENT_DASHBOARD).role == "student"
    assert require(store.current_identity(advisor), P.ADVISOR_DASHBOARD).role == "advisor"
    for identity, permission in (
        (None, P.STUDENT_AUDIT),
        (store.current_identity(student), P.ADVISOR_QUEUE),
        (store.current_identity(advisor), P.STUDENT_DASHBOARD),
        (Identity(1, "forged", "admin", None), P.ADVISOR_QUEUE),
        (store.current_identity(advisor), "view_advisor_queue"),
    ):
        with pytest.raises(AccessDenied):
            require(identity, permission)
    with pytest.raises(AccessDenied):
        store.requests("x" * 43)
    with pytest.raises(AccessDenied):
        store.requests(Identity(1, "forged", "advisor", None))
    with pytest.raises(AccessDenied):
        store.authorized_students(student)
    with pytest.raises(AccessDenied):
        store.submit_request(advisor, HOLD, "advisor-attempt")


def test_scope_isolation_and_assigned_record_access(isolated):
    store, passwords = isolated
    a, b, advisor = [store.login(user, passwords[user])
                     for user in ("student_demo", "student_demo_2", "limited_advisor")]
    request = store.submit_request(b, HOLD, "same-token")
    appointment = store.submit_appointment(b, "Degree planning", utc_now() + timedelta(days=2), "appointment")
    for token in (a, advisor):
        assert store.requests(token) == []
        assert store.appointments(token) == []
        for reader in (store.requests, store.appointments):
            with pytest.raises(AccessDenied):
                reader(token, "SYN-CS-02")
        for record, is_appointment in ((request, False), (appointment, True)):
            with pytest.raises(AccessDenied):
                store.history(token, record.id, appointment=is_appointment)
        with pytest.raises(AccessDenied):
            store.request_note(token, request.id)
        with pytest.raises(AccessDenied):
            store.update_request(token, request.id, "Resolved")
        with pytest.raises(AccessDenied):
            store.update_appointment(token, appointment.id, "Declined")
    with pytest.raises(AccessDenied):
        store.update_request(b, request.id, "Resolved")
    with pytest.raises(AccessDenied):
        store.update_appointment(b, appointment.id, "Confirmed")
    for permission in (P.STUDENT_DASHBOARD, P.STUDENT_AUDIT, P.STUDENT_SCHEDULE, P.STUDENT_ELECTIVES):
        assert store.academic_profile(a, permission)[0]["student_id"] == "SYN-CS-01"
        with pytest.raises(AccessDenied):
            store.academic_profile(a, permission, "SYN-CS-02")
    with pytest.raises(AccessDenied):
        store.academic_profile(advisor, P.ADVISOR_SCHEDULE, "SYN-CS-02")
    assert store.authorized_students(advisor) == ["SYN-CS-01"]
    assert store.academic_profile(advisor, P.ADVISOR_SCHEDULE, "SYN-CS-01")[0]["student_id"] == "SYN-CS-01"
    a_request = store.submit_request(a, "Ask about SYN-CS-02", "same-token")
    assert a_request.student == "SYN-CS-01"
    assert [r.id for r in store.requests(b)] == [request.id]
    assert [r.id for r in store.requests(advisor)] == [a_request.id]
    with pytest.raises(TypeError):
        store.submit_request(a, HOLD, "extra", student_id="SYN-CS-02")
    with pytest.raises(AccessDenied):
        store.demo_fixtures(advisor)


def test_workflow_survives_restart_and_filters_internal_notes(isolated):
    store, passwords = isolated
    student = store.login("student_demo", passwords["student_demo"])
    request = store.submit_request(student, HOLD, "request")
    future = utc_now() + timedelta(days=2)
    appointment = store.submit_appointment(student, "Discuss goals", future, "appointment")
    assert store.submit_appointment(student, "Discuss goals", future, "appointment").id == appointment.id
    store.logout(student)
    reopened = Store(store.path)
    advisor = reopened.login("advisor_demo", passwords["advisor_demo"])
    assert reopened.requests(advisor)[0].triage == request.triage
    reopened.update_request(advisor, request.id, "In Progress", "Review your hold", "Advisor reminder")
    reopened.update_appointment(advisor, appointment.id, "Confirmed", "See you then")
    assert reopened.request_note(advisor, request.id) == "Advisor reminder"
    assert reopened.history(advisor, request.id)[-1]["Event"] == "Internal note updated"
    with pytest.raises(ValueError, match="changed in another session"):
        reopened.update_request(advisor, request.id, "Resolved", expected=("Open", "", ""))
    reopened.logout(advisor)

    student = store.login("student_demo", passwords["student_demo"])
    result, = store.requests(student)
    assert (result.id, result.status, result.response) == (request.id, "In Progress", "Review your hold")
    assert not hasattr(result, "internal_note")
    assert [event["Status"] for event in store.history(student, request.id)] == ["Open", "In Progress"]
    meeting, = store.appointments(student)
    assert (meeting.id, meeting.status, meeting.response) == (appointment.id, "Confirmed", "See you then")
    assert [event["Status"] for event in store.history(student, appointment.id, appointment=True)] == [
        "Pending", "Confirmed"]


def test_concurrent_submission_replay_is_idempotent(isolated):
    store, passwords = isolated
    token = store.login("student_demo", passwords["student_demo"])

    def submit(_):
        return Store(store.path).submit_request(token, HOLD, "same-submit").id

    with ThreadPoolExecutor(max_workers=4) as executor:
        ids = list(executor.map(submit, range(8)))
    assert len(set(ids)) == 1
    assert len(store.requests(token)) == 1
    assert len(store.history(token, ids[0])) == 1
