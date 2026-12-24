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

## Reproduce the experiments

Run these commands from this directory. The tests and experiments run separately from the submission module.

```sh
python3 -B -m unittest -q
python3 -B compare_settings.py
```

[test_q1.py](test_q1.py) checks the public interface, routes, search behavior and edge cases. It also compares A* against an exhaustive enumeration of labeled hub placements on 100 small graphs.

[compare_settings.py](compare_settings.py) repeats the temperature and mutation experiments in Question 1. It uses the eight [Practice 1 cases](../Practice_1/revised/benchmark.py) and their [reference optima](../Practice_1/revised/benchmark_results.csv). Keep both practice folders in place to run this comparison. The solver itself runs independently.

| Method | Setting | Optimal runs |
| --- | --- | ---: |
| Simulated annealing | Start at 2 | 152/160 |
| Simulated annealing | Start at 10 | 147/160 |
| Genetic algorithm | No mutation | 57/160 |
| Genetic algorithm | 15% mutation | 160/160 |
| Genetic algorithm | 30% mutation | 160/160 |

Each setting uses seeds 0 through 19 on every case. A run counts as optimal only if it matches both the reference coverage and travel cost. The results describe these particular cases and seeds.

## Rebuild the answers

The English document uses the same layout as Practice 1. The graph and board are drawn in the source. With Typst and the document fonts installed, run `typst compile answers.typ answers.pdf`. The checked PDF used Typst 0.15.1, Arial and Apple Symbols.
