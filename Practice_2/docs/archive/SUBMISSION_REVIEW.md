# Practice 2 | Submission review

> Archived December 24 notes. The December 27 staff clarifications supersede the method numbers, output format and grading assumptions below. See the [current guide](../../README.md).

**The revised submission scored 98.5/100 on the original review layouts and 97.8/100 on 24 new layouts.** These are two simulations with different inputs. The course staff's marking scheme and private tests for Practice 2 remain unknown.

I verified the December 24 revision against the local test copies, including the PDF bytes. The current files are [q1.py](../../hub_search/q1.py) and [answers.pdf](../../hub_search/answers.pdf).

## What changed

Simulated annealing first draws uniformly from placements that move a hub to a campaign location or a county minimizing a group's travel. If there are no such moves, it considers adjacent counties. Its geometric schedule now cools from 1 to 0.01. I kept the lecture's acceptance rule, 200-proposal limit, ten displayed proposals and final-state return. The other search methods keep their full move sets.

Sections 1.2 and 1.3 explain the choices and report separate results on the eight development cases and 24 additional layouts. Section 1.6 describes the 12 genetic algorithm layouts, seed count, exact comparison and mutation choices. The published comparison script now reproduces all of these results. Questions 2 and 3 are unchanged.

## Test results

I used the same 20 seeds per layout and method to compare the original and revised code. The original review layouts helped select the new settings. I then generated 24 more layouts after fixing the settings, each with 8 to 10 requests and 2 to 5 hubs. A run counts as optimal only if it serves as many requests as possible and achieves the minimum cost at that coverage.

| Method | Original on 12 layouts | Revision on the same 12 | Revision on 24 new layouts |
| --- | ---: | ---: | ---: |
| Hill climbing | 240/240 | 240/240 | 474/480 |
| Simulated annealing | 198/240 | 232/240 | 433/480 |
| Local beam | 234/240 | 234/240 | 458/480 |
| Genetic algorithm | 231/240 | 231/240 | 446/480 |
| **Total** | **903/960** | **937/960** | **1,811/1,920** |

On the 24 new layouts, the previous annealing algorithm reached 335/480 optima. The revision gave a lower cost in 117 paired runs, the same cost in 348 and a higher cost in 15. The worst extra cost dropped from 16 to 4. Single-party layouts still accounted for 38 of the 47 misses. On case 6 from the previous review, annealing improved from 4/20 optima to 12/20.

## Scoring assumptions

I held writing at the earlier 98/100 to isolate the change in code performance. All main cases passed the route, assignment, coverage and output checks. I credited 60 correctness points and multiplied the fraction of exact results by 40 for quality. Each of the four local methods gets equal weight. Writing contributes 10% and code 90%, following the previous practice. I awarded no bonus.

| Evaluation | Exact results used for quality | Code | Weighted estimate |
| --- | ---: | ---: | ---: |
| Previous version, review cases 5 to 12 | 583/640 | 96.44 | 96.6 |
| Revision, review cases 5 to 12 | 617/640 | 98.56 | 98.5 |
| Revision, all 24 new layouts | 1,811/1,920 | 97.73 | 97.8 |

The separate 24-layout calculation uses all 24 as quality cases because all are nontrivial. It gives a check on how the revision transfers to new inputs. Neither estimate predicts an official score. The isolated-county cases described below retain their prior behavior. Once no legal move exists, the program says so instead of inventing actions.

## Verification and replay

All 38 repository tests passed. I verified 7,776 calls to the public function across the local grading script, the 12-case review and the 24 new layouts. This count includes A* and output-mode checks. It is separate from the number of independent randomized trials. A clean checkout reproduced every reported comparison and rebuilt the four-page PDF byte for byte.

From Practice_2, run `python3 -B -m unittest -q` and `python3 -B compare_settings.py --validation`. The first command runs the tests. The second checks all results cited in the PDF. The [README](../../README.md) records the layout and trial seeds. The replay at the end of the original review now runs against the revised solver and uses the local grader's updated temperature check.

---

# Original review | Archived results for the first December 24 implementation

**My strict grading estimate is 96.6/100.** I would keep the algorithms as written and add a brief description of the 12 additional genetic algorithm cases in section 1.6.

Reviewed on 24 December 2026 against the initial implementation, the four-page handout, the lecture notes and the [Practice 1 feedback](../../../Practice_1/revised/GRADING_FEEDBACK.md). The course staff’s private test cases and Practice 2 grading weights were unavailable for this review. This review uses new inputs and awards no bonus.

## Grade calculation

