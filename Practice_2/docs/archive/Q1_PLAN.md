# Practice 2 - Plan for q1.py

> Archived December 24 notes. The December 27 staff clarifications supersede the method numbers, output format and grading assumptions below. See the [current guide](../../README.md).

Place the requested campaign hubs, serve every input with a reachable same-party hub when feasible, and minimize total county changes. Keep the implementation in one importable Python file. All five methods are implemented in [q1.py](../../hub_search/q1.py). See the [progress checklist](Q1_PROGRESS.md) and [test results, lecture comparison and written explanations](Q1_REVIEW.md). This plan reflects the final implementation.

## 1. What the grader will call

```python
def find_hub(locations, hub_number, search_method, detail_output):
```

The [handout](../../ex%202.pdf) (pp. 1-4) specifies up to 10 locations, up to 5 hubs, and five method IDs. Follow the example's ordered sequence of `(county, party)` pairs. Preserve duplicate entries and the exact CSV county strings. Use full party names on input and `(B)` or `(R)` in output.

| ID | Required method | Extra output when detail_output is true |
| --- | --- | --- |
| 1 | A* with a nontrivial heuristic. Correctness is ungraded for this method. | Heuristic value alongside the existing total cost |
| 2 | Hill climbing with 5 restarts | None |
| 3 | Simulated annealing through at most t = 200 | 10 considered actions with acceptance probabilities |
| 4 | Local beam search, width 3 | The bag at 10 consecutive steps |
| 5 | Genetic algorithm, population 10 | The entire new population after the first generation |

The handout also requires written justification for the annealing schedule and the genetic algorithm in `answers.pdf`. Save the final choices and supporting measurements during implementation. Questions 2 and 3 are outside this plan.

## 2. What one search step means

For methods 2-5, a state is a **sorted tuple of distinct (county, party) hubs**. Derive assignments from the hubs. One move changes a single hub and then reassigns all locations to their closest eligible hubs. Hubs can occupy counties outside the input list.

The handout example has only one feasible grouping with two hubs. Both Blue locations must share a hub and Fairfield must use a Red hub. The placement still matters. These distances were checked by BFS on [the supplied CSV](../../adjacency.csv), with Red fixed at Fairfield County, CT.

| Blue hub | Washington County, UT | Hudspeth County, TX | Fairfield to Red | Total |
| --- | ---: | ---: | ---: | ---: |
| McKinley County, NM | 4 | 5 | 0 | 9 |
| Cibola County, NM | 4 | 4 | 0 | 8 |
| Apache County, AZ | 3 | 4 | 0 | 7 |

McKinley and Apache are adjacent. That single relocation saves two moves. The two Blue starts are seven edges apart, so the triangle inequality rules out a lower total. Use 7 as the optimal benchmark. The printed 9 in the handout illustrates the output format. A search over groupings alone would miss these real moves and could leave annealing and beam search with nothing to trace.

## 3. Shared data, scoring and decisions

Use only the Python standard library. Adapt the [revised Practice 1 solver](../../../Practice_1/revised/q1.py) inside `q1.py`. No imports from Practice 1, third-party packages, network calls, data loading or printing on import. Keep all mutable caches and search history local to one invocation.

| Function or class | Responsibility |
| --- | --- |
| `load_county_graph` | Find the CSV beside the module, then in the working directory. Register both endpoints, add undirected edges, remove self-edges, deduplicate and sort neighbors. |
| `Problem.__init__` | Run `shortest_paths` (BFS) once per distinct start county. Keep distances, predecessors, original input indices and compatible groups. |
| `Problem.assignments`, `Problem.cost` | Given hubs, return ordered assignments and finite travel cost. Unserved entries are marked individually. Break equal distances by county name. Cache by canonical state. |
| `initial_state`, `neighbors` | Construct valid starting placements and generate legal one-hub replacements. |
| `astar`, `hill_climb`, `anneal`, `local_beam`, `genetic` | Return the placement selected by the method and the requested trace. Only method 1 invokes A*. |
| `Problem.path`, `print_result` | Rebuild routes once for the winning state and format all five methods consistently. |
| `find_hub` | Prepare data, dispatch one solver, re-evaluate its winner, and print exactly once. |

