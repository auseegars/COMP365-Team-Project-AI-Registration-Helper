# Aggies Enroll

A web hub for N.C. A&T College of Engineering students and advisors. Today a student's curriculum guide, advisor,
and registration portal live in separate places. Transfer students and underclassmen struggle to tell which courses
keep them on track, which electives count, and where the rules on holds, overrides, and transfer credit are explained.
Advisors spend limited appointment time on routine questions that arrive by email in no order.

Aggies Enroll puts those pieces in one Streamlit app and adds AI/ML components that a static portal cannot provide.

Course project for COMP 365 (Project X). This is a student prototype, not an official N.C. A&T service.

## Components

| Component | What it does | Method | Baseline | Owner |
|---|---|---|---|---|
| Degree audit | Compares a student's record, including transfer credit, with their curriculum and lists what remains and what they can take now | Rule engine over encoded curricula and AND-of-OR prerequisites | n/a (deterministic, hand-checked) | Ayana Seegars |
| Schedule builder | Builds a conflict-free next-semester schedule within prerequisites, credit limits, open seats, and blocked times | Constraint optimization (OR-Tools CP-SAT) | Greedy planner | Ryan Travers |
| Department timetabling | Weights course pairs students take together so the department timetable avoids conflicts | CP-SAT soft-constraint objective | Greedy | Caleb Milliken |
| Elective recommender | Suggests electives that fit a student's interests and still count toward the degree | Hybrid: interest match plus peer survey ratings, filtered by the degree audit | Most popular electives | Ryan Kevena |
| Information assistant | Answers registration questions from official pages, with citations | Retrieval-augmented generation: MiniLM embeddings plus local Llama 3.2 (3B) via Ollama | Keyword overlap, BM25 | Kamryn Schmidt |
| Advisor triage and hub | Sorts student requests by topic and urgency into an advisor queue; hosts every component in one app | Keyword rules; Streamlit | n/a | Rhaiyn Newby |
| Evaluation | Scores each component against its baseline and records reproducible evidence | `evaluate.py`, `evaluation_checkpoint3.py` | n/a | Jarren Woodward |

The degree audit is the shared eligibility check. The schedule builder only chooses courses the audit marks as eligible
and still needed, and the recommender only ranks electives that fill an open requirement slot.

## Results

All results below use **synthetic** student profiles, survey responses, and section data (see Responsible use).
They show that each method works and how it compares with its baseline. They are not measures of real-world accuracy.

| Component | Baseline | Approaches compared | Result | Best |
|---|---|---|---|---|
| Schedule builder (15 profiles) | Greedy | CP-SAT | Valid schedules 100% vs 93%; avg credits 16.7 vs 15.5; later courses unlocked 23.1 vs 19.3 | CP-SAT |
| Elective recommender (28 respondents, precision@5) | Most popular: 0.329 | Interest match only: 0.471; peer ratings only: 0.214; hybrid: 0.429 | 75 of 75 recommendations eligible (100%) | Interest match only |
| Information retrieval (5 questions, 11 passages) | Keyword overlap | BM25; MiniLM semantic search | Top-1: MiniLM 100% vs BM25 80%. Top-3 term coverage: 90% for all three | MiniLM |
| Degree audit | Audit before the transfer fix | Transfer category credit applied before shared electives | ECON 201 + BUS 110 now earn 6 credits (was 3). Guilford Tech CS transfer demo: 26 credits applied, 94 remaining | Fixed audit |

Notes:
- Greedy's one invalid schedule picked CAEE 401, which counts toward no unmet CS requirement.
- Peer ratings score lowest because 28 synthetic respondents give sparse ratings. The hybrid weights (0.6 interest, 0.4 ratings) are hand-set and should be re-tuned on a real survey.
- Recommender results used the bag-of-words fallback, not MiniLM embeddings.
- Retrieval coverage counts expected terms in the retrieved passages. It is not answer accuracy, and there are no human relevance labels yet.
- Advisor triage is a keyword-rule baseline. No trained classifier has been evaluated.

Tests: 130 passing (`python -m pytest -q`). The data validator prints OK.

## Quick start (Windows PowerShell, Python 3.12 or 3.13)

```powershell
git clone https://github.com/auseegars/COMP365-Team-Project-AI-Registration-Helper.git
cd COMP365-Team-Project-AI-Registration-Helper
python -m venv .venv
Set-ExecutionPolicy -Scope Process Bypass     # only if Activate.ps1 is blocked
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r advisor_hub/requirements.txt rank-bm25
python -m streamlit run advisor_hub/app.py
```

The app opens at http://localhost:8501. Sidebar pages: Overview, Student Requests, Advisor Queue, Appointments,
Degree Audit, Schedule Builder, Elective Recommendations, and Information Assistant.

