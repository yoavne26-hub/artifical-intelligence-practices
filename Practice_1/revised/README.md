# Practice 1 - Revised Hub Search

This is a post-grading improvement of the submitted 93/100 solution. The original `../hub_search/q1.py`, written answers, and visualization are unchanged. See [grading feedback](GRADING_FEEDBACK.md) for the original evaluation.

## Quick start

From the repository root (Python 3.10+; standard library only):

```bash
python3 -m unittest discover -s Practice_1/revised -v
python3 Practice_1/revised/benchmark.py
python3 -i Practice_1/revised/q1.py
```

In the interactive prompt:

```python
locations = [
    ("Washington County, UT", "Blue"),
    ("Hudspeth County, TX", "Blue"),
    ("Fairfield County, CT", "Red"),
]
find_hub(locations, 1, 1, True)  # Serve the 2 Blue starts, leave Red unassigned
find_hub(locations, 2, 1, True)  # Full coverage, cost 7, initial heuristic 7
```

## 1. Correctness: partial coverage

When full coverage is feasible, the optimization objective is unchanged: minimize the sum of shortest-path distances to same-party hubs, using at most the hub budget. When full coverage is impossible, the handout permits unassigned locations but does not specify exactly how competing partial solutions should be ranked. The revised solver chooses a **lexicographic objective**: maximize the number of input locations served, then minimize their total travel distance. `Cost` is the finite sum for served locations; an unassigned location still prints `No hub assigned` and `Cost: inf` for its individual path. A zero-hub input therefore serves zero locations and prints total cost zero. The grader's precise partial-cost convention and hidden test input are unavailable.

Partition the starts into components by party and graph reachability. A single hub can serve all starts in one such component, but cannot serve a different component. If there are more components than hubs, maximum coverage needs one hub in each of the largest components. If several components tie at the cutoff, choose the ones with lowest exact single-hub costs. This is an exact shortcut, not a heuristic guess: adding a second hub in a selected component would leave another positive-sized component unserved and reduce coverage. Duplicates count as separate input entries. The initial partial-coverage bound uses the same component sizes, breaking cutoff ties by their lower bounds rather than exact medians.

## 2. New heuristic: a group-aware partition relaxation

Represent a state as `(U, k)`, with a bitmask of unassigned input indices and `k` remaining hub slots. A legal action anchors a same-party, mutually reachable group `G` at the first unassigned index and assigns its optimal hub. For any legal group let `m = |G|`, `q(G)` be the number of distinct counties in the group, `d(i,j)` the BFS distance between starts, and `c(G)` the exact group cost (sum of distances to its optimal hub).

For `m >= 2`, define three lower bounds:

- **Counting:** `q(G) - 1`.
- **Pairwise:** `ceil(sum_{i<j in G} d(i,j) / (m-1))`.
- **Matching:** maximum sum of distances over disjoint pairs of indices in `G` (a maximum-weight matching, with unmatched indices allowed).

Let `L(G)` be the maximum of these three, and let `L(G) = 0` for a singleton. For state `(U,k)`, compute `h(U,k)` as the minimum sum of `L(G)` over every legal partition of `U` into at most `k` groups. An empty set costs zero; an impossible full-coverage state costs infinity. Solve this relaxation by memoized subset DP, without scanning every county for every possible group median.

### Admissibility

For a hub `v`, the triangle inequality gives `d(i,j) <= d(i,v) + d(j,v)`. Summing over all unordered pairs counts each distance to the hub exactly `m-1` times. Consequently the pairwise bound is no larger than the integral true group cost. For a matching, each index occurs at most once, so the sum of its paired distances is also no larger than the total distance to `v`. The counting bound holds because at most one distinct county can have zero distance to a hub. Thus `L(G) <= c(G)`.

Take the optimal true partition and substitute `L(G)` for each exact `c(G)`. Its relaxed cost is no larger than its true cost, and minimizing over all relaxed partitions can only lower it. Hence `h(U,k)` is admissible for full coverage.

### Consistency

For an action removing `G` and spending one slot, combining `G` with an optimal relaxed partition of the successor is a legal relaxed partition of the current state. Therefore:

```
h(U,k) <= L(G) + h(U-G,k-1) <= c(G) + h(U-G,k-1).
```

The empty state's heuristic is zero. An infeasible successor has infinite bound. This proves consistency for the full-coverage A* search. The partial-coverage case is solved by the exact component shortcut above rather than full-coverage state transitions.

### Why the new bound dominates the original

