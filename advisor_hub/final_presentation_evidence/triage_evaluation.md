# Final triage evaluation

December 1, 2026. All 18 requests are synthetic English examples written for
a small challenge set. The expected labels were frozen in commit `6615ba5`
before running the existing classifier. No rule changes were made after
scoring. This is a developer-labeled diagnostic, with no independent reviewer
or held-out student data.

Expected labels reflect the human interpretation of the whole request. Multiple
routing intents or insufficient context go to Other/Needs Review. High means
immediate action or an imminent deadline. Medium covers near-term attention
or an active registration block without an immediate deadline. Low covers
routine cases and historical or negated urgency without a current deadline.

| Metric | Result |
| --- | ---: |
| Category macro-F1 across six labels | 0.789 |
| Category exact matches | 14/18 |
| Urgency macro-F1 across three labels | 0.745 |
| Urgency exact matches | 14/18 |
| High urgent recall | 4/6 (66.7%) |

| ID / scenario | Synthetic input | Expected category | Actual category | Expected urgency | Actual urgency |
| --- | --- | --- | --- | --- | --- |
| FP-01 / Unfamiliar wording | The portal puts a lock on my enrollment every time I try to add a class. | Registration Holds | Other/Needs Review | Medium | Low |
| FP-02 / Unfamiliar wording | Which classes should fill the gaps in my timetable next fall? | Course Selection | Course Selection | Low | Low |
| FP-03 / Unfamiliar wording | I want to map out all eight semesters before choosing a summer load. | Degree Planning | Other/Needs Review | Low | Low |
| FP-04 / Unfamiliar wording | Can we sit down one on one this week to go over my options? | Appointments | Other/Needs Review | Medium | Medium |
| FP-05 / Unfamiliar wording | Where do I pick up the paperwork after I finish my final semester? | Graduation | Other/Needs Review | Low | Low |
| FP-06 / Ambiguous request | The portal says something is missing. What should I do? | Other/Needs Review | Other/Needs Review | Low | Low |
| FP-07 / Ambiguous request | A form closes tomorrow, but I cannot tell which office should receive it. | Other/Needs Review | Other/Needs Review | High | High |
| FP-08 / Multiple categories | I need an appointment to review my degree audit. | Other/Needs Review | Other/Needs Review | Low | Low |
| FP-09 / Multiple categories | My graduation application is due tonight and I have a registration hold. | Other/Needs Review | Other/Needs Review | High | High |
| FP-10 / Negated urgency | This is not urgent. Can you confirm my degree requirements? | Degree Planning | Degree Planning | Low | Low |
| FP-11 / Negation with deadline | This is not urgent, but my graduation application closes tomorrow. | Graduation | Graduation | High | High |
| FP-12 / Negated urgency | There is no rush on my appointment. I can meet whenever you are free. | Appointments | Appointments | Low | Low |
| FP-13 / False urgency | I read the catalog today. Which courses are electives? | Course Selection | Course Selection | Low | Low |
| FP-14 / False urgency | The email uses the word urgent for a hold that was cleared last month. Do I need to keep the receipt? | Registration Holds | Registration Holds | Low | High |
| FP-15 / Actual immediate deadline | My graduation form locks at 4 p.m. and it is already 3:55 p.m. | Graduation | Graduation | High | Low |
| FP-16 / Actual immediate deadline | I have a registration hold. The registration window ends in 30 minutes. | Registration Holds | Registration Holds | High | Medium |
| FP-17 / Actual immediate deadline | My elective approval is due within 24 hours. | Course Selection | Course Selection | High | High |
| FP-18 / Mid-range timing | Could we schedule an advising meeting next week? | Appointments | Appointments | Medium | Medium |

## Per-label support and F1

| Label | Support | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: |
| Registration Holds | 3 | 1.000 | 0.667 | 0.800 |
| Degree Planning | 2 | 1.000 | 0.500 | 0.667 |
| Course Selection | 3 | 1.000 | 1.000 | 1.000 |
| Graduation | 3 | 1.000 | 0.667 | 0.800 |
| Appointments | 3 | 1.000 | 0.667 | 0.800 |
| Other/Needs Review | 4 | 0.500 | 1.000 | 0.667 |
| High | 6 | 0.800 | 0.667 | 0.727 |
| Medium | 3 | 0.667 | 0.667 | 0.667 |
| Low | 9 | 0.800 | 0.889 | 0.842 |

## Interpretation

- FP-01, FP-03, FP-04 and FP-05 show how indirect language can miss the intended route.
- FP-08 and FP-09 show the review route for known phrases spanning multiple categories.
- FP-10 and FP-11 show that a negated cue is suppressed while a separate matched deadline can still trigger High.
- FP-14 shows that a historical use of urgent can still trigger High. FP-15 and FP-16 show missed urgency for clock times and deadlines stated in minutes.
- These outcomes guide review and possible future labeling. They are not estimates of performance on campus advising traffic.

Reproduce scores from the repository root with the existing evaluator.

~~~python
import json
from pathlib import Path
from advisor_hub.evaluation import evaluate_requests

fixture = Path("advisor_hub/final_presentation_evidence/triage_expected.json")
print(json.dumps(evaluate_requests(json.loads(fixture.read_text(encoding="utf-8"))), indent=2))
~~~
