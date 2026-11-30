# COMP 365 final presentation evidence

Aggies Enroll replaced its shared, unauthenticated interface with separate
Student and Advisor portals. Signed-in accounts determine role and academic
profile. Advising requests and appointments persist across independent
browser sessions in a shared SQLite database.

- [Architecture, setup, and limitations](../docs/ROLE_BASED_ACCESS.md)
- [Permission matrix](permission_matrix.md)
- [Automated test results](test_results.md)
- [60–90 second speaking and click script](role_access_demo_script.md)

## Browser demonstration

The walkthrough ran on November 30, 2026 using Playwright with local Chrome
and a loopback Streamlit server. It used randomly generated fictional
passwords and a temporary SQLite file. The advisor used a separate browser
context. Screenshots show the running app with synthetic data.

| Check | Observed result | Capture |
| --- | --- | --- |
| Login gate | A signed-out browser saw the login form. Invalid credentials showed a generic error and cleared the password field. | [Login](screenshots/01-login.png) |
| Student portal | student_demo opened the dashboard and the degree audit for SYN-CS-01. The student sidebar did not contain Advisor Queue. | [Student degree audit](screenshots/02-student-degree-audit.png) |
| Student submission | The registration-hold example produced Registration Holds, High, and Open. | [Open student request](screenshots/03-student-request-open.png) |
| Advisor action | The independent advisor context found the same submission, reviewed its classification, and saved In Progress with a public response and an internal note. | [Advisor Queue](screenshots/04-advisor-queue.png) |
| Student return | After both accounts logged out, the first student signed in again and saw In Progress and the public response. The internal note was absent. | [Updated student request](screenshots/05-student-status-update.png) |
| Isolation | student_demo_2 had an empty request list. The direct Advisor Queue link was denied even when the URL supplied role and student parameters. | [Second student's portal](screenshots/06-second-student-isolation.png) |
| Appointments | The student submitted a future preferred time. The advisor recorded Confirmed with a visible response. The appointment remained in the student's portal after signing in again. | [Appointment confirmation](screenshots/07-appointment-confirmation.png) |

| Streamlit restart | After restarting the server with the same SQLite file, a new browser context signed in and saw the In Progress request and appointment record. | — |

## Implementation summary

Authentication uses unique-salt PBKDF2-HMAC-SHA256 hashes. Streamlit keeps an
opaque session token while SQLite stores its digest and timestamps. Each
protected service operation checks the current role and ownership or explicit
assignment. SQLite transactions cover submissions, status changes, and audit
events. Student-visible responses and advisor-only notes have separate fields
and access paths.

The UI reuses the team's academic, retrieval, and scheduling components.
The timetable objective and reporting tools remain independent of the
student-specific schedule builder. The prototype uses local accounts and
synthetic data, and has no campus identity provider or external appointment
scheduling. Codex assisted with implementation, tests, and documentation.
