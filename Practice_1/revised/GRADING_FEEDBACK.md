# Practice 1 - grading feedback and follow-up

**Official final grade: 93.0/100.** The submitted implementation and written answers remain unchanged in `../hub_search/` (submission snapshot: `b3fdf9cf8c0fe0f89418350204f5d2fdcbad038c`). This is a post-grading improvement, not a resubmission or a new official grade.

## Breakdown reported by the grader

| Component | Result |
| --- | ---: |
| Correctness | 11 of 12 tests, all 11 optimal |
| Correctness points awarded | 57/60 |
| Heuristic quality | 35.7/40 |
| Code grade | 92.7/100 |
| Written answers | 96/100 |
| Weighted code contribution (90%) | 83.4 |
| Weighted written contribution (10%) | 9.6 |
| **Final grade** | **93.0** |

The grader reported correctness as 95% in the grading calculation. The scores above reproduce the awarded breakdown rather than recomputing the percentage from the raw test count.

## Key findings

- Test 3: fewer hubs than colors caused every assignment to be rejected. The expected behavior was to serve at least one color rather than leave all locations unassigned.
- Most tests ran in less than 0.5 seconds. The slowest were test 8 (6.09 seconds) and test 10 (6.24 seconds).
- The original heuristic was admissible on all eight scored tests. Its mean ratio to the optimum was approximately 0.47. Full heuristic credit was reached at a ratio of 0.5.
- The detailed output printed `h(goal) = 0`, causing the automatic heuristic score to be zero. The grader manually calculated `h(initial)` instead.
- The counting and spanning-forest bound proofs were correct, as was the answer to question 2. The anchored partition representation was praised for eliminating duplicate group orderings.
- The grader liked the 96-pop improvement on the nationwide experiment, but requested mixed-color tests, comparison with exhaustive search, and a tighter heuristic that reflects group sizes.

| Grader test | Heuristic/optimum | Notes |
| --- | ---: | --- |
| 5 | 0.40 | 4.0/5 |
| 6 | 0.46 | Near threshold |
| 7 | 0.46 | Near threshold |
| 8 | 0.44 | 4.4/5 |
| 9 | 0.55 | Full points |
| 10 | 0.43 | 4.3/5 |
| 11 | 0.62 | Full points |
| 12 | 0.38 | 3.8/5 |

## Follow-up checklist

- [x] Preserve submitted code, answers, and original visualization.
- [x] Fix partial coverage when the hub budget is insufficient.
- [x] Report the initial state's heuristic.
- [x] Design a tighter admissible and consistent full-coverage heuristic.
- [x] Add regression tests, including mixed colors, duplicates, disconnected components and zero hubs.
- [x] Benchmark original and revised A* on the same county scenarios against exhaustive partition enumeration.
- [x] Reduce expensive group median computation using lower-bound pruning and a feasible incumbent.
- [ ] Retest the actual grading suite if it becomes available (private grader inputs were not provided).

See [the revised solution](README.md) for the implementation, proof and benchmark results.
