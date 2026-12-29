# Practice 2 - Local search and constraint satisfaction

How much difference can one hub make? In the handout example, moving the Blue hub from McKinley County, NM to Apache County, AZ reduces the total travel cost from nine county changes to seven. The two Blue locations are seven moves apart, so no shared hub can do better.

## Assignment files

The course submission consists of two files.

| File | Contents |
| --- | --- |
| [q1.py](q1.py) | Standalone Python implementation of all five search methods |
| [answers.pdf](answers.pdf) | English answers for all three questions, including the four-queens graph and the AC-3 analysis |

The [editable source](answers.typ), [county data](adjacency.csv) and verification scripts are supporting files.

## Run the example

From this folder, run `python3 -i q1.py` and enter the following in the Python prompt. The solver uses the standard library and looks for `adjacency.csv` beside the module, then in the working directory.

```python
import random

locations = [
    ("Washington County, UT", "Blue"),
    ("Hudspeth County, TX", "Blue"),
    ("Fairfield County, CT", "Red"),
]
random.seed(701000)
find_hub(locations, 2, 3, True)
```

The third argument chooses the search method. Set the fourth argument to `False` for the hubs, assignments, total cost and shortest paths alone. To repeat a randomized run, reset the seed before calling the function.

| Method | Search | Additional output when details are enabled |
| --- | --- | --- |
| 1 | A* from Practice 1 | Initial heuristic value |
| 2 | Hill climbing with five restarts | No additional output |
| 3 | Simulated annealing, up to 200 proposals | First ten proposed moves, probabilities and decisions |
| 4 | Local beam search with three states | Ten consecutive sets of selected states |
| 5 | Genetic algorithm with ten individuals | All ten children after the first generation |

Each input is assigned to its nearest reachable hub of the same party. If full coverage is impossible, the solver first maximizes the number served. In the example, changing the budget to one hub serves both Blue locations and leaves only Fairfield unassigned.

The solver uses at most one hub per reachable county and party pair. If no legal relocation exists, annealing and beam search end the trace with `No legal moves remaining.`

## Simulated annealing

Each proposal moves one hub. I first consider campaign locations and counties that minimize travel for a group. If there are no such moves, I try adjacent counties. I draw one of the available placements uniformly at random. Hill climbing, beam search and genetic mutation still include adjacent counties at every step.

The temperature follows `T(t) = 0.01^((t - 1) / 199)` for steps 1 through 200. A move that adds one county change has a 36.79% chance of acceptance at step 1 and about a 0.0051% chance at step 100. The search returns its current placement after the last proposal.

## Reproduce the experiments

Run these commands from this directory. The tests and experiments run separately from the submission module.

```sh
python3 -B -m unittest -q
python3 -B compare_settings.py
python3 -B compare_settings.py --validation
```

[test_q1.py](test_q1.py) checks the public interface, routes, search behavior and edge cases. It also compares A* against an exhaustive enumeration of labeled hub placements on 100 small graphs.

[compare_settings.py](compare_settings.py) first uses eight [Practice 1 cases](../Practice_1/revised/benchmark.py) and their [reference optima](../Practice_1/revised/benchmark_results.csv). Each setting uses seeds 0 through 19 on every layout. A run counts as optimal if it matches both the maximum coverage and the minimum cost at that coverage. Keep both practice folders in place to run the experiments. The solver itself runs independently.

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

The English document uses the same layout as Practice 1. The graph and board are drawn in the source. With Typst and the document fonts installed, run `typst compile answers.typ answers.pdf`. The checked PDF used Typst 0.15.1, Arial and Apple Symbols.
