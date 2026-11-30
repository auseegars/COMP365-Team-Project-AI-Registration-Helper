"""Student and advisor views over the authorized advising service."""
from datetime import datetime, time, timedelta, timezone
from hashlib import sha256
from uuid import uuid4

from advisor_hub.access import P
from advisor_hub.management import CATEGORIES, REQUEST_STATUSES, URGENCIES, distribution, filter_requests, utc_now
from advisor_hub.store import PERSISTENT_APPOINTMENT_STATUSES


def navigate(st, page, student_id=None):
    st.query_params.pop("page", None)
    st.session_state["navigation"] = page
    if student_id:
        st.session_state["advisor_student"] = student_id


def request_table(st, rows):
    st.dataframe([{
        "Request ID": r.id, "Student identifier": r.student,
        "Summary": r.text[:100], "Category": r.triage.category,
        "Urgency": r.triage.urgency, "Submitted (UTC)": r.submitted_at,
        "Status": r.status, "Synthetic demo": r.demo,
    } for r in rows], hide_index=True, width="stretch")


def request_detail(st, record):
    result = record.triage
    {"High": st.error, "Medium": st.warning, "Low": st.info}[result.urgency](
        f"{result.urgency} urgency · {result.category}")
    st.write("Request ID:", record.id)
    st.write("Predicted category (rule-based):", result.category)
    st.write("Assigned urgency:", result.urgency)
    st.write("Student identifier:", record.student)
    st.write("Description:", record.text)
    st.write("Current status:", record.status)
    st.write("Submitted (UTC):", record.submitted_at.isoformat())
    st.write("Matched category rules:", ", ".join(result.matched_categories) or "None")
    st.write("Matched keywords:", ", ".join(result.matched_keywords) or "None")
    st.write("Urgency explanation:", ", ".join(result.urgency_reasons) or "No urgency rule matched; risk has not been verified.")
    st.write("Human review recommended:", "Yes" if result.needs_review else "No — advisor verification still required")
    if record.demo:
        st.caption("Fictional synthetic demonstration record")



def show_history(st, rows):
    with st.expander("Status history"):
        st.dataframe(rows, hide_index=True, width="stretch")


def appointment_table(st, records):
    st.dataframe([{"Appointment ID": a.id, "Student": a.student, "Reason": a.reason,
                   "Preferred (UTC)": a.preferred_at, "Status": a.status,
                   "Advisor response": a.response, "Synthetic demo": a.demo}
                  for a in records], hide_index=True, width="stretch")


def overview(st, store, token):
    st.header("Advisor Dashboard")
    requests, appointments = store.requests(token), store.appointments(token)
    metrics = {
        "Total requests": len(requests),
        "Open requests": sum(r.status == "Open" for r in requests),
        "High urgency": sum(r.triage.urgency == "High" for r in requests),
        "In progress": sum(r.status == "In Progress" for r in requests),
        "Resolved": sum(r.status == "Resolved" for r in requests),
        "Pending appointments": sum(a.status == "Pending" for a in appointments),
    }
    for column, (label, value) in zip(st.columns(len(metrics)), metrics.items()):
        column.metric(label, value)
    if requests:
        st.subheader("Recent requests")
        request_table(st, filter_requests(requests, sort="Newest first")[:5])
        left, right = st.columns(2)
        with left:
            st.subheader("Priority breakdown")
            st.bar_chart(distribution(requests, "urgency"), color="#004684")
        with right:
            st.subheader("Request categories")
            st.bar_chart(distribution(requests, "category"), color="#004684")
    else:
        st.info("No advising requests for your assigned students.")
    st.subheader("Upcoming preferred times")
    upcoming = sorted((a for a in appointments if a.preferred_at > utc_now()
                       and a.status in {"Pending", "Reviewed", "Confirmed"}), key=lambda a: a.preferred_at)
    if upcoming:
        appointment_table(st, upcoming)
    else:
        st.caption("No upcoming appointment requests.")


def student_dashboard(st, store, token):
    from advisor_hub.academic import audit, catalog, show_profile

    st.header("Student Dashboard")
    profile, program = store.academic_profile(token, P.STUDENT_DASHBOARD)
    show_profile(st, profile, program)
    courses, lists, transfer = catalog()
    result = audit.audit(profile, program, courses, transfer, lists)
    requests, appointments = store.requests(token), store.appointments(token)
    metrics = {
        "Credits applied": f"{result.credits_applied:g}",
        "Credits remaining": f"{result.credits_remaining:g}",
        "Active advising requests": sum(r.status != "Resolved" for r in requests),
        "Pending appointments": sum(a.status == "Pending" for a in appointments),
    }
    for column, (label, value) in zip(st.columns(len(metrics)), metrics.items()):
        column.metric(label, value)
    if appointments:
        st.subheader("Your appointment requests")
        appointment_table(st, appointments)
    else:
        st.caption("You have no appointment requests.")
    for column, page in zip(st.columns(3), ("Degree Audit", "My Advising Requests", "Appointments")):
        column.button(page, on_click=navigate, args=(st, page))


