# Practice 2 - Q1 results and lecture review

> Archived December 24 notes. The December 27 staff clarifications supersede the method numbers, output format and grading assumptions below. See the [current guide](../../README.md).

**Archived baseline for the first December 24 implementation.** See the [updated submission review](SUBMISSION_REVIEW.md) for the current annealing schedule, the new test results and the revised estimates.

The implementation is in [q1.py](../../hub_search/q1.py). It only needs the supplied [adjacency.csv](../../adjacency.csv) and the Python standard library. The tests, grading script and notes stay outside the submission. The [handout](../../ex%202.pdf) also asks for the annealing and genetic algorithm explanations in `answers.pdf`. The current [answers.pdf](../../hub_search/answers.pdf) is in Hebrew.

## How close are we to full credit?

**98.75/100 in the stricter local scoring model.** This estimates code performance under assumptions borrowed from [Practice 1 feedback](../../../Practice_1/revised/GRADING_FEEDBACK.md). The official Practice 2 rubric and private inputs are unavailable. The estimate excludes the written answers and any bonus.

Practice 1 used 12 correctness tests and scored heuristic quality on tests 5 through 12. It awarded 60 points for correctness and 40 for quality. Practice 2 exempts A* from correctness grading and explicitly values the written GA explanation. For our simulation, I gave all 60 correctness points only after every check on the printed output, routes and maximum possible coverage passed. I used the last 8 cases to measure the quality of the four local searches, equally weighted.

| Assumed rule for the 40 quality points | Calculation on the 8 quality cases | Code score |
| --- | --- | ---: |
| Credit only for a global optimum | 60 + 40 × 620 / 640 | 98.75 |
| Credit proportional to solution quality | 60 + 40 × mean(optimal cost / returned cost) | 99.96 |

To estimate the effect of randomness, I formed 20 mock grading runs. Each used one trial per method and case. Under the first rule, scores ranged from 96.25 to 100, with a median of 98.75. Seven runs earned 100. These runs reuse the same maps, so that range only shows seed sensitivity.

## What actually passed

- All 36 tests in [test_q1.py](../../tests/test_q1.py) passed, including standalone import, both output settings for all five methods, and 100 tiny graphs checked by enumerating labeled hub sets. The 10 tests in the revised Practice 1 folder passed separately.
- [grade_q1.py](../../tests/grade_q1.py) made 1,944 calls to the public function. It independently loaded the graph, calculated distances, and enumerated compatible partitions, including the option to leave a request unserved. It checked every assignment, color, path endpoint, adjacency, path length, total cost and requested trace. All calls passed these checks.
- A* matched the independent optimum on all 24 layouts. Methods 2-5 run independently of A*. A test makes A* raise an exception if any local method calls it.
- **1,867 of 1,920 local searches reached the global optimum** (97.24%). Each method ran on 12 Practice 1-style layouts and 12 fresh layouts, with 20 seeds per layout. The first set reuses eight [Practice 1 benchmarks](../../../Practice_1/revised/benchmark_results.csv) and adds four cases. The second set includes dispersed, uneven party splits and regional groups with outliers. Each fresh layout uses 8 to 10 inputs and 2 to 5 hubs.

| Method | Practice-style optimal | Fresh optimal | Worst extra steps, practice / fresh | Median time in ms, practice / fresh | 95th percentile in ms, practice / fresh |
| --- | ---: | ---: | ---: | ---: | ---: |
| Hill climbing | 240/240 | 240/240 | 0 / 0 | 29.79 / 46.90 | 110.28 / 124.81 |
| Simulated annealing | 222/240 | 210/240 | 2 / 8 | 32.94 / 47.95 | 87.42 / 97.79 |
| Local beam | 240/240 | 240/240 | 0 / 0 | 30.25 / 42.87 | 81.74 / 88.91 |
| Genetic algorithm | 238/240 | 237/240 | 1 / 7 | 31.28 / 46.51 | 123.28 / 120.90 |
| **All four** | **940/960** | **927/960** | **2 / 8** | **30.96 / 46.17** | **94.27 / 111.96** |

Times include CSV loading, BFS, search and printing into a buffer. The slowest call took 181 ms locally. Hardware, Python version and random draws affect timings. A separate replay of the first seed per case measured median setup at 24.56 ms on the practice set and 25.94 ms on fresh layouts. The table below separates search from setup for that replay. Distinct placements count entries in the cost cache within each call.

