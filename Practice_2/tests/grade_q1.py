"""Local assessment only. Run python3 -B tests/grade_q1.py from Practice_2."""
import argparse
import contextlib
import csv
import io
import itertools
import json
import math
import random
import re
import statistics
import sys
import time
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from hub_search import q1

METHODS = {1: 'A*', 2: 'Annealing', 3: 'Local beam', 4: 'Genetic', 5: 'Hill climbing'}


def read_graph():
    graph = defaultdict(set)
    with (BASE / 'adjacency.csv').open(encoding='utf-8-sig', newline='') as f:
        for a, b in csv.reader(f):
            graph[a].add(b)
            graph[b].add(a)
    for v in graph:
        graph[v].discard(v)
    return graph


def distances(graph, start):
    levels, fringe = {start: 0}, {start}
    depth = 0
    while fringe:
        depth += 1
        fringe = set().union(*(graph[v] for v in fringe)).difference(levels)
        levels.update(dict.fromkeys(fringe, depth))
    return levels


def fixtures():
    """Cases 1-4 exercise basic correctness. Cases 5-12 also measure quality."""
    w, h, f = 'Washington County, UT', 'Hudspeth County, TX', 'Fairfield County, CT'
    example = [w, h, f]
    southwest = [w, h, 'Apache County, AZ', 'Kane County, UT', 'San Juan County, UT',
                 'Otero County, NM', 'Lincoln County, NM', 'McKinley County, NM']
    national = ['San Diego County, CA', 'King County, WA', 'Miami-Dade County, FL',
                'Cook County, IL', 'Harris County, TX', 'Maricopa County, AZ',
                'Denver County, CO', 'Suffolk County, MA', 'Fulton County, GA',
                'Philadelphia County, PA']
    mixed = 'BBRRBBBRRR'
    yield 'Handout', example, 'BBR', 2
    yield 'Duplicates and two colors at one site', [f, f, f, w], 'RBRB', 3
    yield 'Scarce hubs', example, 'BBR', 1
    yield 'Disconnected', ['Guam, GU', 'Honolulu County, HI', w, h], 'BRBB', 3
    yield 'Southwest 8', southwest, 'B'*8, 3
    yield 'Nationwide 8', national[:8], 'B'*8, 3
    yield 'Mixed 8', national[:8], mixed[:8], 3
    yield 'Nationwide 10', national, 'B'*10, 3
    yield 'Mixed 10', national, mixed, 4
    yield 'Mixed 10, tight budget', national, mixed, 2
    yield 'One hub, dispersed', national[:7], 'R'*7, 1
    yield 'Mixed 10, five hubs', southwest+[f, 'New Haven County, CT'], 'BBRBRBRBRR', 5


