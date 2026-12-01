# Test results

## December 1 integrated branch

Windows, Python 3.12, Streamlit 1.67.0, and Chrome via Playwright. The feature
branch contains origin/main at `47c67fa`, including Kamryn's expanded Registrar
corpus and citation rules. PR #9 remained open. Its corrected retrieval
assertion was applied to the authenticated test.

| Execution | Passed | Failed | Skipped | Subtests passed |
| --- | ---: | ---: | ---: | ---: |
| Full suite, `python -m pytest -q` | 155 | 0 | 0 | 92 |
| Focused authenticated Information Assistant and retrieval tests | 17 | 0 | 0 | — |
| Caleb's timetable objective and reporting tests | 2 | 0 | 0 | — |

The full run took 129.04 seconds and includes the focused suites. It covers
Student and Advisor sign-in, permissions, student data isolation, Degree Audit,
Schedule Builder, Elective Recommendations, Information Assistant, request
classification, advisor queue mutations, SQLite persistence, and appointments.

### Information Assistant and dependency fallbacks

- Rebuilt the ignored MiniLM index from the cached model. It contains **20
  vectors × 384 dimensions** for the merged corpus. The transcript question
  retrieved the Registrar Student Q&A in the running app.
- The browser verified live semantic retrieval with a clickable source and a
  quoted excerpt. The local Ollama endpoint did not respond, so the actual demo
  uses cited retrieval. Mocked tests exercised generated citations, missing
  and invalid citation numbers, the explicit unable-to-verify response, absent
  model, and connection failure. Citation checks do not establish factual
  entailment or answer accuracy.
- Tests exercised BM25 when embeddings are unavailable, keyword overlap when
  BM25 is also unavailable, greedy scheduling without OR-Tools, and the
  elective recommender's bag-of-words fallback.
- Ran the existing retrieval comparison on five development questions. At
  top 3 all three methods covered every expected term for **4/5** questions.
  Each had **0.90** mean term coverage. All three missed the expected term
  `hold` in the hold question. These are term-coverage diagnostics.

~~~powershell
& $python -m pytest -q
& $python -m pytest -q tests/test_advisor_hub_integration.py tests/test_information_assistant.py
& $python -m advisor_hub.retrieval_comparison
~~~

## November 30 baseline and prior release

November 30, 2026. Windows, Python 3.12, Streamlit 1.67.0.

| Execution | Passed | Failed | Skipped | Subtests passed |
| --- | ---: | ---: | ---: | ---: |
| Fresh baseline at origin/main, 6df722b | 130 | 0 | 0 | 92 |
| Role-based release, full suite | 151 | 0 | 0 | 92 |
| New database, authorization, and session tests | 19 | 0 | 0 | — |
| Authenticated Streamlit interface and integration tests | 19 | 0 | 0 | — |

The full suite added 21 cases. The student and advisor setup in existing
interface regressions was updated for mandatory authentication. Existing
classification, urgency, queue, transfer, schedule, recommendation, and
retrieval behavior is exercised against the new routes.

The new tests verify unique salts, hashed password verification, account and
instance rate limits, token revocation, idle and absolute expiry, widget
cleanup, forged identity denial, scoped reads and mutations, private notes,
idempotent submission under concurrency, and visibility after reopening the
database. Every authenticated test uses its own temporary database or a
temporary fixture shared only by that suite.

The catalog validator reported OK. It retained upstream warnings for 23 missing
prerequisite records, eight prerequisite stubs, 73 inferred credit values, and
the documented civil engineering 121 versus 120 credit discrepancy.

The Information Assistant tests cover cited retrieval fallback and simulate
Ollama availability and connection failures. The final browser walkthrough
used the advising and audit pages and did not require a live Ollama model
or a generated semantic index.