| Method | Median search time in ms, practice / fresh | Median distinct placements scored, practice / fresh |
| --- | ---: | ---: |
| Hill climbing | 3.97 / 22.53 | 194 / 337.5 |
| Simulated annealing | 8.23 / 30.75 | 130.5 / 177.5 |
| Local beam | 4.81 / 17.42 | 139 / 265 |
| Genetic algorithm | 8.44 / 27.96 | 139.5 / 419.5 |

### Twelve practice-style cases

Each method column counts optimal results out of 20. The optimum is the minimum total distance after maximizing how many requests can be served.

| Case | Hubs | Served | Optimum | Hill | Annealing | Beam | GA |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1. Handout | 2 | 3/3 | 7 | 20 | 20 | 20 | 20 |
| 2. Duplicates, opposite parties at one county | 3 | 4/4 | 0 | 20 | 20 | 20 | 20 |
| 3. Fewer hubs than parties | 1 | 2/3 | 7 | 20 | 20 | 20 | 20 |
| 4. Disconnected islands and mainland | 3 | 4/4 | 7 | 20 | 20 | 20 | 20 |
| 5. Southwest, Blue | 3 | 8/8 | 5 | 20 | 18 | 20 | 20 |
| 6. Nationwide, Blue | 3 | 8/8 | 72 | 20 | 19 | 20 | 20 |
| 7. Nationwide, mixed | 3 | 8/8 | 72 | 20 | 19 | 20 | 20 |
| 8. Nationwide, Blue | 3 | 10/10 | 93 | 20 | 13 | 20 | 18 |
| 9. Nationwide, mixed | 4 | 10/10 | 72 | 20 | 13 | 20 | 20 |
| 10. Nationwide, mixed, tight budget | 2 | 10/10 | 137 | 20 | 20 | 20 | 20 |
| 11. Dispersed, Red | 1 | 7/7 | 122 | 20 | 20 | 20 | 20 |
| 12. Mixed with five hubs | 5 | 10/10 | 7 | 20 | 20 | 20 | 20 |

**Case 3 addresses the previous grading failure.** The two Blue inputs share a reachable hub at total cost 7. Only Fairfield, the Red input, gets `No hub assigned`. All 80 local runs and A* handled it correctly. With two hubs, the same input serves everybody at cost 7. The handout's example cost of 9 illustrates a valid placement.

**Where quality was lost.** Annealing missed the optimum in 48 runs and the GA in 5. On fresh layout 3 the optimum is 64. With seed 903013, annealing finished at 72 and the cheapest next move cost 71. With seed 903007, the GA started with a best cost of 75, improved to 71 and then stalled. A valid local result can still be suboptimal. The solver never replaces it with the exact solution.

## Lecture audit

| Part | Course source | Behavior checked in the code |
| --- | --- | --- |
| States, moves and paths | `Lectures/Search.pdf`, pp. 6, 15 and 21 | One county change costs one. BFS uses a FIFO queue and predecessor links for each distinct starting county. |
| A* | `Lectures/Search.pdf`, pp. 22-23, 26 and 29 | Priority is g + h. The heuristic lower-bounds remaining travel. The detailed output uses the initial bound, following Practice 1 feedback. |
| Hill climbing | `Lectures/Search 2.pdf`, p. 1 and handout p. 3 | Pick the best strictly improving neighbor. Stop on ties. One initial climb and five restarts give six independent starts. Keep the best climb. |
| Simulated annealing | `Lectures/Search 2.pdf`, p. 2 and handout p. 3 | Draw a random successor, compare it to the current state and return the final current state. Stop by proposal 200. Show the first ten proposals, including rejections. |
| Local beam search | Handout pp. 3-4 and Russell & Norvig, *Artificial Intelligence: A Modern Approach*, 3rd ed., section 4.1.3, printed pp. 125-126 | Pool successors from all three states. Keep the best three distinct placements where possible. Display the bags after rounds 1-10. The uploaded search slides have no dedicated beam pseudocode. |
| Genetic algorithm | `Lectures/Search 2.pdf`, pp. 3-4 and handout pp. 3-4 | Select two parents according to fitness, use one cut and occasional mutation, replace all ten individuals, and return the best in the final population. Detailed output freezes the first ten children. |

