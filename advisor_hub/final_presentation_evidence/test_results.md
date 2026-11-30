# Test results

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
