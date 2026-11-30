# Aggies Enroll — Final Evaluation Report

**Course:** COMP 365 — Artificial Intelligence and Machine Learning  
**Evaluation Lead:** Jarren Woodward  
**Date:** November 30, 2026

## 1. Evaluation Objective

The purpose of this evaluation is to assess the functionality,
reliability, and performance of the Aggies Enroll AI Registration
Helper. The evaluation covers degree auditing, schedule generation,
elective recommendations, information retrieval, and student
support triage.

## 2. Evaluation Lead Contributions

As the Evaluation Lead, I developed reusable evaluation metrics,
executed software tests, reproduced scheduling comparisons,
reviewed component-level results, and documented limitations.

The evaluation framework measures:

- Category Macro-F1 and urgent-request recall
- Answer correctness and citation accuracy
- Precision@5 and elective eligibility
- Schedule validity
- Graduation planning performance

## 3. Integrated Software Testing

The integrated project was tested using:

    python3 -B -m pytest -q

Final results:

- Tests passed: 130
- Subtests passed: 92
- Failed tests: 0
- Errors: 0
- Skipped tests: 0
- Execution time: 6.33 seconds

The evaluation metric self-test also passed, and the earlier
degree-audit test run passed all 27 tests.

These results demonstrate successful software regression and
integration testing, not real-world predictive accuracy.

## 4. Schedule Builder Evaluation

CP-SAT optimization was compared against a greedy baseline
using 15 synthetic student profiles per approach.

| Metric | CP-SAT | Greedy |
|---|---:|---:|
| Valid schedules | 100% | 93.3% |
| Average credits | 16.6 | 15.9 |
| Average required courses | 5.2 | 5.8 |
| Average course unlocks | 33.5 | 31.9 |
| Average objective score | 4296.7 | 4008.0 |

CP-SAT generated 15 valid schedules compared with 14 valid
schedules from the greedy approach.

The greedy approach produced one invalid schedule involving
ECON 201, which did not count toward an unmet degree requirement
for the evaluated student.

CP-SAT performed better on schedule validity and overall
objective score. However, both approaches contained unverified
prerequisites, and the profiles and sections were synthetic.

## 5. Elective Recommendation Evaluation

Existing repository evidence compared a hybrid recommendation
approach against a most-popular baseline.

| Metric | Result |
|---|---:|
| Hybrid Precision@5 | 43.6% |
| Popularity baseline Precision@5 | 32.9% |
| Improvement | 10.7 percentage points |
| Elective eligibility | 100% (75/75) |

The hybrid approach outperformed the popularity baseline on
the synthetic evaluation data.

The results are preliminary because independently collected
student preferences and approved eligibility rules still
require validation.

## 6. Information Assistant Evaluation

Three retrieval approaches were compared:

- Keyword overlap
- BM25 retrieval
- Semantic retrieval

The existing comparison used five questions and eleven
document chunks.

All three approaches achieved 90% mean term coverage and
complete term coverage on four of five questions.

The registration hold question exposed a retrieval limitation
across all three approaches.

Term coverage is a retrieval diagnostic and does not establish
answer correctness or citation accuracy. Independent passage
relevance judgments and generated-answer evaluation remain
outstanding.

## 7. Student Support Triage Evaluation

The deterministic keyword classifier was evaluated using
18 synthetic development fixtures.

| Metric | Fixture Result |
|---|---:|
| Category Macro-F1 | 100% |
| Urgency Macro-F1 | 100% |
| Urgent-request recall | 100% (4/4) |
| Correct category predictions | 18/18 |
| Correct urgency predictions | 18/18 |

These results demonstrate agreement with existing development
fixtures. They do not establish performance on unseen requests.

Known limitations include ambiguous requests, urgency negation,
unrecognized wording, and deadline interpretation.

Independent held-out testing is required before claiming
that the final performance targets have been achieved.

## 8. Degree Audit and Graduation Planning

The earlier degree-audit evaluation passed all 27 tests.

An executed fictional transfer example applied 26 credits
and identified 94 remaining credits.

Missing prerequisite information and overlapping elective
requirements remain areas requiring academic verification.