def student_requests(st, store, token):
    st.header("My Advising Requests")
    st.caption("Use fictional details. Rules suggest routing and urgency for advisor review.")
    with st.form("student_request", clear_on_submit=True):
        description = st.text_area("Advising request description", max_chars=4000, height=150)
        submitted = st.form_submit_button("Submit request", type="primary")
    if submitted:
        try:
            record = store.submit_request(token, description, submission_token(st, "request_token"))
        except ValueError as error:
            st.error(str(error))
        else:
            st.session_state["request_token"] = uuid4().hex
            st.session_state["latest_request"] = record.id
            st.success("Request added to the advisor queue.")
    records = store.requests(token)
    if not records:
        st.info("You have no advising requests.")
        return
    request_table(st, records)
    ids = [r.id for r in records]
    preferred = st.session_state.get("latest_request")
    selected = st.selectbox("View your request", ids, index=ids.index(preferred) if preferred in ids else 0)
    record = next(r for r in records if r.id == selected)
    request_detail(st, record)
    if record.response:
        st.write("Advisor response", record.response)
    show_history(st, store.history(token, record.id))


def submission_token(st, key):
    return st.session_state.setdefault(key, uuid4().hex)


def update_key(record_id, *fields):
    # If another advisor updates this record, Streamlit receives a fresh form.
    digest = sha256(repr(fields).encode()).hexdigest()
    return f"edit_{record_id}_{digest}"


def advisor_queue(st, store, token):
    st.header("Advisor Queue")
    cols = st.columns(3)
    category = cols[0].selectbox("Category filter", ("All", *CATEGORIES))
    urgency = cols[1].selectbox("Urgency filter", ("All", *URGENCIES))
    status = cols[2].selectbox("Status filter", ("All", *REQUEST_STATUSES))
    search = st.text_input("Search request text, student identifier, or request ID")
    sort = st.selectbox("Sort requests", ("Priority, oldest first", "Newest first", "Oldest first"))
    rows = filter_requests(store.requests(token), category=category, urgency=urgency, status=status, search=search, sort=sort)
    if not rows:
        st.info("No requests match these filters.")
        return
    high = sum(r.triage.urgency == "High" for r in rows)
    if high:
        st.error(f"{high} High urgency request(s) in this view. Check active deadlines first.")
    request_table(st, rows)
    selected = st.selectbox("View full request", [r.id for r in rows],
                            format_func=lambda key: next(f"{r.student} · {r.triage.urgency} · {r.id}" for r in rows if r.id == key))
    record = next(r for r in rows if r.id == selected)
    with st.container(border=True):
        request_detail(st, record)
        note = store.request_note(token, record.id)
        show_history(st, store.history(token, record.id))
        st.button("Open student lookup", key=f"lookup_{record.id}", on_click=navigate,
                  args=(st, "Student Lookup", record.student))
        with st.form(update_key(record.id, record.status, record.response, note)):
            status = st.selectbox("Request status", REQUEST_STATUSES, index=REQUEST_STATUSES.index(record.status))
            response = st.text_area("Response visible to student", value=record.response, max_chars=4000)
            internal = st.text_area("Internal advisor note", value=note, max_chars=4000)
            save = st.form_submit_button("Save request status")
        if save:
            try:
                store.update_request(token, record.id, status, response, internal,
                                     expected=(record.status, record.response, note))
            except ValueError as error:
                st.error(str(error))
            else:
                st.rerun()

def student_appointments(st, store, token):
    st.header("Appointments")
    st.caption("Choose a preferred time in UTC. Requests are reviewed by the demo advisor.")
    with st.form("appointment_request", clear_on_submit=True):
        reason = st.text_area("Appointment reason", max_chars=4000)
        left, right = st.columns(2)
        date = left.date_input("Preferred date (UTC)", value=utc_now().date() + timedelta(days=1),
                               min_value=utc_now().date())
        preferred_time = right.time_input("Preferred time (UTC)", value=time(14, 0))
        submit = st.form_submit_button("Request appointment review", type="primary")
    if submit:
        try:
            preferred = datetime.combine(date, preferred_time, tzinfo=timezone.utc)
            store.submit_appointment(token, reason, preferred, submission_token(st, "appointment_token"))
        except (ValueError, TypeError) as error:
            st.error(str(error))
        else:
            st.session_state["appointment_token"] = uuid4().hex
            st.success("Appointment request submitted with Pending status.")
    records = store.appointments(token)
    st.subheader("Your appointment requests")
    if records:
        appointment_table(st, records)
    else:
        st.info("You have no appointment requests.")


def manage_appointments(st, store, token):
    st.header("Appointment Management")
    st.caption("Confirmation records a decision in Aggies Enroll. Calendar and email services are unavailable.")
    records = store.appointments(token)
    pending = [a for a in records if a.status == "Pending"]
    if pending:
        st.subheader("Pending requests")
        appointment_table(st, pending)
    else:
        st.info("No pending appointment requests.")
    if not records:
        return
    labels = {a.id: f"{a.student} · {a.status} · {a.id}" for a in records}
    selected = st.selectbox("Appointment request", list(labels), format_func=labels.__getitem__)
    record = next(a for a in records if a.id == selected)
    st.write("Reason", record.reason)
    st.write("Preferred (UTC)", record.preferred_at.isoformat())
    st.write("Submitted (UTC)", record.submitted_at.isoformat())
    st.write("Current status", record.status)
    show_history(st, store.history(token, record.id, appointment=True))
    with st.form(update_key(record.id, record.status, record.response)):
        status = st.selectbox("Appointment request status", PERSISTENT_APPOINTMENT_STATUSES,
                              index=PERSISTENT_APPOINTMENT_STATUSES.index(record.status))
        response = st.text_area("Response visible to student", value=record.response, max_chars=4000)
        save = st.form_submit_button("Save appointment status")
    if save:
        try:
            store.update_appointment(token, record.id, status, response, expected=(record.status, record.response))
        except ValueError as error:
            st.error(str(error))
        else:
            st.rerun()