### Choices we made for this problem

- **Coverage.** One hub can serve all inputs of one party in one connected component. If hubs are scarce, cover the largest groups first. Resolve equal sizes using one-hub travel cost and then input order. An unserved path has infinite cost. The total sums only served paths. Distinct parties may use separate hubs in the same county. If the graph has fewer eligible labeled sites than requested, use all eligible sites.
- **Starts and moves.** Each group gets one random campaign site. Additional sites are sampled in proportion to the distance to a compatible hub for hill climbing, and the squared distance for the other local methods. This is an [experimentally motivated choice](../../research/INITIALIZATION.md) beyond the slides. Only the starting distribution uses these weights. Travel always uses ordinary edge counts. A move relocates one hub to an adjacent county, a campaign site or a county minimizing distance for its assigned group. A spare hub may also consider one additional compatible input when calculating that county.
- **A* bound.** For a group of size m greater than one, the best single-hub cost is at least the number of distinct sites minus one, the sum of all pair distances divided by m - 1 rounded up, and the largest sum of distances between disjoint pairs. The triangle inequality justifies the last two bounds. Use their maximum and minimize the sum over allowed partitions. For any first group, this relaxed optimum cannot exceed its true cost plus the remaining relaxed optimum. This gives consistency. Cached group costs and a feasible upper bound prune work.
- **Stopping.** Beam search retains the best placement seen and stops by 50 rounds or after 10 consecutive rounds without improvement. A small successor pool can repeat actual placements. If no legal action exists, annealing and beam search say so in detailed output. Fabricating ten moves would misrepresent an isolated county.

## Notes behind the Q1 written answers

### Temperature schedule

I use the negative of total travel cost as the value of a placement. At step t from 1 to 200, I use `T(t) = 2 × (0.1 / 2)^((t - 1) / 199)`. I select one legal neighbor uniformly at random. If its cost is lower or unchanged, I accept it. If it adds d county changes, I accept it with probability `exp(-d / T(t))`. A move that adds one change has a 60.65% chance at the first step and about a 0.00454% chance at the last step. Early moves can escape a local minimum. Late moves rarely give up a shorter route.

I compared starting temperatures 2 and 10 on the same eight development layouts with seeds 0 through 19. Both schedules ended at 0.1 after 200 proposals. Starting at 2 reached the optimum 152 out of 160 times, compared with 147 out of 160 at 10. This small comparison favored 2. It does not establish a universally best temperature.

### Genetic representation, selection, crossover and mutation

I represent an individual as a fixed number of distinct county and party pairs. I assign each input to the closest reachable hub of the same party. Each individual preserves coverage, so I compare total travel costs directly. Given cost C and the current population minimum B, the fitness weight is `1 / (1 + C - B)^2`. A solution one step worse has a quarter of the best individual's weight. The formula works when the best cost is zero and gives every individual a chance to reproduce.

I select two parents with replacement using those weights. I put one gene for each required party and connected component in matching positions in both parents, then place the extra genes after these positions. A random split takes a prefix from one parent and the remaining genes from the other. This preserves at least one hub for every required group. If two identical hubs appear, I fill the vacant slot with a different unused hub from the parents.

For example, take Apache (Blue) and New Haven (Red) from one placement costing 8, and McKinley (Blue) and Fairfield (Red) from a second placement costing 9. Cutting between the parties can combine Apache with Fairfield at cost 7. The child inherits the better Blue site from the first parent and the better Red site from the second.

Each child has a 15% chance to mutate. A mutation moves one hub to a legal alternative, including counties absent from both parents. I apply the same fitness formula across the alternatives to favor shorter trips while keeping less favorable moves possible. I replace all ten individuals with ten children. I stop at zero cost, after 30 generations without a new best, or after 60 generations, whichever comes first. I return the best member of the last generation.

## Reproduce the checks

Run from the Practice 2 directory with Python 3. The recorded run used Python 3.15.2.

```sh
python3 -B -m unittest -q
python3 -B grade_q1.py --suite both --trials 20
```

Add `--json /tmp/q1-results.json` to the second command for individual costs, seeds and timings. The fresh layout generator uses seed 432812. Trial seeds equal 700000 for practice or 900000 for fresh, plus 1000 times the case number, plus the trial index from 0 to 19. Even indices use detailed output. A* runs once per layout.
