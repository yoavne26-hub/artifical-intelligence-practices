"""Reproduce the Practice 2 initialization study. This file is for research only.

Run with Python 3.10+ from any directory. See INITIALIZATION.md for the sampling
design, restrictions and interpretation. The study writes nothing to disk.
"""

import csv
import itertools
import math
import random
import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from statistics import mean

PRACTICES = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PRACTICES / 'Practice_1' / 'revised'))
import benchmark  # existing Practice 1 fixtures
import q1 as reference  # existing Practice 1 BFS and independent A* baseline

SEED = 20261224
TRIALS = 20
STRATEGIES = ('anywhere', 'campaign', 'D', 'D2')


def scenarios(graph, mainland):
    """Yield the eight previous cases and 64 additional cases on the mainland."""
    yield from benchmark.make_cases()
    rng = random.Random(SEED)

    def local_pool(distances):
        return sorted(v for v, d in distances.items() if d <= 4)

    def choose_points(family, n):
        if family == 'nationwide':
            return rng.sample(mainland, n)
        while True:
            distances, _ = reference.shortest_paths(graph, rng.choice(mainland))
            nearby = local_pool(distances)
            remote = sorted(v for v, d in distances.items() if d >= 20)
            if len(nearby) >= n and remote:
                break
        if family == 'regional':
            return rng.sample(nearby, n)
        if family == 'two clusters':
            while True:
                other = local_pool(reference.shortest_paths(graph, rng.choice(remote))[0])
                if len(other) >= n // 2:
                    return rng.sample(nearby, n // 2) + rng.sample(other, n // 2)
        return rng.sample(nearby, n - 1) + [rng.choice(remote)]

    families = ('nationwide', 'regional', 'two clusters', 'outlier')
    for family, n, mixed, k in itertools.product(families, (8, 10), (False, True), (2, 3, 4, 5)):
        points = choose_points(family, n)
        colors = ['Blue', 'Red'] * (n // 2) if mixed else ['Blue'] * n
        rng.shuffle(colors)
        title = f"{family} n={n} {'mixed' if mixed else 'blue'} k={k}"
        yield title, list(zip(points, colors)), k


def experiment(graph, mainland, case_id, locations, k, known):
    """All tested demands are in one component. No case has a coverage tie."""
    distances = {v: reference.shortest_paths(graph, v)[0] for v, _ in locations}
    assert len(distances) == len(locations) and all(v in mainland for v in distances)
    assignments, optimum, _ = reference.search_hubs(locations, k, distances)
    covered = len(locations) - assignments.count(None)
    if known:
        assert (covered, optimum) == (int(known['served']), int(known['optimum']))
    # Only the one-hub example has too few slots. It has two Blue and one Red.
    parties = sorted({p for _, p in locations})
    if len(parties) > k:
        assert k == 1 and [p for _, p in locations] == ['Blue', 'Blue', 'Red']
        parties = ['Blue']
    served = [(v, p) for v, p in locations if p in parties]
    assert len(served) == covered and covered >= k

    # Integer site IDs preserve alphabetical tie-breaking within each party.
    sites = [(v, p) for p in parties for v in mainland]
    index = {site: i for i, site in enumerate(sites)}
    width = len(mainland)
    demand = [index[h] for h in served]
    by_party = [[index[h] for h in served if h[1] == p] for p in parties]
    rows = [tuple(distances[u][v] if p == color else math.inf for u, color in served)
            for v, p in sites]
    adjacent = [tuple(index[(u, p)] for u in graph[v]) for v, p in sites]

    def draw(method, seed):
        rng = random.Random(seed)
        if method == 'anywhere':
            chosen = [group * width + rng.randrange(width) for group in range(len(parties))]
            while len(chosen) < k:
                h = rng.randrange(len(sites))
                if h not in chosen:
                    chosen.append(h)
        else:
            chosen = [rng.choice(group) for group in by_party]
            while len(chosen) < k:
                if method == 'campaign':
                    weights = [int(h not in chosen) for h in demand]
                else:
                    weights = [min(rows[h][j] for h in chosen) for j in range(covered)]
                    if method == 'D2':
                        weights = [d * d for d in weights]
                assert sum(weights) > 0
                chosen.append(rng.choices(demand, weights=weights, k=1)[0])
        assert len(set(chosen)) == k
        return tuple(sorted(chosen))

    @lru_cache(maxsize=None)
    def median(members):
        if len(members) == 1:
            return demand[members[0]]
        start = (demand[members[0]] // width) * width
        return min(range(start, start + width), key=lambda h: sum(rows[h][i] for i in members))

    @lru_cache(maxsize=16000)
    def cost(state):
        return sum(map(min, zip(*(rows[h] for h in state))))

    @lru_cache(maxsize=None)
    def climb(state):
        """Deterministic steepest descent, so repeats may reuse earlier results."""
        groups = defaultdict(list)
        for j in range(covered):
            nearest = min(state, key=lambda h: rows[h][j])
            groups[nearest].append(j)
        price = cost(state)
        best = (price, state)
        for old in state:
            rest = tuple(h for h in state if h != old)
            spare = any(h // width == old // width for h in rest)
            candidates = set(adjacent[old])
            candidates.update(h for h in demand if spare or h // width == old // width)
            if groups[old]:
                candidates.add(median(tuple(groups[old])))
            for new in candidates.difference(state):
                candidate = tuple(sorted(rest + (new,)))
                best = min(best, (cost(candidate), candidate))
        if best[0] >= price:
            return price, 0
        final, moves = climb(best[1])
        return final, moves + 1

    for batch in range(TRIALS):
        base = SEED + 100000 * case_id
        seeds = [base + 10 * batch + t for t in range(10)]
        seeds += [base + 1000 + 20 * batch + t for t in range(20)]
        for method in STRATEGIES:
            pool = [draw(method, seed) for seed in seeds]
            prices = [cost(x) for x in pool[:6]]
            ends, moves = zip(*(climb(x) for x in pool[:6]))
            assert all(optimum <= y <= x < math.inf for x, y in zip(prices, ends))

            # Measure diversity independently of the original six-climb test.
            # Keep first appearances, at most three draws per desired member.
            distinct = {n: list(dict.fromkeys(pool[:3 * n]))[:n] for n in (3, 6, 10)}
            retry_best = min(climb(x)[0] for x in distinct[6])
            assert optimum <= retry_best <= min(ends)
            yield dict(case=case_id, trial=batch, method=method, spare=k - len(parties),
                       opt=optimum, start=mean(prices), hit=ends.count(optimum) / 6,
                       hit6=int(min(ends) == optimum), end=mean(ends), best_end=min(ends),
                       moves=mean(moves), beam3=len(set(pool[:3])), ga10=len(set(pool[:10])),
                       unique3=len(distinct[3]), unique10=len(distinct[10]),
                       retry_hit=int(retry_best == optimum))
    for f in (cost, median, climb):
        f.cache_clear()


def summarize(rows):
    print('method      initial   moves    hit %   best of six   3 raw/retry   10 raw/retry  retry hits')
    for method in STRATEGIES:
        data = [r for r in rows if r['method'] == method]

        def avg(key):
            return mean(r[key] for r in data)

        print(f"{method:10} {avg('start'):8.3f}  {avg('moves'):6.3f}  {avg('hit')*100:7.3f}  "
              f"{sum(r['hit6'] for r in data):5}/{len(data):<6}  "
              f"{avg('beam3'):4.2f}/{avg('unique3'):4.2f}     "
              f"{avg('ga10'):5.2f}/{avg('unique10'):5.2f}   "
              f"{sum(r['retry_hit'] for r in data):5}/{len(data)}")


def main():
    graph = reference.load_county_graph(PRACTICES / 'Practice_2' / 'adjacency.csv')
    mainland = sorted(reference.shortest_paths(graph, 'Washington County, UT')[0])
    assert len(mainland) == 3109
    with (PRACTICES / 'Practice_1/revised/benchmark_results.csv').open() as f:
        known = list(csv.DictReader(f))
    assert len(known) == 8
    rows = []
    for i, (name, locations, k) in enumerate(scenarios(graph, mainland)):
        old = known[i] if i < len(known) else None
        if old:
            assert name == old['case']
        rows.extend(experiment(graph, mainland, i, locations, k, old))
    assert len(rows) == 72 * TRIALS * len(STRATEGIES)
    print('All 72 cases')
    summarize(rows)
    print('64 new cases')
    summarize([r for r in rows if r['case'] >= 8])
    print('Cases with spare hubs')
    summarize([r for r in rows if r['spare'] > 0])
    return rows


if __name__ == '__main__':
    main()
