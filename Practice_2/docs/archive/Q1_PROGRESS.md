# Practice 2 - Q1 progress

> Archived December 24 notes. The December 27 staff clarifications supersede the method numbers, output format and grading assumptions below. See the [current guide](../../README.md).

**All ten steps completed on 24 December 2026.** The submission module is [q1.py](../../hub_search/q1.py). See the [implementation plan](Q1_PLAN.md) and [current submission review](SUBMISSION_REVIEW.md).

- [x] Read the handout, previous grading feedback and search lectures. Prefer the lecture's fitness-proportional selection and single cut for the GA.
- [x] Graph loading, BFS, coverage, state scoring and legal moves
- [x] Method 1 - A* and the initial heuristic
- [x] Method 2 - Hill climbing and five restarts
- [x] Method 3 - Simulated annealing and ten proposals
- [x] Method 4 - Three beams and ten consecutive snapshots
- [x] Method 5 - Ten individuals and the first new population
- [x] Public interface, paths, details and standalone checks
- [x] Practice 1-style assessment and fresh scenarios
- [x] Lecture audit, documented decisions and final verification

## Verification

- All 38 [unit and integration tests](../../tests/test_q1.py) passed. All five methods ran in both output modes in isolated Python processes with the CSV beside the module and then in the caller's directory.
- The [grading simulation](../../tests/grade_q1.py) verified 1,944 public calls. All passed route, coverage and output checks. Local methods reached 958/960 optima on the practice-style layouts and 955/960 on fresh layouts. A* matched 24/24 independently calculated optima.
- The 12-case review gave a weighted estimate of **98.5/100**. Testing the chosen settings on 24 separate layouts gave **97.8/100**. See the [updated review](SUBMISSION_REVIEW.md) for assumptions and results.
- [x] Compare the previous and revised annealing settings on 24 new layouts and reproduce the PDF results from a clean checkout.

## Written submission

- [x] Write all three answers in English using the Practice 1 layout.
- [x] Verify the sample crossover costs, annealing probabilities and the [parameter comparisons](../../tests/compare_settings.py).
- [x] Draw the four-queens graph and board, verify the solution and check the AC-3 derivation against the lecture.
- [x] Render all four pages and check the PDF and source for identifying information.

The two submission files are [q1.py](../../hub_search/q1.py) and [answers.pdf](../../hub_search/answers.pdf). The [editable source](../../docs/answers.typ) is available for the later Hebrew translation.
