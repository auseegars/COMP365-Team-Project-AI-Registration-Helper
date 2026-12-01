# Message to Jarren

> Hey Jarren, I merged current main into PR #7 and carried over your corrected retrieval assertion. The Registration URL can appear anywhere in the returned sources, and the test still signs in through the Student Portal. PR #9 is still open.
>
> The integrated suite passed 155 tests and 92 subtests, with zero failures or skips. I labeled 18 synthetic triage cases before scoring. Category macro-F1 was 0.789, urgency macro-F1 was 0.745, and High recall was 4/6 (66.7%). The rules missed the clock-time and 30-minute deadlines and over-flagged one historical use of “urgent.” Please describe these as developer-labeled challenge-set results.
>
> I rebuilt MiniLM on the expanded 20-passage corpus. MiniLM, BM25, and keyword overlap each recovered all expected terms for 4/5 questions at top 3, with 0.90 mean term coverage. That's a retrieval diagnostic. Browser testing used cited retrieval without Ollama, and automated tests exercised the generation and citation paths with mocks. The details are in PR #7 under advisor_hub/final_presentation_evidence.
