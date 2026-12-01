# December 1 live demonstration

## Start the rehearsal

Open PowerShell. This machine already has the verified project environment
from Checkpoint 3. Use a fresh SQLite file for each walkthrough. Neither
account provisioning nor the demo needs a real student record.

~~~powershell
Set-Location C:\NCAT\aggies-role-access
$python = "C:\NCAT\COMP365-Team-Project-AI-Registration-Helper\.venv-cp3\Scripts\python.exe"
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
$env:AGGIES_DB_PATH = Join-Path $PWD ("advisor_hub/runtime/final-{0}.sqlite3" -f (Get-Date -Format 'yyyyMMdd-HHmmss'))
& $python -m advisor_hub.init_demo
& $python -m streamlit run advisor_hub/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
~~~

If the existing environment is unavailable, create one first from the feature
worktree and use its Python path for the remaining commands.

~~~powershell
py -3.12 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt -r advisor_hub/requirements.txt -r requirements-information-assistant.txt
~~~

The verified worktree already has a local MiniLM index for 20 passages. To
rebuild it, run the command below before launching Streamlit. Offline mode
works with the cached model. A new machine without a model cache needs an
online first build. When the index or model is unavailable, the assistant
automatically uses BM25, or keyword overlap if BM25 is unavailable.

~~~powershell
& $python -m src.information_assistant.embeddings
~~~

Open **http://127.0.0.1:8501**. The initializer prompts for a distinct fictional
password of 12 to 128 characters for each account. Enter the passwords offscreen.

| Username | Scope |
| --- | --- |
| student_demo | SYN-CS-01, first-year computer science |
| advisor_demo | All 15 explicitly assigned synthetic profiles |
| student_demo_2 | SYN-CS-02, used for the isolation check |

## Click-by-click walkthrough

| Step | Click or enter | Expected output |
| --- | --- | --- |
| 1. Student Dashboard | Sign in as **student_demo**. | **Student Portal**, **Student Dashboard**, **SYN-CS-01**, and an empty advising count on the fresh database. |
| 2. Degree Audit | Click **Degree Audit** in the sidebar or the dashboard shortcut. Expand **Remaining requirements** if needed. | **0 credits applied**, **120 remaining** for the first-year synthetic profile. |
| 3. Schedule Builder | Open **Schedule Builder**. Keep **Spring 2027 (SYNTHETIC)** and the default credit and time preferences. Click **Generate schedules**. | **Greedy baseline** schedules **15 credits** and **CP-SAT optimization** schedules **17 credits**. The independent checker passes both. If OR-Tools is unavailable, show the greedy baseline and the fallback message. |
| 4. Elective Recommendations | Open **Elective Recommendations**. Choose **Cybersecurity** under **Academic interests**, dismiss the options with **Esc** or click outside, and click **Generate recommendations**. | Show **COMP 320 · Fundamentals of Cybersecurity** and the eligibility and ranking explanation. Peer ratings are synthetic. |
| 5. Information Assistant | Open **Information Assistant**. Enter **How do I request a transcript?** and click **Ask Information Assistant**. | This machine shows **Retrieval only**, a **Student Qa** source link, and the excerpt explaining three transcript request options. Point to the link and excerpt. Generation depends on the separately running Ollama service and installed model. |
| 6. Submit a request | Open **My Advising Requests**. Enter **I have a registration hold and registration closes tomorrow.** Click **Submit request**. | **Registration Holds**, **High**, **Open**. Point to **hold** and **closes tomorrow** in the rule explanation. Click **Log out**. |
| 7. Update as advisor | Sign in as **advisor_demo** and open **Advisor Queue**. Select the new request if necessary. Set **Request status** to **In Progress**. Enter **Please check your registration hold details.** under **Response visible to student**. Click **Save request status**, then **Log out**. | The request is scoped to **SYN-CS-01** and now reads **In Progress**. |
| 8. Return as student | Sign in again as **student_demo**. Open **My Advising Requests**. | The same request shows **In Progress** and the public response. Expand **Status history** to show the transition. |
| 9. Demonstrate isolation | Log out. Open **http://127.0.0.1:8501/?page=Advisor%20Queue** and sign in as **student_demo_2**. Click **Return to portal** and open **My Advising Requests**. | The direct advisor link is denied and the second student's request list is empty. |

The optional appointment check uses **Appointments → Request appointment
review** with a future UTC time, then **Appointment Management → Confirmed →
Save appointment status** as the advisor. The student can see the resulting status.
Confirmations stay within the prototype.

## Caleb's separate timetable demonstration

Run from the feature worktree in a second PowerShell window with the same
Python environment. The helper creates two temporary synthetic timetables and
calls Caleb's existing reporter.

~~~powershell
& .\advisor_hub\final_presentation_evidence\timetable_demo.ps1 -Python $python
& $python -m pytest -q tests/test_timetable_objective.py
~~~

In the JSON, point to **2 → 0 weighted conflicts** and **100.0% reduction for
this two-section example**. The proposed timetable moves MATH 131 by one hour
while keeping the two section IDs and the same synthetic co-enrollments.
The two existing tests exercise the CP-SAT objective, greedy comparison,
hard constraints, and reporter validation. This is a department timetable
example. The portal Schedule Builder above plans one student's schedule.
