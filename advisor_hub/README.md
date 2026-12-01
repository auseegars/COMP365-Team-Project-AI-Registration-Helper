# Aggies Enroll Advisor Hub

The Student Portal and Advisor Portal use separate logins and permissions.
Students see their own academic record and advising activity. Advisors review
requests, manage appointments, and use the existing academic tools for assigned
synthetic profiles. Changes persist in the local shared database.

Use fictional records and account credentials for this COMP 365 prototype.

- [Setup, security, and architecture](docs/ROLE_BASED_ACCESS.md)
- [Final presentation evidence](final_presentation_evidence/README.md)
- [60–90 second presentation script](final_presentation_evidence/role_access_demo_script.md)
- [Historical Checkpoint 3 evidence](checkpoint3_evidence/README.md)
- [Historical classifier evaluation plan](checkpoint_evidence/evaluation_plan.md)

## Classifier methodology and API

The preserved `classify_request(text: str) -> TriageResult` is a deterministic
English keyword baseline, not a trained ML model. The immutable result exposes
`category`, `urgency`, `matched_categories`, `matched_keywords`, `urgency_reasons`,
and `needs_review`. It does not persist data. Non-string input raises TypeError.

Category labels: Registration Holds, Degree Planning, Course Selection,
Graduation, Appointments, Other/Needs Review. Text normalization handles case,
Unicode compatibility characters, punctuation, and whitespace; matching uses
whole words/phrases. Zero or multiple category matches go to Other/Needs Review.

Urgency is independent: High for explicit urgency or supported near/missed
deadlines; Medium for holds, general deadlines, soon/this week/next week; Low
when no urgency rule matches. Simple negations suppress explicit urgency cues
without hiding a separate deadline. Incidental dates alone are Low. Matched rules
explain routing; no probabilities or confidence percentages are produced.


The original evaluation measured agreement on 18 hand-labeled development
fixtures. Independently labeled data would be required to estimate real-world
classification and urgent-request recall.

## Integration points

- `access.py`, `database.py`, and `session.py` implement accounts, permissions, and sessions.
- `store.py` enforces record scope and persists requests, appointments, and history.
- `app.py` and `workflow_pages.py` route and render the portals.
- The academic adapters reuse the team's degree audit, scheduler, and recommender.
- The Information Assistant integration retains cited retrieval and optional Ollama generation.
- `management.py` retains the record models, validation, queue filters, and historical fixtures.
- `evaluation.py` and `retrieval_comparison.py` retain the evaluation utilities.