Optional extras:
- **Semantic retrieval and embeddings:** `python -m pip install -r requirements-information-assistant.txt -r requirements-electives.txt`, then build the index with `python src/information_assistant/embeddings.py`. The first run downloads MiniLM.
- **Written answers in the Information Assistant:** install [Ollama](https://ollama.com) and run `ollama pull llama3.2:3b`. Without it, the assistant shows the retrieved sources only.

Without the optional extras, the app still runs: the assistant shows retrieved passages, and the recommender uses a bag-of-words fallback.

## Running each part

| Command | What it shows |
|---|---|
| `python -m pytest -q` | All unit and integration tests |
| `python src/audit/validate_data.py` | Consistency checks for every data file |
| `python examples/transfer_student_demo.py` | Degree audit for a synthetic Guilford Tech CS transfer student |
| `python src/schedule/schedule_builder.py data/profiles/schedule_demo_profiles.json SYN-CS-02` | One CP-SAT schedule (add `--greedy` for the baseline) |
| `python src/schedule/evaluate_schedules.py` | CP-SAT vs greedy on all 15 profiles |
| `python src/electives/recommend.py data/profiles/schedule_demo_profiles.json SYN-CS-05 --interests cybersecurity,ai_ml` | Elective recommendations for one student |
| `python src/electives/evaluate_recommender.py` | Precision@5 vs the most-popular baseline |
| `python -m src.information_assistant.bm25_baseline` | Ask the BM25 baseline a question |
| `python -m src.information_assistant.evaluate_retrieval` | Retrieval comparison (build the embeddings first) |
| `python evaluation_checkpoint3.py` | Runs every check and writes `results/checkpoint3_evaluation.json` |

## Data

| Data | Source | Size |
|---|---|---|
| Curricula: CS, EE, ME, ISE, Computer Eng., Civil, plus a first-year core | N.C. A&T 2025-2026 Undergraduate Catalog curriculum guides; CS Undergraduate Handbook (rev. 6/25/2025) | 6 majors + core |
| Course catalog with prerequisites | 2025-2026 catalog course descriptions, stored verbatim with catalog year and source in `data/catalog_prereqs.csv` | 257 courses; 23 prerequisites unknown (21 optional gen-eds, plus ECEN 327/427, which are not in the 2025-2026 catalog) |
| Transfer-credit map | A&T Transfer Articulation Tool, retrieved 2026-11-10, for 10 N.C. community colleges, including "X OR Y" and "X AND Y" equivalencies | 627 rows |
| Registrar information | ncat.edu Registrar page, collected by hand after scraping was blocked (HTTP 403) | 1 page, 11 passages |
| Student profiles, survey responses, section times and seats, advising requests | **Synthetic**, written by the team | 15 profiles, 28 responses, 1 term |

Field definitions are in [`repo docs/DATA_DICTIONARY.md`](repo%20docs/DATA_DICTIONARY.md). Known gaps are in
[`repo docs/DATA_GAPS.md`](repo%20docs/DATA_GAPS.md), and transfer-map details are in
[`repo docs/TRANSFER_NOTES.md`](repo%20docs/TRANSFER_NOTES.md).

## Repository folder contents

| Path | Contents |
|---|---|
| `advisor_hub/` | Streamlit app, triage classifier, request and appointment management, checkpoint evidence |
| `src/audit/` | Degree-audit engine and data validator |
| `src/schedule/` | CP-SAT schedule builder, greedy baseline, validity checker, timetabling objective and report |
| `src/electives/` | Hybrid elective recommender, survey loading, evaluation |
| `src/information_assistant/` | Scraping, chunking, embeddings, retrieval, BM25 baseline, RAG assistant, evaluation |
| `data/` | Courses, curricula, approved-course lists, transfer map, synthetic profiles, sections, survey, and assistant corpus |
| `tools/` | Scripts that rebuild the data from saved catalog and Articulation Tool pages |
| `examples/` | Small runnable demos |
| `tests/`, `advisor_hub/tests/` | Unit and integration tests |
| `evaluate.py`, `evaluation_checkpoint3.py`, `results/` | Metric functions, the evaluation runner, and its output |
| `docs/` | Component guides ([elective recommender](docs/ELECTIVE_RECOMMENDER.md), [information assistant](docs/INFORMATION_ASSISTANT.md)) and meeting notes |
| `repo docs/` | Data dictionary, data gaps, transfer notes, [schedule builder guide](repo%20docs/SCHEDULE_BUILDER.md) |

## Responsible use

- **Privacy (FERPA):** no real student records are used. Every profile, survey response, and advising request is synthetic. `data/private/` is gitignored.
- **Grounded answers:** the Information Assistant answers only from retrieved official pages and shows its sources. When it finds no support, it tells the student to contact their academic advisor.
- **Human in the loop:** the hub supports advisors and does not replace them. Triage never replies to students, and requests that match more than one category are flagged for human review. Appointment requests are not confirmed until an advisor reviews them.
- **Explainable decisions:** the degree audit is rule-based, so every result can be traced to a catalog requirement. Each prerequisite stores the catalog wording, year, and source.
- **Bias:** peer ratings can favor popular courses, so the recommender blends them with interest match. A real survey may under-represent some majors and transfer students, so results should be reported by group.
- **Data freshness:** catalog rules and transfer equivalencies change every year. Students must confirm results with the registrar or their advisor.
- **Planned, not built:** wellbeing messages routed to the top of the advisor queue with campus resources shown.

## Limitations and next steps

- Profiles, survey ratings, and section data are synthetic, and the test sets are small (15, 28, and 5 items). The pitch targets of 40 verified profiles, 120 test questions, and a usability study are not done yet.
- The assistant's corpus is one Registrar page. Live Llama generation has not been verified inside the app.
- Triage uses keyword rules. A trained classifier (TF-IDF with logistic regression) and its macro-F1 and urgent-recall evaluation are planned.
- The timetabling objective has not been measured against the published timetable.
- The graduation planner from the original pitch was not built.
- Minimum-grade and standing rules are stored but not enforced. The transfer map has not been cross-checked against the UNC System Transfer Course Guide, and ISE, Civil, and part of the ME elective lists are incomplete.

## Team and contributions

| Member | Role | Contribution | Evidence |
|---|---|---|---|
| Ayana Seegars | Team lead; curriculum and transfer data; degree audit | Six curricula and first-year core, course catalog, 627-row transfer map, 178 catalog prerequisites, degree-audit engine, validator, data tests and docs | [commits](https://github.com/auseegars/COMP365-Team-Project-AI-Registration-Helper/commits/main?author=auseegars) |
| Ryan Travers | Schedule builder | CP-SAT builder, greedy baseline, validity checker, tests | [PR #1](https://github.com/auseegars/COMP365-Team-Project-AI-Registration-Helper/pull/1) |
| Caleb Milliken | Department timetabling | Co-enrollment conflict weights, CP-SAT objective, greedy baseline, conflict report | [commit](https://github.com/auseegars/COMP365-Team-Project-AI-Registration-Helper/commit/f1678a3dcd7821338d3b501347e12a84a629bd39) |
| Kamryn Schmidt | Information assistant | Corpus collection and chunking, MiniLM retrieval, BM25 baseline, RAG with citations | [PR #2](https://github.com/auseegars/COMP365-Team-Project-AI-Registration-Helper/pull/2) |
| Jarren Woodward | Evaluation | Metric functions, Checkpoint 3 evaluation runner, test-set templates | [PR #3](https://github.com/auseegars/COMP365-Team-Project-AI-Registration-Helper/pull/3) |
| Ryan Kevena | Elective recommender; documentation | Survey, hybrid recommender, evaluation | [PR #4](https://github.com/auseegars/COMP365-Team-Project-AI-Registration-Helper/pull/4) |
| Rhaiyn Newby | Advisor hub and interface | Unified Streamlit app, triage classifier, advisor queue, appointments, retrieval comparison | [PR #5](https://github.com/auseegars/COMP365-Team-Project-AI-Registration-Helper/pull/5) |

## AI assistance

Some code, data tooling, and documentation were assisted
with Claude (Anthropothic). Each was reviewed and tested by the team member who owns that component.


## Final Evaluation Update — November 30, 2026

**Evaluation Lead: Jarren Woodward**

### Final Integrated Testing

- 130 automated tests passed
- 92 subtests passed
- Zero failed tests
- Execution time: 10.67 seconds

### Evaluation Contributions

- Developed reusable evaluation metrics.
- Compared component performance against baselines.
- Integrated the updated Information Assistant.
- Investigated and corrected an outdated source-order test assertion.
- Verified retrieved source content.
- Documented evaluation results and limitations.

### Information Assistant Update

- Knowledge base expanded from 11 to 20 passages.
- University sources increased from 1 to 2.
- Live RAG generation verified by the component owner.
- Seven supported question scenarios produced generated answers.
- Two unsupported-request scenarios returned successful refusals.

### Evaluation Evidence

- [Final Evaluation Report](results/final_evaluation_report.md)
- [Final Test Results](results/final_test_results.txt)

### Reproduce Testing

    python3 evaluate.py selftest
    python3 -B -m pytest -q

### Limitations

Automated test success does not establish real-world AI accuracy.
Independent held-out testing, answer correctness, and citation
accuracy validation remain outstanding.