For any legal group, the minimum spanning tree has weight no more than the average weight of stars centered at each of its `m` input indices: `2 * sum_{i<j} d(i,j) / m`. Consequently half the MST weight cannot exceed the pairwise bound. Taking the union of each group's tree produces a legal forest for any relaxed partition. Its weight is at least the minimum spanning-forest weight; rounding up preserves the lower bound. Adding the group counting bounds similarly dominates the original global counting bound (`sum q(G) >= q(U)`). Taking the minimum over partitions therefore still gives a heuristic at least as large as both old bounds, for every feasible state.

## 3. Faster A* search

- Cache the relaxed states, group lower bounds, matching bounds, and exact medians.
- Select one feasible partition from the relaxation and evaluate its real cost as an initial upper bound (incumbent).
- Before scoring a candidate group across the county graph, prune if `g + L(G) + h(successor)` cannot improve the incumbent.
- While scoring a median in alphabetical order, stop immediately on attaining `L(G)`, because no candidate can be cheaper.
- Expand feasible states in A* order `f = g + h`. Discard dominated states and prune paths whose `f` cannot improve the incumbent. Once the next open-state lower bound reaches the incumbent, its cost is proved optimal.

The relaxation and exact search are exponential in the number of input locations (the assignment limits it to ten). The relaxation is computationally more expensive than the old heuristic alone, but much cheaper than evaluating all county medians on these examples.

## 4. Measured benchmarks

One local run on arm64 Python 3.15.2. All solvers share precomputed BFS distances; timings exclude CSV loading and BFS. Exhaustive enumeration visits all legal partitions, including unserved choices, with exact group costs and no A* or lower-bound pruning. The seven full-coverage cases use the same objective in both original and revised solvers. The scarce example compares the original failure with the revised partial optimum. Queue pops count every actual removal, including stale entries; the partial shortcut uses zero pops, and the revised incumbent can prove optimality without popping a goal.

| Scenario | Served | Optimum | Initial h: original -> revised | Queue pops: original -> revised | Original (s) | Revised (s) | Exhaustive (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Assignment example | 3/3 | 7 | 4 -> 7 | 3 -> 1 | 0.0019 | 0.0005 | 0.0041 |
| Fewer hubs than colors | 2/3 | 7 | Infeasible -> 7 | 0 -> 0 | 0.0000 | 0.0006 | 0.0041 |
| Southwest 8, blue | 8/8 | 5 | 5 -> 5 | 4 -> 1 | 0.2044 | 0.0031 | 0.4260 |
| Nationwide 8, blue | 8/8 | 72 | 36 -> 70 | 38 -> 1 | 0.3551 | 0.0029 | 0.4704 |
| Nationwide 8, mixed | 8/8 | 72 | 37 -> 70 | 18 -> 1 | 0.0339 | 0.0022 | 0.0525 |
| Nationwide 10, blue | 10/10 | 93 | 47 -> 90 | 86 -> 3 | 2.1911 | 0.0113 | 3.3990 |
| Nationwide 10, mixed | 10/10 | 72 | 37 -> 70 | 50 -> 1 | 0.0636 | 0.0034 | 0.1020 |
| Nationwide 10, mixed (2 hubs) | 10/10 | 137 | 61 -> 118 | 3 -> 2 | 0.0044 | 0.0037 | 0.0874 |

**Results:** all eight revised solutions matched the exhaustive optimum. On the seven full-coverage scenarios, the average heuristic/optimum ratio improved from **0.579 to 0.964**. All seven exceeded the grader's 0.5 threshold. These are new local fixtures, not the eight original hidden heuristic tests; no new official grade is claimed.

The strongest observed runtime improvement was the nationwide ten-blue scenario (about 194x faster in this single run). Local timings are illustrative, not a promise of performance on the grader's hardware. See [raw results](benchmark_results.csv) and [benchmark.py](benchmark.py) to reproduce them.

## 5. Verification

The regression suite has ten tests, including 60 seeded random small mixed/duplicate cases validated against independent exhaustive enumeration of *hub sets*, rather than partitions. It also verifies admissibility and consistency on feasible small-state transitions, partial coverage tie-breaking, disconnected components, zero budget, nonzero heuristic gaps, and the printed initial bound. The eight larger county benchmarks independently enumerate partitions and validate exact coverage and cost.

The original visualizer is intentionally still connected to the original solver; its replay metrics and screenshots correspond to the submission. The revised solver is a standalone `q1.py` with the same four-argument entry point for future coursework.