**Coverage rules.** Group input indices by party and connected component. One hub can serve any number of locations in its group, even when the route passes through counties of another party. Rank solutions by `(unserved_count, served_distance_sum)`, smaller first. Each duplicate input contributes separately. For fixed hubs, nearest compatible assignment minimizes the sum because hubs have no capacity limit.

**Decisions where the handout leaves room for interpretation**

- Count each distinct (county, party) pair in a component with demand for that party as one eligible site. Two different parties can have hubs in the same county. Compute `target = min(hub_number, number_of_eligible_sites)` once. Use that target for initialization, A* completion, crossover, validation and output. List all chosen hubs, including any unused ones. Never duplicate a hub to fill space.
- If there are enough hubs, cover every group. Otherwise one hub in each of the largest groups maximizes the served count. A second hub within a group adds no coverage. Break ties at the cutoff by lowest attainable one-hub distance sum, then by first input index. Fix those selected groups throughout the run. This is our policy for the under-specified partial case, informed by [Practice 1 feedback](../../../Practice_1/revised/GRADING_FEEDBACK.md).
- For an unserved entry, print `No hub assigned` in both its assignment and path slot and `Cost: inf` for its path. The total sums only served paths. With no starts or no available hubs, the finite sum is zero. Empty input and zero hubs are defensive tests.
- For A* use the initial lower bound in detailed output, following the previous grader's feedback. A goal state's remaining cost is always zero. Retain the actual solution cost separately.

### Initial placement and legal moves

1. Place one hub at a randomly chosen input county in each selected group. Fill spare slots by sampling distinct unoccupied demand sites, weighted by current distance for hill climbing and squared distance for the other local methods. See the [initial placement study](../../research/INITIALIZATION.md). When all are served at zero cost, fill any remaining slots from unused compatible sites. Use bounded retries and distinct legal moves for diversity in the beam and GA pools.
2. Generate three kinds of replacement for each hub. Move it to an adjacent county, jump to a demand site in any selected group using that group's party, or move it to a county minimizing the sum of distances for its current nonempty assignment group. This last candidate is a **graph median**. Cache it by input indices. If a spare hub serves at least two inputs, also try the median after adding one other compatible input. Skip median moves for an idle hub.
3. Reject duplicate labeled hubs, unchanged states and moves that would leave any selected group uncovered. Deduplicate resulting states. Cross-group transfers of spare hubs let the algorithms change how many hubs each party gets. Search jumps change the proposed placement only. Printed travel routes always follow actual graph edges.
4. Sort candidates before sampling or breaking ties. Inject a local `random.Random` instance into the solvers so tests can replay seeds without changing the four public arguments. Detail mode must consume no extra random draws.

For graph size V, E and s distinct starts, setup takes O(s(V + E)) time after loading and sorting. A normal evaluation checks at most 10 x 5 distances. A graph median may scan all reachable counties once per distinct group. Reconstruct paths only for final output. Measure median scans separately if they dominate runtime.

## 4. Solver behavior

### 1. A* reference

Port the revised anchored partition search, cached group costs, nonzero lower bound and pruning. Use the shared partial-coverage rule, including the first-input tie-break. Convert returned assignments to distinct labeled hubs, filling any unused requested slots with eligible unused placements, then apply the shared evaluator. Check that this preserves the optimum. Check all methods against a separate exhaustive partition solver in the grading script. Never use it to seed, repair, stop or replace their answers.

### 2. Hill climbing

Interpret five restarts literally as one initial climb plus five fresh starts. On each climb, score all legal neighbors and take the cheapest strict improvement. Stop that climb on a tie, a worse best neighbor or an empty neighborhood. Keep the best of all six runs. Verify restart counts internally. Both output modes must look identical for the same random seed.

### 3. Simulated annealing

