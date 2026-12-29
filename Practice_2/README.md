# Practice 2 - Local search and constraint satisfaction

How much difference can one hub make? In the handout example, moving the Blue hub from McKinley County, NM to Apache County, AZ reduces the total travel cost from nine county changes to seven. The two Blue locations are seven moves apart, so no shared hub can do better.

## Assignment files

The [hub_search](hub_search) folder contains just the two files requested in the [handout](ex%202.pdf).

| File | Contents |
| --- | --- |
| [q1.py](hub_search/q1.py) | Standalone Python implementation of all five search methods |
| [answers.pdf](hub_search/answers.pdf) | Hebrew answers for all three questions, including the four-queens graph and the AC-3 analysis |

The [editable source](docs/answers.typ), [county data](adjacency.csv) and [verification scripts](tests) stay outside that folder.

## Explore Hub Search Lab

[Download Hub_Search_Lab.html](https://github.com/yoavne26-hub/artifical-intelligence-practices/raw/refs/heads/main/Practice_2/search_visualizer/Hub_Search_Lab.html) and open the saved file in Chrome or another browser. If you already have the repository, open the [local copy](search_visualizer/Hub_Search_Lab.html). The map, graph, font and search code are bundled into one file that works offline.

Start with **Nationwide mix** and **Simulated annealing**. These are the same ten counties and four hub slots used in Practice 1. At seed 42, the initial placement costs 113 moves. Press the right arrow once. Moving the Blue hub from San Diego to Denver would add 10 moves, so the search rejects the proposal.

![The amber arrow marks the rejected move from San Diego to Denver. Solid lines show the routes that remain in use.](search_visualizer/nationwide-proposal.png)

Select **Next accepted move** to see the cost fall to 83. **Jump to result** shows the final cost of 72. Press Space to play or pause, use the arrow keys to step, or drag across the cost chart. The diamonds are hubs. Select **Routes** and expand a start to see every county along its path.

To see the methods finish at different costs, select **Four hubs, two parties** and open **Compare methods**. At seed 342601, hill climbing and the genetic algorithm reach the exact minimum of 83. Simulated annealing and local beam search finish at 84. Select any result to see its hubs.

| Method | What to look for |
| --- | --- |
| Hill climbing | Follow five restarts, then select a climb's final cost to inspect its placement. |
| Simulated annealing | Follow the temperature, acceptance probability and cost change. Green arrows mark accepted moves and amber arrows mark rejected ones. |
| Local beam search | Select any of the three beam costs to see the corresponding placement. |
| Genetic algorithm | Select an individual to see its hubs, its parents' costs and whether it mutated. |

Edit up to ten starting counties and five hubs. Click **B** or **R** to switch parties, then select **Run search**. **Randomize** can replace the list or add counties to it. The seed controls the searches for a fixed list. **One hub, two parties** demonstrates partial coverage.

The offline lab uses a JavaScript version of the four local searches and computes the exact minimum at maximum coverage by enumerating compatible partitions. The [map sources](search_visualizer/SOURCES.md) affect display only. All 3,234 graph locations are searchable. For the 15 locations without map coordinates, use **Routes**.

To rebuild the portable file after editing the source or county graph, run `python3 -B search_visualizer/build.py`. To check the bundle and compare the searches with `q1.py`, run `python3 -B search_visualizer/verify.py` with Node.js installed.

## Run the example

From this folder, run `python3 -B -i hub_search/q1.py` and enter the following in the Python prompt. The solver uses the standard library and looks for `adjacency.csv` beside the module, in the working directory, or in the parent folder of the module.

```python
locations = [
    ("Washington County, UT", "Blue"),
    ("Hudspeth County, TX", "Blue"),
    ("Fairfield County, CT", "Red"),
]
find_hub(locations, 2, 2, True)
```

The third argument chooses the search method. Set the fourth argument to `False` for the hubs, assignments, total cost and shortest paths alone. The solver sets no seed. The method numbers follow the [December 27 clarification](https://moodle.bgu.ac.il/moodle/mod/forum/discuss.php?d=910176#p1348592).

| Method | Search | Additional output when details are enabled |
| --- | --- | --- |
| 1 | A* from Practice 1 | Initial heuristic value |
| 2 | Simulated annealing, up to 200 proposals | `Actions:` with up to ten proposals, cost changes and probabilities |
| 3 | Local beam search with three states | `Beam:` with the three placements after each of the first ten rounds, or until the search stops |
| 4 | Genetic algorithm with ten individuals | `Population:` with the ten children after selection, crossover and mutation |
| 5 | Hill climbing with five restarts | No additional output |

Each input is assigned to its nearest reachable hub of the same party. If full coverage is impossible, the solver first maximizes the number served. In the example, changing the budget to one hub serves both Blue locations and leaves only Fairfield unassigned.

An unassigned start prints `No hub assigned` in both the assignments and paths, with no separate path cost. If no relocation is possible, annealing and beam search print only their detail heading before the paths. Beam search returns the cheapest member of the final beam. Hill climbing returns the best of six climbs. See the [staff instructions](https://moodle.bgu.ac.il/moodle/mod/forum/discuss.php?d=910089#p1348493).

## Simulated annealing

Each proposal moves one hub. I first consider campaign locations and counties that minimize travel for a group. If there are no such moves, I try adjacent counties. I draw one of the available placements uniformly at random. Hill climbing, beam search and genetic mutation still include adjacent counties at every step.

The temperature follows `T(t) = 0.01^((t - 1) / 199)` for steps 1 through 200. A move that adds one county change has a 36.79% chance of acceptance at step 1 and about a 0.0051% chance at step 100. The search returns its current placement after the last proposal.

## Reproduce the experiments

Run these commands from this directory. Only experiments, tests and visualizer replays use fixed seeds. The counts of exact optima below measure performance in the experiments. The staff evaluates legal solutions, formatting, algorithm behavior and improvement over the initial state.

```sh
python3 -B -m unittest -q
python3 -B tests/grade_q1.py --suite both --trials 20
python3 -B tests/compare_settings.py
python3 -B tests/compare_settings.py --validation
```

[test_q1.py](tests/test_q1.py) checks the public interface, routes, search behavior and edge cases. It also compares A* against an exhaustive enumeration of labeled hub placements on 100 small graphs.

[grade_q1.py](tests/grade_q1.py) checks coverage, costs, assignments, paths and detailed output on 12 practice cases and 12 fresh cases. With 20 trials it makes 1,944 calls, one A* run and 20 runs of each local method per case. It reports optimality separately from output validity.

The [initialization study](research/INITIALIZATION.md) compares four ways of placing the first hubs. The [archived notes](docs/archive) record earlier experiments and use the original method numbers. The table above gives the current mapping.

[compare_settings.py](tests/compare_settings.py) first uses eight [Practice 1 cases](../Practice_1/revised/benchmark.py) and their [reference optima](../Practice_1/revised/benchmark_results.csv). Each setting uses seeds 0 through 19 on every layout. A run counts as optimal if it matches both the maximum coverage and the minimum cost at that coverage. Keep both practice folders in place to run the experiments. The solver itself runs independently.

| Method | Setting | Optimal runs |
| --- | --- | ---: |
| Simulated annealing | Always include adjacent sites, cool from 2 to 0.1 | 152/160 |
| Simulated annealing | Adjacent sites as a fallback, cool from 2 to 0.1 | 158/160 |
| Simulated annealing | Adjacent sites as a fallback, cool from 1 to 0.01 | 160/160 |
| Genetic algorithm | No mutation | 57/160 |
| Genetic algorithm | 15% mutation | 160/160 |
| Genetic algorithm | 30% mutation | 160/160 |

The `--validation` run also computes the exact optima for 36 additional layouts by enumerating compatible partitions. Each has 8 to 10 requests and 2 to 5 hubs. The genetic algorithm with 15% mutation reached the optimum in **237/240** runs on 12 layouts. Four used only Blue locations, four had two Red locations and the rest Blue, and four combined a cluster with two outliers.

I compared the original and final annealing settings on 24 separate layouts after choosing the settings. Each comparison used the same starting placement and random seed for both versions.

| Layouts | Original optimal runs | Final optimal runs |
| --- | ---: | ---: |
| Eight nationwide, one party | 82/160 | 122/160 |
| Eight nationwide, both parties | 124/160 | 151/160 |
| Eight clusters with two outliers each | 129/160 | 160/160 |
| **Total** | **335/480** | **433/480** |

Nationwide single-party layouts accounted for 38 of the 47 remaining misses. These results depend on the layouts and seeds. The layout seeds were 432812 for the genetic algorithm and 814267 for annealing. Each cluster lies within three moves of a random center and each outlier is at least 15 moves from it. Trial seeds are `base + 1000 * layout + j`, with one-based layout numbers and `j` from 0 through 19. The bases are 900000 and 1900000, respectively.

## Rebuild the answers

The Hebrew document follows the layout and writing style of Practice 1. The graph and board are drawn in the source. With Typst and the document fonts installed, run `typst compile docs/answers.typ hub_search/answers.pdf`. The checked PDF used Typst 0.15.1, Arial and Apple Symbols.