Practice 1 awarded 57/60 for correctness after 11 of 12 tests passed. The grader gave 35.7/40 for heuristic quality, 92.7/100 for code and 96/100 for writing. The weighted result was 93.0/100.

| Component | Practice 2 estimate | How I scored it |
| --- | ---: | --- |
| Code correctness | 60/60 | All 12 main cases passed the feasibility, route and output checks in both modes. Two additional edge cases are discussed below. |
| Search quality | 36.44/40 | Tests 5 through 12 each get five points. Each method has equal weight. Only runs matching the exact optimum get credit, giving 40 × 583/640. |
| Code | 96.44/100 | Correctness plus search quality |
| Written work | 98/100 | My judgment of all four pages, with the deduction explained below |
| **Weighted total** | **96.6/100** | **0.90 × 96.4375 + 0.10 × 98 = 96.59375** |

The handout exempts A* from correctness grading and emphasizes the genetic algorithm explanation. I kept the old 90/10 and 60/40 splits for comparison and used the four required local methods for quality. A valid solution with a longer route loses quality points only. Neither the split nor this penalty rule is confirmed for Practice 2.

**Sensitivity to scoring.** Scoring quality as 40 times the mean of optimum cost divided by returned cost gives 99.7 overall. Applying the old A* threshold literally gives 40/40 for the heuristic and 99.8 overall. The new initial bounds ranged from 90.2% to 100% of the optimum on the eight scored layouts, all above the old 50% threshold. These are alternative scoring rules for the same results.

**Sensitivity to randomness.** I formed 20 mock grading runs by taking one seed per method per layout. The strict overall scores ranged from 94.2 to 98.7, with a median of 97.0. This describes seed variation on these layouts only. The earlier 98.75 estimate covered code alone on a different set of layouts, where 620 of 640 quality runs were optimal.

## What could cost points

### 1. Search quality on mixed-party layouts

Case 6 accounts for 30 of the 57 misses. All four methods served every request. The split of the four hubs between the parties mattered.

| Blue hubs | Red hubs | Best Blue cost | Best Red cost | Minimum total |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 3 | 101 | 14 | 115 |
| 2 | 2 | 57 | 26 | **83** |
| 3 | 1 | 38 | 46 | 84 |

Of the 30 misses, 25 finished with three Blue hubs. With seed 342601, annealing ended at 89 even though a legal move from that state cost 84. Beam search finished at 84. With seed 342608, the genetic algorithm found the right split but stalled at 86.

Annealing accounted for 42 of 57 misses overall. In eight of those 42 runs it visited the optimum and moved away. For example, in case 7 with seed 342714 it reached 73 after 23 proposals and returned 74 after 200. Returning the final state follows slide 2 of *Search 2* and the PDF. Saving the best state would change that behavior and would still leave 34 misses. None of the nine genetic algorithm misses had an optimal individual in an earlier generation.

### 2. An output checker could assume ten steps always exist

With two Blue requests in Maui County and Kalawao County, Hawaii, and two hubs, both available sites are occupied. Both routes cost zero. No legal relocation exists. In detailed mode, methods 3 and 4 print `No legal moves remaining.` and no numbered steps. My checker required ten entries and rejected both traces in this extra test. The handout gives no exception for this situation. Keep the honest early stop and document it if revising the PDF.

A separate count ambiguity arises with just one Blue request in Guam and two hubs. All five methods return one hub because the code caps the number at the available reachable county and party pairs. A grader requiring exactly two hubs even when the second cannot serve anyone might object. Neither extra probe was counted among the 12 scored layouts.

### 3. The written evidence needs a little more context

I reproduced all six results in the PDF. Section 1.6 reports 237/240 without describing those 12 layouts. The public comparison script covers the eight development layouts. The local assessment script contains the separate layout generator. A grader receiving only the two required files cannot tell what changed between the experiments.

This wording would give the reader the missing context.

> I then tested 12 new layouts with 8 to 10 locations and 2 to 5 hubs. Four used only Blue locations, four had two Red locations and the rest Blue, and four combined a local cluster with two distant locations. With 20 seeds per layout, the genetic algorithm matched the exhaustive optimum in 237 of 240 runs.

## Code results

I tested an isolated copy of `q1.py` and `answers.pdf` with the course CSV in the caller's directory. I checked the function signature, quiet import, unchanged input, distinct hubs, assignment order, party compatibility, coverage, each path edge, shortest distances, cost sums and method-specific details. The reference solver used a separate graph traversal and enumerated compatible partitions, including the option to leave inputs unserved. It maximized served requests first and minimized travel second.

All 36 repository tests passed. The 12 new layouts produced 960 seeded local searches and 12 A* runs. I ran each once in ordinary mode and once with details using the same seed, for **1,944 calls**. Removing the trace left identical output in every pair. The median call took 45 ms and the slowest took 227 ms, including graph loading. Timings are local.

