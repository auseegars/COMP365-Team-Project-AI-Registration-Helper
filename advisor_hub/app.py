"""Aggies Enroll. Run with Streamlit from the repository root."""
from pathlib import Path
import sqlite3
import sys
from uuid import uuid4

# Streamlit executes this file as a script and may omit the repository root.
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from advisor_hub.access import AccessDenied, P, require
from advisor_hub.session import SESSION_KEY, authenticated_identity, sign_in, sign_out
from advisor_hub.store import Store
from advisor_hub.workflow_pages import (
    advisor_queue, appointment_table, manage_appointments, navigate, overview,
    request_table, student_appointments, student_dashboard, student_requests,
)

STUDENT_PAGES = {
    "Student Dashboard": P.STUDENT_DASHBOARD,
    "Information Assistant": P.INFORMATION,
    "Degree Audit": P.STUDENT_AUDIT,
    "Schedule Builder": P.STUDENT_SCHEDULE,
    "Elective Recommendations": P.STUDENT_ELECTIVES,
    "My Advising Requests": P.STUDENT_REQUESTS,
    "Appointments": P.STUDENT_APPOINTMENTS,
}
ADVISOR_PAGES = {
    "Advisor Dashboard": P.ADVISOR_DASHBOARD,
    "Advisor Queue": P.ADVISOR_QUEUE,
    "Student Lookup": P.STUDENT_LOOKUP,
    "Academic Planning": P.STUDENT_LOOKUP,
    "Appointment Management": P.ADVISOR_APPOINTMENTS,
}
ADVISOR_TOOLS = {
    "Degree Audit": P.ADVISOR_AUDIT,
    "Schedule Builder": P.ADVISOR_SCHEDULE,
    "Elective Recommendations": P.ADVISOR_ELECTIVES,
}


def render_academic(st, store, token, page, permission, student_id=None):
    try:
        profile, program = store.academic_profile(token, permission, student_id)
        if page == "Degree Audit":
            from advisor_hub.audit_page import degree_audit_page as render
        elif page == "Schedule Builder":
            from advisor_hub.schedule_page import schedule_page as render
        elif page == "Elective Recommendations":
            from advisor_hub.elective_page import elective_page as render
        else:
            raise AccessDenied("Unknown academic tool.")
        render(st, profile, program)
    except (OSError, ValueError, KeyError, ImportError):
        st.error(f"{page} is unavailable. Check the component dependencies and project data files.")


def advisor_student_page(st, store, token, *, planning=False):
    st.header("Academic Planning" if planning else "Student Lookup")
    assigned = store.authorized_students(token)
    if not assigned:
        st.info("No synthetic student profiles are assigned to this advisor.")
        return
    selected = st.selectbox("Assigned student", assigned, key="advisor_student")
    if selected not in assigned:
        raise AccessDenied("You do not have permission to access this student record.")
    if planning:
        page = st.selectbox("Academic tool", list(ADVISOR_TOOLS))
        render_academic(st, store, token, page, ADVISOR_TOOLS.get(page), selected)
        return
    render_academic(st, store, token, "Degree Audit", P.ADVISOR_AUDIT, selected)
    st.button("Open academic planning", on_click=navigate, args=(st, "Academic Planning", selected))
    st.subheader("Advising requests")
    requests = store.requests(token, selected)
    if requests:
        request_table(st, requests)
    else:
        st.caption("No advising requests for this student.")
    st.subheader("Appointment requests")
    appointments = store.appointments(token, selected)
    if appointments:
        appointment_table(st, appointments)
    else:
        st.caption("No appointment requests for this student.")


def login_page(st, store):
    with st.container(horizontal=True, horizontal_alignment="center"):
        with st.container(width=540):
            st.title("Aggies Enroll")
            st.subheader("Sign in")
            st.caption("COMP 365 demonstration · Fictional accounts and records only · Student project")
            if st.session_state.pop("login_failed", False):
                st.error("Sign-in failed. Check your credentials or try again later.")
            if st.session_state.pop("session_ended", False):
                st.info("Your session ended. Sign in again to continue.")
            with st.form(st.session_state.setdefault("login_form", f"login_{uuid4().hex}"), clear_on_submit=True):
                username = st.text_input("Username", max_chars=64)
                password = st.text_input("Password", type="password", max_chars=128)
                submit = st.form_submit_button("Sign in", type="primary")
            if submit:
                if not sign_in(store, st.session_state, username, password):
                    st.session_state["login_failed"] = True
                st.rerun()


def portal(st, store, viewer, token):
    pages = {"student": STUDENT_PAGES, "advisor": ADVISOR_PAGES}.get(viewer.role)
    if pages is None:
        raise AccessDenied("You do not have permission to access this portal.")
    with st.sidebar:
        st.title("Aggies Enroll")
        st.text(f"Signed in as {viewer.username}")
        st.caption(f"Role · {viewer.role.title()}")
        if st.button("Log out"):
            sign_out(store, st.session_state)
            st.query_params.clear()
            st.rerun()
        page = st.radio("Navigation", tuple(pages), key="navigation")
        if viewer.role == "advisor":
            st.divider()
            st.caption("Optional synthetic fixtures are shared with accounts assigned to those profiles.")
            if st.button("Load synthetic demonstration requests"):
                store.demo_fixtures(token)
            if st.button("Reset demonstration records"):
                store.demo_fixtures(token, reset=True)
    st.title(f"{viewer.role.title()} Portal")
    st.caption("Aggies Enroll · COMP 365 · Fictional demonstration records")
    requested = st.query_params.get_all("page")
    if requested:
        if len(requested) != 1 or requested[0] not in pages:
            st.error("You do not have permission to access this page.")
            st.button("Return to portal", on_click=navigate, args=(st, next(iter(pages))))
            return
        page = requested[0]
    require(viewer, pages.get(page))
    if page == "Information Assistant":
        from advisor_hub.information_page import information_page

        information_page(st)
    elif page in ADVISOR_TOOLS:
        render_academic(st, store, token, page, pages[page])
    elif page in ("Student Lookup", "Academic Planning"):
        advisor_student_page(st, store, token, planning=page == "Academic Planning")
    else:
        render = {
            "Student Dashboard": student_dashboard,
            "My Advising Requests": student_requests,
            "Appointments": student_appointments,
            "Advisor Dashboard": overview,
            "Advisor Queue": advisor_queue,
            "Appointment Management": manage_appointments,
        }[page]
        render(st, store, token)


def main():
    import streamlit as st

    st.set_page_config(page_title="Aggies Enroll", page_icon="🎓", layout="wide")
    st.markdown(
        "<style>h1{border-bottom:4px solid #d4a500;padding-bottom:.5rem}</style>",
        unsafe_allow_html=True,
    )
    store = Store()
    if not store.path.is_file():
        st.title("Aggies Enroll")
        st.info("Initialize the local demonstration accounts with python -m advisor_hub.init_demo.")
        return
    try:
        had_session = SESSION_KEY in st.session_state
        viewer = authenticated_identity(store, st.session_state)
        if viewer is None:
            if had_session:
                st.query_params.clear()
                st.session_state["session_ended"] = True
            login_page(st, store)
        else:
            portal(st, store, viewer, st.session_state[SESSION_KEY])
    except AccessDenied as error:
        st.error(str(error))
    except sqlite3.Error:
        st.error("The local advising database is unavailable. Check its setup and try again.")


if __name__ == "__main__":
    main()
