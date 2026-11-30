# Role-based access in Aggies Enroll

Aggies Enroll is a COMP 365 prototype with fictional student records. Each
account has one role assigned during local provisioning. Both portals share
one SQLite database, so an advisor's changes appear in the student's next
authorized view.

## Set up and launch

Run these commands from the repository root in Windows PowerShell.

~~~powershell
py -3.12 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt -r advisor_hub/requirements.txt rank-bm25
& $python -m advisor_hub.init_demo
& $python -m streamlit run advisor_hub/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
~~~

Open http://127.0.0.1:8501 when Streamlit prints the local URL. The initializer
prompts for a different fictional password of 12 to 128 characters for each
account. Running the initializer again rotates passwords and revokes existing
sessions for those accounts while preserving advising records.

| Username | Role | Access |
| --- | --- | --- |
| student_demo | Student | SYN-CS-01 |
| student_demo_2 | Student | SYN-CS-02 |
| advisor_demo | Advisor | 15 explicitly assigned synthetic profiles |

For automated setup, pass AGGIES_STUDENT_DEMO_PASSWORD,
AGGIES_STUDENT_DEMO_2_PASSWORD, and AGGIES_ADVISOR_DEMO_PASSWORD through the
initializer's environment and clear them afterward. The web server reads the
stored hashes. Set AGGIES_DB_PATH for both initialization and launch to use
a different database. The default is advisor_hub/runtime/aggies.sqlite3. For a
clean rehearsal, choose a new local .sqlite3 file.

## Permissions and workflows

The [permission matrix](../final_presentation_evidence/permission_matrix.md)
lists the scope of each page and operation.

- **Student.** Open **My Advising Requests**, describe the issue, and submit.
  The portal takes the student identifier from the signed-in account. Students
  see classification, urgency and explanations, status history, and the public
  advisor response. Academic pages use the same account mapping.
- **Advisor.** Open **Advisor Queue**, filter or search, and select an assigned
  student's request. Change its status, enter a student-visible response, or
  add an internal note. **Student Lookup** shows audit and advising activity.
  **Academic Planning** offers the audit, schedule, and electives.
- **Appointments.** Students submit a reason and future preferred UTC time.
  Advisors can review, confirm, decline, or cancel an assigned student's
  request and include a response. Confirmations are recorded in Aggies Enroll.
- **Synthetic fixtures.** The optional load button adds seven historical demo
  request descriptions and one appointment mapped to synthetic profiles.
  Reset removes only seeded fixtures within the advisor's scope. For the live
  walkthrough, start with a clean database and let the student create the request.

## Authentication and storage

1. **Verify credentials.** The database uses PBKDF2-HMAC-SHA256 with 600,000
   iterations, independent random 16-byte salts, and constant-time comparison
   for existing accounts. Sign-in errors use one message. Up to five failures
   per username per 15-minute window and 30 failures per instance per one-minute
   window are allowed before a temporary lock. Unused usernames count too.
2. **Resolve the session.** The server creates a random 32-byte bearer token.
   Streamlit keeps the opaque token in session state. SQLite stores a SHA-256
   digest, account ID, issuance time, and last activity. Protected reruns
   resolve the current role and student mapping. The inactivity limit is 30
   minutes and the absolute limit is eight hours. Logout revokes the token and
   clears widget state, private academic results, and conversation history.
3. **Enforce permissions and scope.** The page dispatcher checks permissions.
   Each protected storage call resolves the token again. SQL predicates scope
   requests and appointments to the student's own ID or the advisor's explicit
   assignments. Academic lookup applies the same checks before loading a
   profile. URL and widget values supply navigation, while the server resolves identity.
4. **Persist related updates together.** SQLite uses foreign keys, unique
   constraints, parameterized values, WAL journaling, and transactions.
   Submission tokens prevent replay for a student and operation. Status,
   responses, and audit events update in one transaction. Student queries
   exclude internal notes and note events. Academic outputs and conversations
   stay in the current Streamlit session. Shared caches hold catalog data
   and public retrieval resources.

## Team integrations and tests

Role-aware adapters pass authorized profiles to the existing audit,
transfer-credit, schedule, validation, and elective components. The scheduler
keeps greedy and optional CP-SAT paths. Evaluation and the department-level
timetable objective and report are available as separate tools.

The Information Assistant uses its existing fallback when semantic retrieval is
unavailable. For semantic retrieval, install requirements-information-assistant.txt
and build the index with the command below. Generated answers also need Ollama
with llama3.2:3b. When generation is unavailable, the app displays retrieved
sources. Electives retain their bag-of-words fallback.

~~~powershell
& $python -m pip install -r requirements-information-assistant.txt
& $python -m src.information_assistant.embeddings
~~~

Run the full regression suite or the focused role-access tests.

~~~powershell
& $python -m pytest -q
& $python -m pytest -q advisor_hub/tests/test_role_access.py advisor_hub/tests/test_app.py tests/test_advisor_hub_integration.py
~~~

AppTest and service tests use temporary databases and fictional credentials.
See [recorded results](../final_presentation_evidence/README.md).

## Security and known limitations

- Use a loopback server and synthetic data. Local filesystem access grants
  access to the database and backups. The prototype has local accounts with
  no university identity provider, institutional security review, or recovery.
- The demo advisor can access all 15 synthetic profiles. Production advising
  requires institution-managed, least-privilege roster assignments.
- Shared rate limits can temporarily lock out a username or the instance.
  Production needs per-client controls, abuse monitoring, MFA, and account recovery.
- Server-side expiration takes effect on the next rerun or protected call.
  Previously rendered material can remain on an idle browser screen until it refreshes.
- Production requires HTTPS, managed storage and backups, access reviews,
  retention policies, and institutional privacy and security review.
- Triage is a rules-based aid. Advisors verify urgency and eligibility.
  Appointment requests have no calendar conflict check, email delivery, or
  university scheduling integration.

Codex assisted with implementation, tests, and documentation. The evidence
records the executed checks and genuine screenshots.
