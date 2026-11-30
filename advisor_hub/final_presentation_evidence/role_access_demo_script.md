# Aggies Enroll presentation demo

## Before presenting

Run these commands in PowerShell from the repository root.

~~~powershell
py -3.12 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt -r advisor_hub/requirements.txt rank-bm25
$env:AGGIES_DB_PATH = Join-Path $PWD ("advisor_hub/runtime/presentation-{0}.sqlite3" -f (Get-Date -Format 'yyyyMMdd-HHmmss'))
& $python -m advisor_hub.init_demo
& $python -m streamlit run advisor_hub/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
~~~

Choose three different fictional passwords of 12 to 128 characters when prompted.
Open http://127.0.0.1:8501. Keep the fictional passwords handy offscreen and
copy this request text before starting.

> I have a registration hold and registration closes tomorrow.

## 60–90 seconds

| Time | Click and verify | Say |
| --- | --- | --- |
| 0–18s | Sign in as **student_demo**. Show **Student Dashboard** and open **Degree Audit**. Show **SYN-CS-01** and the student sidebar. | “Before, anyone could open advisor controls. Now the account determines the portal. This student can see their own audit and advising activity. Sign-in checks a salted password hash, and the server session expires or ends at logout.” |
| 18–33s | Open **My Advising Requests**, paste the prepared text, and click **Submit request**. Show **Registration Holds**, **High** urgency, and **Open**. Click **Log out**. | “The original triage rules flag the hold and tomorrow's deadline. The request is linked to this student's account and saved in SQLite.” |
| 33–52s | Sign in as **advisor_demo**. Open **Advisor Queue**, find the submitted request, set **Request status** to **In Progress**, click **Save request status**, and log out. | “The advisor sees the same request because this student is assigned to them. Here is the rule explanation. I'll move it to In Progress.” |
| 52–68s | Sign in again as **student_demo**. Open **My Advising Requests** and show **In Progress**. Click **Log out**. | “The student sees that update after signing back in. We kept the team's audit, schedule optimizer, elective rankings, and cited Information Assistant.” |
| 68–88s | Sign in as **student_demo_2**. Open **My Advising Requests** and show **You have no advising requests** and the student sidebar. | “The second student has their own profile and cannot see the first request or open the advisor queue. This prototype uses local fictional accounts. Campus sign-in and an institutional security review would come before real use.” |

For a longer rehearsal, visit http://127.0.0.1:8501/?page=Advisor%20Queue
while signed out. Sign in as the second student and show **You do not have
permission to access this page**. Click **Return to portal** to resume.