| Method | Optimal on all 12 | Optimal on cases 5 to 12 | Largest extra cost | Behavior checked |
| --- | ---: | ---: | ---: | --- |
| Hill climbing | 240/240 | 160/160 | 0 | One start plus five restarts, no added output |
| Simulated annealing | 198/240 | 118/160 | 6 | At most 200 proposals, first ten moves and probabilities |
| Local beam | 234/240 | 154/160 | 1 | Three states selected from pooled successors, ten bags |
| Genetic algorithm | 231/240 | 151/160 | 3 | Ten children and the actual first generation |
| **Local total** | **903/960** | **583/640** | **6** | **37 of the 57 misses cost just one extra move** |
| A* | 12/12 | 8/8 | 0 | Initial heuristic printed and bounded by the optimum |

### The 12 new tests

Each local search column counts exact optima out of 20 seeds. The optimum is the total cost for the maximum possible coverage. The column h gives the printed initial A* bound.

| Case | Hubs | Served | Optimum | h | Hill | Annealing | Beam | Genetic |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1. Same site, different parties | 2 | 3/3 | 0 | 0 | 20 | 20 | 20 | 20 |
| 2. Five hubs for three inputs | 5 | 3/3 | 0 | 0 | 20 | 20 | 20 | 20 |
| 3. One hub, unequal parties | 1 | 3/5 | 2 | 2 | 20 | 20 | 20 | 20 |
| 4. Alaska, Hawaii and mainland | 4 | 6/6 | 4 | 4 | 20 | 20 | 20 | 20 |
| 5. Compact region | 2 | 8/8 | 12 | 12 | 20 | 20 | 20 | 20 |
| 6. Two parties nationwide | 4 | 10/10 | 83 | 79 | 20 | 4 | 14 | 12 |
| 7. Ten sites, one party | 3 | 10/10 | 73 | 72 | 20 | 17 | 20 | 20 |
| 8. Cluster with two outliers | 5 | 10/10 | 7 | 7 | 20 | 16 | 20 | 20 |
| 9. Two coasts, shared budget | 3 | 10/10 | 126 | 122 | 20 | 19 | 20 | 20 |
| 10. Two parties, no spare hub | 2 | 10/10 | 133 | 120 | 20 | 19 | 20 | 20 |
| 11. Repeated demand | 5 | 10/10 | 17 | 17 | 20 | 9 | 20 | 19 |
| 12. Three clusters | 4 | 9/9 | 57 | 56 | 20 | 14 | 20 | 20 |

**Practice 1 regression.** With only one hub in case 3, all 80 local runs and A* served all three Blue requests for a total cost of two. Only the two Red requests were unassigned. This addresses the earlier failure where the program served nobody.

## Written answers

The four pages are legible and all three questions are present. The point allocation below is my review judgment. I gave the genetic algorithm the highest weight because the handout explicitly calls its justification a key part of the grade.

| Section | Score | Review |
| --- | ---: | --- |
| Q1, cost and simulated annealing | 25/25 | BFS and nearest compatible assignment are justified. The 199 cooling intervals give the stated endpoints. For a one-step increase I verified 60.65%, 10.87% and 0.00454% acceptance at steps 1, 100 and 200. Starting at 2 reached the optimum in 152/160 runs versus 147/160 at 10. |
| Q1, genetic algorithm | 33/35 | Representation, fitness, reserved genes, duplicate repair, selection, mutation and stopping match the code. The two parents cost 8 and 9. Their child reaches the proven lower bound of 7. Mutation rates of 0%, 15% and 30% reproduced 57, 160 and 160 optima out of 160. The two-point deduction concerns the missing context for the separate 237/240 result. |
| Q2, four queens | 20/20 | The graph visibly contains all six edges of K4. Exhaustive enumeration of 256 assignments gave exactly (2, 4, 1, 3) and (3, 1, 4, 2). The diagram matches the first. |
| Q3, AC-3 | 20/20 | The proof follows slide 3 of *CSP*. There are 2c directed arcs, each processed at most 1 + d times at O(d²) cost. The O(cd³) bound, queue overhead, dense and chain examples are correct. Fixing X2 = 4 leaves X1 in {1, 2} after the illustrated revision. |

The selection and stopping rules for hill climbing, annealing and the genetic algorithm follow slides 1 to 3 of *Search 2*, with limits chosen for the assignment. Distance-weighted starting positions, median moves, party-preserving crossover and the 15% mutation rate are choices made for this problem. The beam search follows the handout and section 4.1.3 of *Artificial Intelligence: A Modern Approach*, third edition.

