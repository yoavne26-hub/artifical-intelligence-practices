"""Compare the submitted A*, revised A*, and exhaustive partition enumeration."""
import csv
import importlib.util
from functools import lru_cache
from math import inf
from pathlib import Path
from time import perf_counter

import q1

ROOT = Path(__file__).resolve().parent


def original_module():
    spec = importlib.util.spec_from_file_location('submitted_q1', ROOT.parent / 'hub_search' / 'q1.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


original = original_module()


def exhaustive_partitions(locations, budget, maps):
    """Enumerate all group partitions, including unserved starts.

    No heuristic, state merging, or A* pruning. Count-then-cost objective.
    A group median is computed by scanning all reachable counties, cached
    because the same group occurs in many different complete partitions.
    """
    @lru_cache(maxsize=None)
    def group_cost(group):
        scores = [maps[locations[i][0]] for i in group]
        return min((sum(d[node] for d in scores) for node in scores[0]
                    if all(node in d for d in scores[1:])), default=inf)

    best = (len(locations), inf)
    checked = 0

    def enumerate_all(i, groups, unserved):
        nonlocal best, checked
        if i == len(locations):
            checked += 1
            best = min(best, (unserved, sum(group_cost(tuple(g)) for g in groups)))
            return
        county, party = locations[i]
        for group in groups:
            start, color = locations[group[0]]
            if color == party and county in maps[start]:
                group.append(i)
                enumerate_all(i + 1, groups, unserved)
                group.pop()
        if len(groups) < budget:
            groups.append([i])
            enumerate_all(i + 1, groups, unserved)
            groups.pop()
        enumerate_all(i + 1, groups, unserved + 1)

    enumerate_all(0, [], 0)
    return best, checked


def timed(call):
    start = perf_counter()
    value = call()
    return value, perf_counter() - start


def run_original(locations, slots, maps):
    pops = 0
    original_pop = original.heappop

    def observe(queue):
        nonlocal pops
        pops += 1
        return original_pop(queue)

    original.heappop = observe
    try:
        result, elapsed = timed(lambda: original.search_hubs(locations, slots, maps))
    finally:
        original.heappop = original_pop
    return result, elapsed, pops


def make_cases():
    example = ['Washington County, UT', 'Hudspeth County, TX', 'Fairfield County, CT']
    southwest = ['Washington County, UT', 'Hudspeth County, TX', 'Apache County, AZ',
                 'Kane County, UT', 'San Juan County, UT', 'Otero County, NM',
                 'Lincoln County, NM', 'McKinley County, NM']
    nationwide = ['San Diego County, CA', 'King County, WA', 'Miami-Dade County, FL',
                  'Cook County, IL', 'Harris County, TX', 'Maricopa County, AZ',
                  'Denver County, CO', 'Suffolk County, MA']
    extended = nationwide + ['Fulton County, GA', 'Philadelphia County, PA']

    def colors(names, parties=None):
        return [(county, 'Blue' if parties is None else parties[i]) for i, county in enumerate(names)]

    mixed = ['Blue', 'Blue', 'Red', 'Red', 'Blue', 'Blue', 'Blue', 'Red', 'Red', 'Red']
    return [
        ('Assignment example', colors(example, ['Blue', 'Blue', 'Red']), 2),
        ('Fewer hubs than colors', colors(example, ['Blue', 'Blue', 'Red']), 1),
        ('Southwest 8, blue', colors(southwest), 3),
        ('Nationwide 8, blue', colors(nationwide), 3),
        ('Nationwide 8, mixed', colors(nationwide, mixed), 3),
        ('Nationwide 10, blue', colors(extended), 3),
        ('Nationwide 10, mixed', colors(extended, mixed), 4),
        ('Nationwide 10, mixed scarce', colors(extended, mixed), 2),
    ]


def main():
    graph = q1.load_county_graph()
    cases = make_cases()
    all_counties = {county for _, locations, _ in cases for county, _ in locations}
    maps = {c: q1.shortest_paths(graph, c)[0] for c in all_counties}
    rows = []
    for name, locations, slots in cases:
        baseline, old_time, old_pops = run_original(locations, slots, maps)
        stats = {}
        improved, new_time = timed(lambda: q1.search_hubs(locations, slots, maps, stats=stats))
        (optimum, partitions), brute_time = timed(lambda: exhaustive_partitions(locations, slots, maps))
        assignments, cost, bound = improved
        coverage = len(locations) - assignments.count(None)
        assert (assignments.count(None), cost) == optimum, name
        assert bound <= cost, name
        old_bound = None if baseline is None else baseline[2]
        assert old_bound is None or old_bound <= bound, name
        assert baseline is None or baseline[1] == cost, name
        row = dict(case=name, locations=len(locations), hubs=slots, served=coverage,
                   optimum=cost, original_bound=old_bound, revised_bound=bound,
                   original_ratio=None if old_bound is None or not cost else old_bound/cost,
                   revised_ratio=None if not cost else bound/cost,
                   original_pops=old_pops, revised_pops=stats['queue_pops'],
                   revised_expanded=stats['expanded'], revised_scored_groups=stats['scored_groups'],
                   original_seconds=round(old_time, 6), revised_seconds=round(new_time, 6),
                   exhaustive_seconds=round(brute_time, 6), exhaustive_partitions=partitions)
        rows.append(row)
        print(f'{name}: {coverage}/{len(locations)} served, cost={cost}, '
              f'h={old_bound} -> {bound}, pops={old_pops} -> {stats["queue_pops"]}, '
              f'time={old_time:.3f}s -> {new_time:.3f}s, exhaustive={brute_time:.3f}s', flush=True)
    output = ROOT / 'benchmark_results.csv'
    with output.open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f'Saved {output.name}')


if __name__ == '__main__':
    main()