Graduation planner implementation and advisor-based graduation
term comparisons have not been independently verified.

## 9. Evaluation Target Status

| Metric | Target | Current Evidence |
|---|---|---|
| Category Macro-F1 | At least 80% | 100% development fixture agreement |
| Urgent recall | At least 95% | 100% development fixture recall |
| Answer accuracy | At least 85% | Not established |
| Citation accuracy | At least 90% | Not established |
| Precision@5 | Beat baseline | Achieved on synthetic data |
| Elective eligibility | 100% | Achieved on synthetic data |
| Schedule validity | 100% | Achieved by CP-SAT on synthetic data |
| Graduation term comparison | At least 90% | Not established |

Independent performance targets remain unverified.

## 10. Limitations and Future Improvements

- Collect independent and appropriately handled evaluation data.
- Obtain component-owner confirmation of expected outputs.
- Use independent labelers and adjudicate disagreements.
- Verify prerequisites, corequisites, and transfer rules.
- Evaluate generated answers and supporting citations.
- Test triage using unseen and ambiguous student requests.
- Expand elective evaluation using approved student survey data.
- Validate graduation planning against advisor-approved plans.
- Preserve human advisor review for uncertain recommendations.

## 11. Reproducibility and Evidence

Evaluation evidence is available in:

- evaluate.py
- evaluation_checkpoint3.py
- results/final_test_results.txt
- results/schedule_results.csv
- advisor_hub/checkpoint3_evidence/team_evaluation.json
- advisor_hub/checkpoint3_evidence/elective_evaluation.txt
- advisor_hub/checkpoint3_evidence/retrieval_comparison.json
- advisor_hub/checkpoint3_evidence/executed_examples.json
- advisor_hub/checkpoint_evidence/fixture_report.json
- advisor_hub/checkpoint_evidence/evaluation_plan.md

## 12. Conclusion

Aggies Enroll demonstrated successful integrated software
testing and promising preliminary component-level results.

CP-SAT improved schedule validity compared with the greedy
baseline, while hybrid elective recommendations improved
Precision@5 compared with popularity-based recommendations.

The evaluation framework provides a reproducible foundation
for measuring system performance. However, independent
validation remains necessary before claiming real-world
accuracy or readiness for production deployment.


## Final Integration Update — November 30, 2026

### Updated Integrated Testing Results

- Total tests passed: 130
- Total subtests passed: 92
- Failed tests: 0
- Execution time: 10.67 seconds
- Automated test pass rate: 100%

These results supersede the earlier integrated test results.

### Information Assistant Improvements

The updated Information Assistant includes:

- Live RAG generation using Ollama and Llama 3.2 (3B).
- Expanded knowledge base from 1 to 2 university sources.
- Increased text passages from 11 to 20 (81.8% growth).
- 384-dimensional semantic embeddings.
- Improved citation validation and refusal handling.
- Retrieval-only fallback when Ollama is unavailable.

The component owner reported seven supported question scenarios
producing generated answers and two successful unsupported-request
refusals.

### Integration Test Correction

Following the integration of the updated Information Assistant,
the initial test run produced 129 passing tests and one failure.

The failure resulted from an outdated assertion requiring the
Registration source to appear first in the retrieved results.

The Evaluation Lead inspected the retrieved passages and confirmed
that both the Student Q&A and Registration sources contained
relevant information about adding and dropping classes.

The integration test was updated to verify that the Registration
source appears among the retrieved results rather than requiring
a fixed ranking position.

Following this correction, all 130 tests and 92 subtests passed.

### Evaluation Lead Contributions

- Integrated the latest component updates.
- Independently reran the complete automated test suite.
- Identified and investigated an integration test failure.
- Verified retrieved source content.
- Corrected the outdated source-order assertion.
- Documented updated results and remaining limitations.

### Remaining Limitations

The automated test results demonstrate software functionality
under the tested conditions, not overall real-world AI accuracy.

Independent held-out evaluation, answer correctness, citation
accuracy, and broader retrieval relevance validation remain
outstanding.

The Information Assistant's manual testing results were reported
by the component owner and were not independently reproduced
during this evaluation.