def holdout(graph):
    """Independent layouts drawn only after the development comparisons."""
    rng = random.Random(432812)
    all_sites = sorted(distances(graph, 'Washington County, UT'))
    for i in range(12):
        n = 8 + i % 3
        k = 2 + i % 4
        if i < 4:
            points = rng.sample(all_sites, n)
            colors = ['B']*n
        elif i < 8:
            points = rng.sample(all_sites, n)
            colors = ['B']*(n-2) + ['R']*2
        else:
            while True:
                d = distances(graph, rng.choice(all_sites))
                near = sorted(v for v in d if d[v] <= 3)
                far = sorted(v for v in d if d[v] >= 15)
                if len(near) >= n - 2 and len(far) >= 2:
                    break
            points = rng.sample(near, n-2) + rng.sample(far, 2)
            colors = ['B']*(n//2) + ['R']*(n-n//2)
        rng.shuffle(colors)
        yield f'Fresh {i+1}', points, ''.join(colors), k


class Oracle:
    """Optimize independently by enumerating partitions including skipped inputs."""

    def __init__(self, graph, points, colors, k):
        self.graph, self.points, self.colors = graph, points, colors
        self.d = [distances(graph, p) for p in points]
        self.sites = {(v, c) for row, c in zip(self.d, colors) for v in row}
        self.k = min(k, len(self.sites))
        self.locations = [(v, 'Blue' if c == 'B' else 'Red') for v, c in zip(points, colors)]
        self.missing, self.opt = self.optimum()

    def optimum(self):
        # Each group can use one reachable same-party site. Its best sum can
        # be computed independently since no hub has a capacity constraint.
        @lru_cache(None)
        def group_price(group):
            if len(group) == 1:
                return 0
            rows = [self.d[i] for i in group]
            return min(sum(row[v] for row in rows) for v in rows[0])

        @lru_cache(None)
        def partition(remaining, slots):
            if not remaining or slots == 0:
                return len(remaining), 0
            first, tail = remaining[0], remaining[1:]
            lost, cost = partition(tail, slots)
            result = (1 + lost, cost)
            eligible = [j for j in tail if self.colors[j] == self.colors[first]
                        and self.points[j] in self.d[first]]
            for size in range(len(eligible)+1):
                for chosen in itertools.combinations(eligible, size):
                    rest = tuple(i for i in tail if i not in chosen)
                    missing, cost = partition(rest, slots-1)
                    if missing <= result[0]:
                        result = min(result, (missing, cost + group_price((first,) + chosen)))
            return result

        return partition(tuple(range(len(self.points))), self.k)

    def verify_state(self, hubs):
        assert len(hubs) == len(set(hubs)) == self.k and set(hubs) <= self.sites
        costs = [min((row.get(v, math.inf) for v, p in hubs if p == c), default=math.inf)
                 for c, row in zip(self.colors, self.d)]
        assert costs.count(math.inf) == self.missing
        price = sum(x for x in costs if math.isfinite(x))
        assert price >= self.opt
        return price, costs

    def verify_details(self, lines, method):
        if method == 5:
            assert not lines
            return
        headings = {1: 'Heuristic:', 2: 'Actions:', 3: 'Beam:', 4: 'Population:'}
        assert lines[0] == headings[method]
        if method == 1:
            assert len(lines) == 2 and 0 <= int(lines[1]) <= self.opt
            if self.opt:
                assert int(lines[1]) > 0
            return

        def check_placement(line):
            label, cost = line.strip().rsplit(' cost: ', 1)
            assert self.verify_state(parse_list(label))[0] == int(cost)

        if method == 2:
            assert len(lines) == (1 if self.k == len(self.sites) else 11)
            for t, line in enumerate(lines[1:], 1):
                prefix, change = line.split(', action: replace ')
                assert prefix.startswith(f't={t}, T=')
                temp = float(prefix.split('T=')[1])
                move, numbers = change.split(', cost change: ')
                old, new = map(parse_hub, move.split(' with '))
                assert old != new and {old, new} <= self.sites
                delta, tail = numbers.split(', probability: ')
                prob, decision = tail.split(', ')
                d, prob = int(delta), float(prob)
                temperature = 10 ** (-2 * (t-1) / 199)
                assert math.isclose(temp, temperature, rel_tol=1e-7)
                expected = 1 if d <= 0 else math.exp(-d / temperature)
                assert math.isclose(expected, prob, rel_tol=1e-7)
                assert decision in ('accepted','rejected') and (prob < 1 or decision == 'accepted')
        elif method == 3:
            assert len(lines) == (1 if self.k == len(self.sites) else 41)
            for i in range(1, len(lines), 4):
                assert lines[i] == f'Step {1 + i // 4}:'
                for placement in lines[i+1:i+4]:
                    check_placement(placement)
        else:
            assert len(lines) == 11
            for t, line in enumerate(lines[1:], 1):
                assert line.startswith(f'{t}. ')
                check_placement(line.split('. ', 1)[1])

    def check(self, output, method, detailed):
        lines = output.splitlines()
        assert lines[::2][:3] == ['Hubs:', 'Assignments:', 'Cost:']
        hubs, assigned = parse_list(lines[1]), parse_list(lines[3])
        total, costs = self.verify_state(hubs)
        assert int(lines[5]) == total and len(assigned) == len(self.points)
        path_index = lines.index('Paths:')
        if detailed:
            self.verify_details(lines[6:path_index], method)
        else:
            assert path_index == 6
        paths = lines[path_index + 1:]
        assert len(paths) == 2 * len(self.points) - self.missing
        path_lines = iter(paths)
        for i, hub in enumerate(assigned):
            route = next(path_lines)
            if hub is None:
                assert route == 'No hub assigned' and math.isinf(costs[i])
                continue
            label = next(path_lines)
            assert hub in hubs and hub[1] == self.colors[i]
            assert route.startswith('{') and route.endswith('}')
            path = route[1:-1].split(' -> ')
            assert path[0] == self.points[i] and path[-1] == hub[0]
            assert all(v in self.graph[u] for u, v in zip(path, path[1:]))
            assert len(path)-1 == costs[i] and label == f'Cost: {costs[i]}'
        if method == 1:
            assert total == self.opt
        return total


def parse_hub(label):
    if label == 'No hub assigned':
        return None
    match = re.fullmatch(r'(.+) \(([BR])\)', label)
    assert match, label
    return match.groups()


def parse_list(text):
    assert text.startswith('{') and text.endswith('}')
    return [] if text == '{}' else list(map(parse_hub, text[1:-1].split(' ; ')))


def trial(oracle, method, seed, detail):
    random.seed(seed)
    capture = io.StringIO()
    start = time.perf_counter()
    with contextlib.redirect_stdout(capture):
        q1.find_hub(oracle.locations, oracle.k, method, detail)
    elapsed = time.perf_counter() - start
    total = oracle.check(capture.getvalue(), method, detail)
    return {'method': method, 'seed': seed, 'detail': detail, 'optimum': oracle.opt,
            'cost': total, 'seconds': elapsed}


def summarize(rows):
    times = sorted(r['seconds'] for r in rows)
    gaps = [r['cost'] - r['optimum'] for r in rows]
    return {'runs': len(rows), 'exact': gaps.count(0),
            'mean_gap': round(statistics.mean(gaps), 4),
            'worst_gap': max(gaps), 'median_ms': round(statistics.median(times)*1000, 2),
            'p95_ms': round(times[math.ceil(0.95 * len(times))-1]*1000, 2),
            'max_ms': round(max(times)*1000, 2)}


def run(suite, trials):
    graph = read_graph()
    cases = fixtures() if suite == 'practice' else holdout(graph)
    rows = []
    per_case = []
    for case_id, (name, points, colors, k) in enumerate(cases, 1):
        oracle = Oracle(graph, points, colors, k)
        by_method = {}
        for method in METHODS:
            batch = []
            for i in range(1 if method == 1 else trials):
                seed = (700000 if suite == 'practice' else 900000) + 1000 * case_id + i
                try:
                    result = trial(oracle, method, seed, i % 2 == 0)
                except Exception:
                    print('Failure', suite, name, method, seed, flush=True)
                    raise
                result['case'] = case_id
                batch.append(result)
            by_method[METHODS[method]] = summarize(batch)
            rows.extend(batch)
        per_case.append(dict(id=case_id, name=name, optimum=oracle.opt, served=len(points)-oracle.missing,
                             count=len(points), hubs=k, methods=by_method))
        print(suite, case_id, name, 'optimum', oracle.opt, 'hits',
              [by_method[METHODS[m]]['exact'] for m in range(2,6)], flush=True)

    local = [r for r in rows if r['method'] != 1]
    summary = {name: summarize([r for r in rows if r['method'] == m]) for m, name in METHODS.items()}
    summary['local'] = summarize(local)
    print(suite, json.dumps(summary, indent=2), flush=True)
    return dict(summary=summary, cases=per_case, trials=rows)


def main():
    if not __debug__:
        raise RuntimeError('Run with assertions enabled.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', choices=['practice', 'fresh', 'both'], default='both')
    parser.add_argument('--trials', type=int, default=20)
    parser.add_argument('--json', type=Path, help='Optional output file with per-trial timings and costs')
    args = parser.parse_args()
    if not 1 <= args.trials <= 1000:
        parser.error('Use between 1 and 1000 trials.')
    suites = ['practice', 'fresh'] if args.suite == 'both' else [args.suite]
    results = {s: run(s, args.trials) for s in suites}
    if args.json:
        args.json.write_text(json.dumps(results, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
