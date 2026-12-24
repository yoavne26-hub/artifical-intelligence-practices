"""Reproduce the temperature and mutation comparisons in the written answers."""

import csv
import random
import sys
from pathlib import Path

import q1

PRACTICES = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PRACTICES))
from Practice_1.revised.benchmark import make_cases

REFERENCE = PRACTICES / "Practice_1" / "revised" / "benchmark_results.csv"
SEEDS = range(20)
SETTINGS = (
    ("T = 2", q1.anneal, 2.0),
    ("T = 10", q1.anneal, 10.0),
    ("GA 0%", q1.genetic, 0.0),
    ("GA 15%", q1.genetic, 0.15),
    ("GA 30%", q1.genetic, 0.30),
)


def main():
    with REFERENCE.open(encoding="utf-8", newline="") as source:
        reference = {row["case"]: (int(row["served"]), int(row["optimum"]))
                     for row in csv.DictReader(source)}
    cases = list(make_cases())
    graph = q1.load_county_graph()
    hits = [0] * len(SETTINGS)
    print("Case", "Optimum", *(name for name, _, _ in SETTINGS), sep="\t")
    for name, locations, k in cases:
        target = reference[name]
        problem = q1.Problem(graph, locations, k)
        row = []
        for index, (_, solve, parameter) in enumerate(SETTINGS):
            optimal = 0
            for seed in SEEDS:
                placement, _ = solve(problem, random.Random(seed), parameter)
                served = len(locations) - problem.assignments(placement).count(None)
                optimal += (served, problem.cost(placement)) == target
            row.append(optimal)
            hits[index] += optimal
        print(name, target[1], *row, sep="\t")
    print("Optimal runs", "", *(f"{count}/{len(SEEDS) * len(cases)}" for count in hits),
          sep="\t")


if __name__ == "__main__":
    main()
