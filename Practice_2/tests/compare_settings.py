"""Repeat the temperature, neighborhood and mutation comparisons in answers.pdf."""

import argparse
import csv
from functools import partial
from pathlib import Path
import random
import sys

PRACTICES = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PRACTICES))
sys.path.insert(0, str(PRACTICES / 'Practice_1' / 'revised'))
from Practice_2.hub_search import q1
from Practice_1.revised.benchmark import exhaustive_partitions, make_cases

REFERENCE = PRACTICES / "Practice_1" / "revised" / "benchmark_results.csv"
INITIAL = ("SA original", partial(q1.anneal, start_temperature=2, end_temperature=0.1,
                                  include_adjacent=True))
FOCUSED = ("SA fallback", partial(q1.anneal, start_temperature=2, end_temperature=0.1))
FINAL = ("SA final", q1.anneal)
GENETIC = ("GA 15%", q1.genetic)
SETTINGS = (INITIAL, FOCUSED, FINAL,
            ("GA 0%", partial(q1.genetic, mutation_rate=0)), GENETIC,
            ("GA 30%", partial(q1.genetic, mutation_rate=0.3)))


def additional_cases(graph, seed, per_group, two_red=False):
    """Sample three groups of layouts on the mainland, preserving the input order."""
    rng = random.Random(seed)
    mainland = sorted(q1.shortest_paths(graph, "Washington County, UT")[0])
    for i in range(3 * per_group):
        n, k = 8 + i % 3, 2 + i % 4
        group = i // per_group
        if group == 2:
            # Measure both radii from the same randomly chosen center.
            while True:
                distances, _ = q1.shortest_paths(graph, rng.choice(mainland))
                near = sorted(v for v, d in distances.items() if d <= 3)
                far = sorted(v for v, d in distances.items() if d >= 15)
                if len(near) >= n - 2 and len(far) >= 2:
                    break
            sites = rng.sample(near, n - 2) + rng.sample(far, 2)
        else:
            sites = rng.sample(mainland, n)

        blue = n // 2
        if group == 0:
            blue = n
        elif group == 1 and two_red:
            blue = n - 2
        colors = ["Blue"] * blue + ["Red"] * (n - blue)
        rng.shuffle(colors)
        yield f"Layout {i + 1}", list(zip(sites, colors)), k


def compare(graph, cases, settings, seed_base=None, reference=None):
    hits = [0] * len(settings)
    trials = 0
    print("Case", "Optimum", *(name for name, _ in settings), sep="\t")
    for i, (name, locations, k) in enumerate(cases, 1):
        problem = q1.Problem(graph, locations, k)
        if reference is None:
            target, _ = exhaustive_partitions(locations, k, problem.distances)
        else:
            target = reference[name]
        first_seed = 0 if seed_base is None else seed_base + 1000 * i
        seeds = range(first_seed, first_seed + 20)
        trials += len(seeds)
        row = []
        for index, (_, solve) in enumerate(settings):
            optimal = 0
            for seed in seeds:
                placement, _ = solve(problem, random.Random(seed))
                missing = problem.assignments(placement).count(None)
                optimal += (missing, problem.cost(placement)) == target
            row.append(optimal)
            hits[index] += optimal
        print(name, target[1], *row, sep="\t", flush=True)
    print("Optimal runs", "", *(f"{count}/{trials}" for count in hits), sep="\t")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validation", action="store_true",
                        help="also calculate exact optima for the 12 GA and 24 SA layouts")
    args = parser.parse_args()
    graph = q1.load_county_graph()
    with REFERENCE.open(encoding="utf-8", newline="") as source:
        reference = {row["case"]: (int(row["locations"]) - int(row["served"]),
                                   int(row["optimum"])) for row in csv.DictReader(source)}
    compare(graph, make_cases(), SETTINGS, reference=reference)
    if args.validation:
        print("\nGenetic algorithm on 12 additional layouts")
        compare(graph, additional_cases(graph, 432812, 4, two_red=True),
                (GENETIC,), seed_base=900000)
        print("\nSimulated annealing on 24 new layouts")
        compare(graph, additional_cases(graph, 814267, 8),
                (INITIAL, FINAL), seed_base=1900000)


if __name__ == "__main__":
    main()