Start with one feasible placement. At each step sample one legal successor uniformly. Use the **current** cost for the acceptance decision and return the final current placement, following the lecture.

```text
t = 1, ..., 200
T(t) = 2 * (0.1 / 2) ** ((t - 1) / 199)
delta = candidate_cost - current_cost
p = 1 if delta <= 0 else exp(-delta / T(t))
```

Accept if a uniform draw in [0, 1) is below p. Coverage stays fixed, so delta always compares finite costs. At t = 1 a one-step deterioration is accepted about 60.65% of the time. At t = 200 the probability is about 0.00454%. Starting at 2 reached the optimum in 152 of 160 development runs, compared with 147 of 160 starting at 10.

Record the first ten proposals before changing the current state, including rejections. Record t, old and new labeled hub, delta, temperature, probability and decision. Stop after step 200 or if no legal move exists. Preserve tiny probabilities with significant digits or scientific notation.

### 4. Local beam search

Initialize three placements, distinct where possible. At every round pool **all** legal successors of all three states and choose the three cheapest distinct placements globally. One parent may supply all three winners. Keep the best-ever placement separately. Save the complete three-state bag and costs after each of rounds 1-10, with no initial bag counted.

Run up to 50 rounds, stopping after 10 consecutive rounds without improving the best cost. Allow genuine repeated bags on plateaus. If fewer than three distinct successors exist, retain all and reuse actual successors to fill the three slots. If the entire pool is empty, stop. For both beam and annealing, a genuinely immovable input gets only the trace that exists, with a brief explanation in detailed mode. Never fabricate actions.

### 5. Genetic algorithm

Use 10 individuals in every generation. Follow the single-cut example and fitness-based selection in `Search 2.pdf`, pp. 3-4.

| Decision | Final behavior |
| --- | --- |
| Chromosome | Store distinct labeled hubs. For reproduction, align one reserved gene per covered group in both parents, then append the spare hubs in random order. |
| Selection | Draw two parents independently with weights `1 / (1 + cost - minimum_population_cost)^2`. Equal costs have equal weights. |
| Crossover | Cut after a uniformly chosen position from 1 to the chromosome length. Keep the first parent's prefix and the second parent's suffix. Replace duplicate hubs with unused parental hubs. |
| Mutation | With probability 0.15 per child, sample a legal one-hub move if available. Use the same fitness rule over its alternatives. |
| Replacement | Record all ten first-generation children after mutation. Replace the full population at every step. Return the best member of the last generation. |
| Termination | Complete generation 1. Stop at zero cost, 30 consecutive generations without a new best or 60 total generations. |

**Why crossover stays feasible.** Both parents have one gene from the same party and connected component at each reserved position. Whichever parent contributes that position, the child retains coverage. Removing duplicate hubs keeps at least one copy of each reserved gene. The two parents together have enough distinct hubs to refill any empty slots. See [the worked example](Q1_REVIEW.md) for a child that improves on both parents.

## 5. Output contract

Follow the handout's full example. Use ` ; ` between hubs or assignments and ` -> ` between counties along a path. Put details between the total cost and `Paths:`. Print no diagnostic messages, timings or seeds in normal output. The example below uses Apache County as an optimal Blue hub.

```text
Hubs:
{Apache County, AZ (B) ; Fairfield County, CT (R)}
Assignments:
{Apache County, AZ (B) ; Apache County, AZ (B) ; Fairfield County, CT (R)}
Cost:
7
Paths:
{Washington County, UT -> Kane County, UT -> San Juan County, UT -> Apache County, AZ}
Cost: 3
{Hudspeth County, TX -> Otero County, NM -> Sierra County, NM -> Catron County, NM -> Apache County, AZ}
Cost: 4
{Fairfield County, CT}
Cost: 0
```

Use `Heuristic:` for method 1. The detail headings for methods 3-5 are `Actions:`, `Bags:` and `Population after generation 1:`. The handout specifies the information for these three traces but gives no literal headings. Show the actual hubs in every bag and chromosome. Do not substitute scores alone.