## Reproducing the review locally

The run used Python 3.15.2. From the local Practice_2 folder, run `python3 -B -m unittest -q` for the repository tests and `python3 -B compare_settings.py` for the five parameter comparisons. The local command `python3 -B grade_q1.py --suite fresh --trials 20` includes the separate genetic algorithm check in the PDF. That suite is different from the 12 new cases above.

<details>
<summary>Exact inputs and Python replay for the 12 new cases</summary>

Run the following from the local Practice_2 directory, where the private assessment helper `grade_q1.py` and the course CSV are available. Each output row gives the case number, optimum cost and exact hits for methods 1 through 5 in order. The fixture list preserves the input order and repeated requests. The code uses a separate reference solver and checks both output modes.

```python
import grade_q1 as grader

cases = [
    (2, "BRB", [
        "Boulder County, CO", "Boulder County, CO", "Boulder County, CO",
    ]),
    (5, "BRB", [
        "Boulder County, CO", "Denver County, CO", "Adams County, CO",
    ]),
    (1, "RBBRB", [
        "Boulder County, CO", "Denver County, CO", "Adams County, CO",
        "Arapahoe County, CO", "Broomfield County, CO",
    ]),
    (4, "RBBRRB", [
        "Hawaii County, HI", "Denali Borough, AK", "Anchorage Municipality, AK",
        "Boulder County, CO", "Denver County, CO", "Adams County, CO",
    ]),
    (2, "BBBBBBBB", [
        "Worcester County, MA", "Cheshire County, NH", "Franklin County, ME",
        "Piscataquis County, ME", "Orange County, VT", "Kennebec County, ME",
        "Oxford County, ME", "Orleans County, VT",
    ]),
    (4, "BBRBBRRBBR", [
        "Pope County, MN", "King County, WA", "Foster County, ND",
        "Cross County, AR", "Mason County, KY", "Cooper County, MO",
        "Bannock County, ID", "Pennington County, SD", "Sanilac County, MI",
        "Gray County, TX",
    ]),
    (3, "RRRRRRRRRR", [
        "Anoka County, MN", "Grant County, WA", "Marshall County, MN",
        "Martin County, MN", "Delaware County, NY", "Texas County, MO",
        "Van Buren County, MI", "Goliad County, TX", "Franklin County, PA",
        "Hinsdale County, CO",
    ]),
    (5, "BBBBBBBBBB", [
        "Jackson County, CO", "Garfield County, CO", "Platte County, WY",
        "Morgan County, CO", "Kimball County, NE", "Boulder County, CO",
        "Weld County, CO", "Banner County, NE", "Hernando County, FL",
        "Brevard County, FL",
    ]),
    (3, "BRBBRBRRRB", [
        "Clatsop County, OR", "Thurston County, WA", "Chelan County, WA",
        "Wahkiakum County, WA", "Wheeler County, OR", "Rockland County, NY",
        "Schoharie County, NY", "Philadelphia County, PA", "Washington County, NY",
        "Hampden County, MA",
    ]),
    (2, "RRRBBBBRRB", [
        "Carter County, OK", "Calcasieu Parish, LA", "Otero County, NM",
        "Uinta County, WY", "Caddo Parish, LA", "Ste. Genevieve County, MO",
        "Taylor County, FL", "Hale County, TX", "Lake County, TN",
        "Judith Basin County, MT",
    ]),
    (5, "BBBBBBBBBB", [
        "McCracken County, KY", "Jefferson County, NE", "Teton County, MT",
        "Tate County, MS", "Madison Parish, LA", "Polk County, TN",
        "Boulder County, CO", "Denver County, CO", "Boulder County, CO",
        "Denver County, CO",
    ]),
    (4, "BBRRBBRBR", [
        "LaSalle County, IL", "Winnebago County, IL", "Lake County, IL",
        "Marshall County, OK", "Wood County, TX", "Bosque County, TX",
        "White County, GA", "Murray County, GA", "Meriwether County, GA",
    ]),
]
graph = grader.read_graph()
for i, (k, parties, counties) in enumerate(cases, start=1):
    ref = grader.Oracle(graph, counties, parties, k)
    hits = []
    for method in range(1, 6):
        exact = 0
        for j in range(1 if method == 1 else 20):
            seed = 342000 + 100*i + j
            plain = grader.trial(ref, method, seed, False)
            detail = grader.trial(ref, method, seed, True)
            assert plain['cost'] == detail['cost']
            exact += plain['cost'] == ref.opt
        hits.append(exact)
    print(i, ref.opt, hits)
```

</details>
