"""Streamlit workflows using independent sessions and a shared temporary database."""
from datetime import time
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from advisor_hub.management import utc_now
from advisor_hub.session import SESSION_KEY
from advisor_hub.tests.support import click, go, login, provision_test_accounts

try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None

APP = Path(__file__).resolve().parents[1] / "app.py"
HOLD = "I have a registration hold and registration closes tomorrow."


@unittest.skipIf(AppTest is None, "Streamlit not installed; install advisor_hub/requirements.txt")
class InterfaceTests(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(TemporaryDirectory())
        path = Path(temp) / "app.sqlite3"
        self.store, self.passwords = provision_test_accounts(path)
        self.enterContext(patch.dict("os.environ", {"AGGIES_DB_PATH": str(path)}))
        self.at = self.new_session()

    def new_session(self):
        app = AppTest.from_file(str(APP), default_timeout=20).run()
        self.assertFalse(app.exception)
        return app

    def sign_in(self, user="student_demo", app=None):
        login(self.at if app is None else app, user, self.passwords[user])

    def select(self, label):
        return next(s for s in self.at.selectbox if s.label == label)

    def requests(self):
        return self.store.requests(self.at.session_state[SESSION_KEY])

    def appointments(self):
        return self.store.appointments(self.at.session_state[SESSION_KEY])

    def test_empty_pages(self):
        self.sign_in("advisor_demo")
        self.assertEqual([m.value for m in self.at.metric], ["0"] * 6)
        for page in ("Advisor Queue", "Appointment Management", "Student Lookup", "Academic Planning",
                     "Advisor Dashboard"):
            go(self.at, page)
        click(self.at, "Log out")
        self.sign_in()
        for page in ("My Advising Requests", "Appointments", "Student Dashboard"):
            go(self.at, page)

    def test_submit_process_and_rerun_without_duplicates(self):
        self.sign_in()
        go(self.at, "My Advising Requests")
        self.assertFalse(self.at.text_input)
        self.at.text_area[0].input(HOLD)
        click(self.at, "Submit request")
        (record,) = self.requests()
        self.assertEqual(record.triage.urgency, "High")
        self.assertEqual(record.triage.category, "Registration Holds")
        self.assertEqual(record.status, "Open")
        self.at.run()
        self.assertEqual(len(self.requests()), 1)
        click(self.at, "Log out")

        advisor = self.new_session()
        self.sign_in("advisor_demo", advisor)
        go(advisor, "Advisor Queue")
        for status in ("In Progress", "Resolved"):
            next(s for s in advisor.selectbox if s.label == "Request status").set_value(status)
            advisor.text_area[0].input("Student-visible follow-up")
            advisor.text_area[1].input("Private note")
            click(advisor, "Save request status")
            self.assertEqual(advisor.dataframe[0].value.iloc[0]["Status"], status)
        go(advisor, "Advisor Dashboard")
        self.assertEqual([m.value for m in advisor.metric], ["1", "0", "1", "0", "1", "0"])
        click(advisor, "Log out")

        self.sign_in()
        go(self.at, "My Advising Requests")
        updated = self.requests()[0]
        self.assertEqual((updated.id, updated.status), (record.id, "Resolved"))
        self.assertTrue(any("Student-visible follow-up" in row.value for row in self.at.markdown))
        self.assertFalse(any("Private note" in row.value for row in self.at.markdown))
        self.assertNotIn("Request status", [s.label for s in self.at.selectbox])
        click(self.at, "Log out")
        self.sign_in("student_demo_2")
        go(self.at, "My Advising Requests")
        self.assertEqual(self.requests(), [])
        self.assertFalse(self.at.dataframe)
        self.assertNotIn("Advisor Queue", self.at.sidebar.radio[0].options)

    def test_invalid_request_shows_validation(self):
        self.sign_in()
        go(self.at, "My Advising Requests")
        click(self.at, "Submit request")
        self.assertTrue(self.at.error)
        self.assertEqual(self.requests(), [])

    def test_demo_filters_sort_and_reset(self):
        self.sign_in("advisor_demo")
        click(self.at, "Load synthetic demonstration requests")
        click(self.at, "Load synthetic demonstration requests")
        self.assertEqual(len(self.requests()), 7)
        self.assertEqual(len(self.appointments()), 1)
        go(self.at, "Advisor Queue")
        self.assertEqual(self.at.dataframe[0].value.iloc[0]["Urgency"], "High")
        self.select("Category filter").set_value("Course Selection").run()
        self.assertEqual(len(self.at.dataframe[0].value), 1)
        self.select("Urgency filter").set_value("High").run()
        self.assertEqual(len(self.at.dataframe), 0)
        self.select("Urgency filter").set_value("All").run()
        self.select("Category filter").set_value("All").run()
        self.at.text_input[0].input("no such request").run()
        self.assertEqual(len(self.at.dataframe), 0)
        self.at.text_input[0].input("").run()
        self.select("Sort requests").set_value("Newest first").run()
        self.assertFalse(self.at.exception)
        click(self.at, "Reset demonstration records")
        self.assertEqual(self.requests(), [])
        self.assertEqual(self.appointments(), [])

    def test_appointment_submit_and_update(self):
        self.sign_in()
        go(self.at, "Appointments")
        self.assertFalse(self.at.text_input)
        self.at.text_area[0].input("Discuss academic goals")
        click(self.at, "Request appointment review")
        self.assertEqual(len(self.appointments()), 1)
        self.assertEqual(self.appointments()[0].status, "Pending")
        self.at.run()
        self.assertEqual(len(self.appointments()), 1)
        click(self.at, "Log out")
        self.sign_in("advisor_demo")
        go(self.at, "Appointment Management")
        self.select("Appointment request status").set_value("Reviewed")
        click(self.at, "Save appointment status")
        self.assertEqual(self.appointments()[0].status, "Reviewed")
        self.assertTrue(any("No pending appointment requests" in e.value for e in self.at.info))
        go(self.at, "Advisor Dashboard")
        self.assertEqual(self.at.metric[5].value, "0")
        click(self.at, "Log out")
        self.sign_in()
        go(self.at, "Appointments")
        self.assertEqual(self.at.dataframe[0].value.iloc[0]["Status"], "Reviewed")

    def test_invalid_appointment_shows_validation(self):
        self.sign_in()
        go(self.at, "Appointments")
        click(self.at, "Request appointment review")
        self.assertTrue(self.at.error)
        self.assertEqual(self.appointments(), [])

    def test_past_appointment_time_rejected_in_ui(self):
        self.sign_in()
        go(self.at, "Appointments")
        self.at.text_area[0].input("Discuss goals")
        self.at.date_input[0].set_value(utc_now().date())
        self.at.time_input[0].set_value(time(0, 0))
        click(self.at, "Request appointment review")
        self.assertTrue(any("future" in e.value for e in self.at.error))
        self.assertEqual(self.appointments(), [])

    def test_status_filter_refresh_after_resolving(self):
        self.sign_in("advisor_demo")
        click(self.at, "Load synthetic demonstration requests")
        go(self.at, "Advisor Queue")
        self.select("Status filter").set_value("Open").run()
        self.select("Request status").set_value("Resolved")
        click(self.at, "Save request status")
        self.assertEqual(len(self.at.dataframe[0].value), 6)
        self.select("Status filter").set_value("Resolved").run()
        self.assertEqual(len(self.at.dataframe[0].value), 1)
        self.assertEqual(self.select("Request status").value, "Resolved")

    def test_login_feedback_and_direct_page_guards(self):
        self.at.query_params["page"] = "Advisor Queue"
        self.at.run()
        self.assertFalse(self.at.sidebar.radio)
        login(self.at, "student_demo", "incorrect")
        self.assertTrue(any("Sign-in failed" in e.value for e in self.at.error))
        self.assertEqual(self.at.text_input[1].value, "")
        self.sign_in()
        self.assertTrue(any("permission" in e.value for e in self.at.error))
        self.assertFalse(self.at.header)
        click(self.at, "Return to portal")
        self.assertEqual(self.at.header[0].value, "Student Dashboard")
        self.at.query_params["page"] = "Degree Audit"
        self.at.query_params["student_id"] = "SYN-CS-02"
        self.at.query_params["role"] = "advisor"
        self.at.run()
        self.assertEqual(self.at.header[0].value, "Degree Audit")
        self.assertFalse(self.at.selectbox)
        self.assertTrue(any("SYN-CS-01" in row.value for row in self.at.markdown))
        self.assertFalse(any("SYN-CS-02" in row.value for row in self.at.markdown))

    def test_session_expiry_clears_private_widgets(self):
        self.sign_in()
        self.at.session_state["information_history"] = ["private"]
        self.at.session_state["schedule_result"] = "private schedule"
        token = self.at.session_state[SESSION_KEY]
        self.store.logout(token)
        self.at.run()
        self.assertFalse(self.at.sidebar.radio)
        self.assertTrue(any("session ended" in e.value for e in self.at.info))
        for key in (SESSION_KEY, "information_history", "schedule_result"):
            self.assertNotIn(key, self.at.session_state)