## 6. Implementation order and acceptance tests

Keep development tests and benchmarks separate from the single submitted module. Keep tests for each required behavior. The handout, including the printed format, takes precedence over any benchmark target.

- [x] **Port graph handling and A*.** Import silently in a fresh directory containing only `q1.py` and `adjacency.csv`, including when the caller's working directory differs. Verify the example optimum 7 and initial heuristic 7. Check one hub serves both Blue starts at cost 7 and leaves Fairfield unassigned.
- [x] **Test the shared model.** Check duplicates, same-county opposite parties, extra hubs, tied distances, input order, legal intermediate counties, a graph whose best hub is outside the starts, and a move transferring a spare hub across parties. Every assigned route starts and ends correctly, uses only real edges and has cost equal to its number of edges.
- [x] **Test CSV edge cases.** The local undirected graph has 3,234 counties in 17 components, including 10 isolated counties. Otter Tail County, MN and Watonwan County, MN occur only as second endpoints. Test both, plus Guam, GU and Honolulu County, HI as separate isolated starts. For a single Blue start in Guam and five requested hubs, verify that all five methods terminate with one hub, cost zero and no invented moves. Derive all graph data at runtime.
- [x] **Implement hill climbing.** Verify six starts, best-neighbor choice, plateau stopping and retention of earlier winners. Test a case where the final restart is worse.
- [x] **Implement annealing.** Check temperature endpoints and the probability for negative, zero and positive deltas. Use controlled draws to exercise acceptance and rejection. Assert at most 200 proposals and exactly ten real trace entries on the handout input.
- [x] **Implement beam search.** Force a round where one parent supplies all three winners. Check three states per bag, ten consecutive updates, handling of a tiny successor pool and preservation of the best prior state.
- [x] **Implement the GA.** Test parents with different party allocations, identical parents, mutation, no legal move, ten valid children per generation and exact generation-1 snapshot preservation.
- [x] **Audit all ten method/detail combinations.** Capture stdout under a fixed seed and compare the identical base output after removing the trace. Verify section order, separators, per-path lengths, total, coverage, hub count and no extra text. Make method 1 fail deliberately in a test double and confirm methods 2-5 still work independently.
- [x] **Measure quality and runtime.** Compare A* with independent enumeration of labeled hub sets on tiny graphs. Replay the [eight prior fixtures](../../../Practice_1/revised/benchmark_results.csv) and fresh mixed-party cases including 10 starts and 5 hubs. Run methods 2-5 on 20 fixed seeds per case. Record coverage, optimal-hit rate, median and worst cost gap, median and p95 runtime, and unique evaluations. Separate setup from search time. Compare cost only at equal coverage. Use absolute gaps at zero optimum. Keep a few fresh cases out of parameter tuning.
- [x] **Final review.** Recheck the assignment against captured output, prepare the annealing and GA explanations for the written answer, and perform a clean import and compile check. No local method is guaranteed to reach the global optimum.

## 7. Sources and limits

- [Practice 2 handout](../../ex%202.pdf), pp. 1-4, governs the public interface, algorithm settings, output and written requirements. See [the actual dataset](../../adjacency.csv) for county names and connectivity.
- Local course folder, `Lectures/Search 2.pdf`, pp. 1-4, covers steepest hill climbing, the annealing acceptance rule and genetic reproduction. The lecture maximizes value. Using value equal to negative travel cost gives the minimization rule above.
- [Russell and Norvig, Local search algorithms, slides 6-12](https://aima.cs.berkeley.edu/slides-pdf/chapter04b.pdf) supports the pooled beam update and the other local search procedures.
- The local course textbook, Russell and Norvig, *Artificial Intelligence: A Modern Approach*, 3rd ed., section 4.1.3, pp. 125-126, explains the beam update. The [lecture review](Q1_REVIEW.md) identifies which details we chose for the county problem.
- An earlier draft considered tournament selection and a union-based crossover. The implementation follows the lecture's fitness-based selection and single-point crossover.
