"""Practice 2, question 1. Place party-specific campaign hubs on a county graph."""

import csv
import math
import random
from collections import defaultdict, deque
from functools import lru_cache
from heapq import heappop, heappush
from itertools import combinations
from pathlib import Path


MODULE_DIR = Path(__file__).resolve().parent
DEFAULT_MUTATION_RATE = 0.15


def load_county_graph(csv_path=None):
    """Each CSV pair describes an undirected edge. Self rows also name islands."""
    if csv_path is None:
        # In the practice folder the CSV lives one level above the two delivery files.
        for directory in (MODULE_DIR, Path.cwd(), MODULE_DIR.parent):
            csv_path = directory / "adjacency.csv"
            if csv_path.is_file():
                break

    graph = defaultdict(set)
    with open(csv_path, encoding="utf-8-sig", newline="") as source:
        for county, neighbor in csv.reader(source):
            graph[county].add(neighbor)
            graph[neighbor].add(county)
    return {county: sorted(adjacent - {county}) for county, adjacent in graph.items()}


def shortest_paths(graph, start):
    """BFS gives shortest paths because every county change costs one."""
    distance = {start: 0}
    previous = {start: None}
    queue = deque([start])
    while queue:
        county = queue.popleft()
        for neighbor in graph[county]:
            if neighbor not in distance:
                distance[neighbor] = distance[county] + 1
                previous[neighbor] = county
                queue.append(neighbor)
    return distance, previous


class Problem:
    """A state is a sorted tuple of distinct (county, party) pairs."""

    def __init__(self, graph, locations, hub_number):
        if hub_number < 0:
            raise ValueError("The hub count must be nonnegative.")
        self.graph = graph
        self.locations = tuple((county, party) for county, party in locations)
        self.distances = {}
        self.previous = {}
        for county, _ in self.locations:
            if county not in self.distances:
                self.distances[county], self.previous[county] = shortest_paths(graph, county)

        self._medians = {}
        self._costs = {}
        self._rows = {}
        # One hub can serve all entries of one party in one connected component.
        # Keep indices so that duplicate requests retain their separate costs.
        groups = []
        remaining = set(range(len(self.locations)))
        while remaining:
            county, party = self.locations[min(remaining)]
            group = tuple(i for i, (v, p) in enumerate(self.locations)
                          if p == party and v in self.distances[county])
            groups.append(group)
            remaining.difference_update(group)

        # When coverage is impossible, maximize the number served first.
        # Among equally large groups prefer the cheaper one-hub assignment.
        if len(groups) > hub_number:
            groups.sort(key=lambda g: (-len(g), self.group_cost(g), g[0]))
            groups = groups[:hub_number]
        self.groups = tuple(groups)
        self.active = tuple(sorted(i for group in groups for i in group))
        self.demand = tuple(self.locations[i] for i in self.active)
        self.group_of = {}
        for group in groups:
            start, party = self.locations[group[0]]
            for county in self.distances[start]:
                self.group_of[county, party] = group
        self.target = min(hub_number, len(self.group_of))

    def path(self, start, destination):
        route = [destination]
        while route[-1] != start:
            route.append(self.previous[start][route[-1]])
        return route[::-1]

    def median(self, group):
        """Best single hub for the given compatible input indices."""
        if group not in self._medians:
            first, party = self.locations[group[0]]
            maps = [self.distances[self.locations[i][0]] for i in group]
            if len(group) <= 2:
                # An endpoint attains the triangle-inequality bound for a pair.
                county = min(self.locations[i][0] for i in group)
            else:
                county = min(self.distances[first], key=lambda v: sum(d[v] for d in maps))
            self._medians[group] = (county, party)
        return self._medians[group]

    def group_cost(self, group):
        county, _ = self.median(group)
        return sum(self.distances[self.locations[i][0]][county] for i in group)

    def row(self, hub):
        """Distances in served input order. Incompatible pairs cannot win."""
        if hub not in self._rows:
            county, party = hub
            self._rows[hub] = tuple(self.distances[v].get(county, math.inf)
                                    if p == party else math.inf for v, p in self.demand)
        return self._rows[hub]

    def cost(self, state):
        # All candidate states cover the same selected groups.
        if state not in self._costs:
            self._costs[state] = sum(map(min, zip(*(self.row(h) for h in state))))
        return self._costs[state]

    def assignments(self, state):
        result = [None] * len(self.locations)
        for j, i in enumerate(self.active):
            result[i] = min(state, key=lambda h: (self.row(h)[j], h))
        return tuple(result)

    def initial_state(self, rng, power):
        """Cover each group, then sample extra hubs using D or D squared."""
        chosen = [self.locations[rng.choice(group)] for group in self.groups]
        while len(chosen) < self.target:
            weights = [min(self.row(h)[j] for h in chosen) ** power
                       for j in range(len(self.demand))]
            if not any(weights):
                # All demands already have cost zero. Fill spare slots only.
                unused = [h for h in self.group_of if h not in chosen]
                chosen.extend(rng.sample(unused, self.target - len(chosen)))
                break
            chosen.append(rng.choices(self.demand, weights=weights, k=1)[0])
        return tuple(sorted(chosen))

    def initial_pool(self, size, rng):
        """Bound duplicate retries, then diversify via genuine legal moves."""
        pool = []
        for _ in range(3 * size):
            state = self.initial_state(rng, 2)
            if state not in pool:
                pool.append(state)
            if len(pool) == size:
                return pool
        index = 0
        while len(pool) < size and index < len(pool):
            options = [s for s in self.neighbors(pool[index]) if s not in pool]
            pool.extend(rng.sample(options, min(size - len(pool), len(options))))
            index += 1
        # Some inputs have fewer distinct legal placements than the pool size.
        return pool + rng.choices(pool, k=size - len(pool))

    def neighbors(self, state, *, include_adjacent=True):
        """Relocate one hub to a campaign site, group median or optional adjacent site."""
        members = defaultdict(list)
        for i, hub in enumerate(self.assignments(state)):
            if hub is not None:
                members[hub].append(i)
        moves = set()
        for old in state:
            county, party = old
            rest = tuple(h for h in state if h != old)
            group = self.group_of[old]
            spare = any(self.group_of[h] == group for h in rest)
            candidates = {h for h in self.demand if spare or self.group_of[h] == group}
            if include_adjacent:
                candidates.update((v, party) for v in self.graph[county])
            if members[old]:
                candidates.add(self.median(tuple(members[old])))
                # A new location can shift the best site across a plateau.
                # This is still one relocation. Reassign all inputs afterwards.
                if spare and len(members[old]) >= 2:
                    for i in group:
                        if i not in members[old]:
                            candidates.add(self.median(tuple(sorted(members[old] + [i]))))
            for hub in candidates.difference(state):
                moves.add(tuple(sorted(rest + (hub,))))
        return sorted(moves)


def astar(problem):
    """A* on (unassigned indices, slots), adapted from our revised Practice 1."""
    locations = problem.locations
    compatible = {i: group for group in problem.groups for i in group}

    def distance(i, j):
        return problem.distances[locations[i][0]][locations[j][0]]

    @lru_cache(None)
    def matching(group):
        # Each disjoint pair must pay at least its endpoint distance.
        if len(group) < 2:
            return 0
        i, rest = group[0], group[1:]
        return max([matching(rest)] + [
            distance(i, j) + matching(rest[:pos] + rest[pos + 1:])
            for pos, j in enumerate(rest)
        ])

    @lru_cache(None)
    def lower(group):
        if len(group) < 2:
            return 0
        # Summing the pairwise triangle inequalities counts each route m-1 times.
        pair_sum = sum(distance(i, j) for i, j in combinations(group, 2))
        distinct = len({locations[i][0] for i in group})
        return max(distinct - 1, math.ceil(pair_sum / (len(group) - 1)), matching(group))

    def splits(left):
        # Anchor every action at the first unassigned input to avoid permutations.
        first = left[0]
        partners = [i for i in left[1:] if i in compatible[first]]
        for size in range(len(partners) + 1):
            for others in combinations(partners, size):
                yield (first,) + others, tuple(i for i in left[1:] if i not in others)

    @lru_cache(None)
    def relaxed(left, slots):
        """Cheapest partition with lower bounds in place of true group costs."""
        if not left:
            return 0, ()
        if len({compatible[i] for i in left}) > slots:
            return math.inf, ()
        if slots >= len(left):
            return 0, tuple((i,) for i in left)
        if slots == 1:
            return lower(left), (left,)
        best, plan = math.inf, ()
        for group, rest in splits(left):
            estimate, tail = relaxed(rest, slots - 1)
            if lower(group) + estimate < best:
                best = lower(group) + estimate
                plan = (group,) + tail
        return best, plan

    start = (problem.active, problem.target)
    initial_h, winner = relaxed(*start)
    # Evaluate one feasible partition as an upper bound on the optimal cost.
    upper = sum(problem.group_cost(group) for group in winner)
    frontier = [(initial_h, 0, start, ())]
    best_g = {start: 0}
    while frontier:
        f, g, node, path = heappop(frontier)
        if f >= upper:
            break
        if g != best_g[node]:
            continue
        left, slots = node
        for group, rest in splits(left):
            child = (rest, slots - 1)
            h, _ = relaxed(*child)
            if g + lower(group) + h >= upper:
                continue
            new_g = g + problem.group_cost(group)
            if new_g + h >= upper or new_g >= best_g.get(child, math.inf):
                continue
            best_g[child] = new_g
            if rest:
                heappush(frontier, (new_g + h, new_g, child, path + (group,)))
            else:
                upper, winner = new_g, path + (group,)

    hubs = {problem.median(group) for group in winner}
    # A pair of groups may share a median. Extra sites cannot increase cost.
    for site in problem.group_of:
        if len(hubs) == problem.target:
            break
        hubs.add(site)
    return tuple(sorted(hubs)), initial_h


def hill_climb(problem, rng):
    """One steepest-descent climb, followed by five fresh restarts."""
    winners = []
    for _ in range(6):
        current = problem.initial_state(rng, 1)
        while True:
            neighbor = min(problem.neighbors(current), key=problem.cost, default=current)
            if problem.cost(neighbor) >= problem.cost(current):
                break
            current = neighbor
        winners.append(current)
    return min(winners, key=problem.cost), ()


def anneal(problem, rng, start_temperature=1.0, end_temperature=0.01, *, include_adjacent=False):
    """Use the lecture's acceptance rule with VALUE = -travel_cost."""
    current = problem.initial_state(rng, 2)
    actions = []
    for t in range(1, 201):
        temperature = start_temperature * (end_temperature / start_temperature) ** ((t - 1) / 199)
        # Spend the limited proposals on campaign sites and group medians first.
        options = problem.neighbors(current, include_adjacent=include_adjacent)
        if not options and not include_adjacent:
            options = problem.neighbors(current)
        if not options:
            break
        candidate = rng.choice(options)
        delta = problem.cost(candidate) - problem.cost(current)
        probability = 1.0 if delta <= 0 else math.exp(-delta / temperature)
        accepted = delta <= 0 or rng.random() < probability
        if t <= 10:
            old = next(h for h in current if h not in candidate)
            new = next(h for h in candidate if h not in current)
            actions.append((old, new, delta, temperature, probability, accepted))
        if accepted:
            current = candidate
    return current, tuple(actions)


def local_beam(problem, rng):
    """Expand the entire bag together and keep the three best successors."""
    bag = problem.initial_pool(3, rng)
    # Only the cost is used to detect stagnation. Return a member of the final bag.
    lowest_cost = min(map(problem.cost, bag))
    history = []
    stale = 0
    for _ in range(50):
        pool = {s for state in bag for s in problem.neighbors(state)}
        if not pool:
            break
        ranked = sorted(pool, key=lambda s: (problem.cost(s), s))
        bag = tuple(ranked[i % len(ranked)] for i in range(3))
        if len(history) < 10:
            history.append(bag)
        if problem.cost(bag[0]) < lowest_cost:
            lowest_cost = problem.cost(bag[0])
            stale = 0
        else:
            stale += 1
            if stale == 10:
                break
    return min(bag, key=problem.cost), tuple(history)


def crossover(problem, parent_a, parent_b, rng):
    """One-point crossover with aligned positions for mandatory coverage."""
    if len(parent_a) <= 1 or parent_a == parent_b:
        return parent_a

    def chromosome(state):
        # Give each party-component one reserved gene. Shuffle extra genes.
        genes = list(state)
        rng.shuffle(genes)
        required = {}
        spare = []
        for hub in genes:
            group = problem.group_of[hub]
            if group in required:
                spare.append(hub)
            else:
                required[group] = hub
        return [required[group] for group in problem.groups] + spare

    a, b = chromosome(parent_a), chromosome(parent_b)
    cut = rng.randint(1, len(a))
    child = set(a[:cut] + b[cut:])
    # Duplicate sites can only consume spare slots. Restore the requested size.
    if len(child) < len(a):
        unused = sorted(set(parent_a + parent_b) - child)
        child.update(rng.sample(unused, len(a) - len(child)))
    return tuple(sorted(child))


def fitness_weights(problem, states):
    """Give the best state weight 1 and a state one step worse weight 1/4."""
    prices = [problem.cost(s) for s in states]
    lowest = min(prices)
    return [1 / (1 + price - lowest) ** 2 for price in prices]


def next_generation(problem, population, rng, mutation_rate=DEFAULT_MUTATION_RATE):
    fitness = fitness_weights(problem, population)
    children = []
    for _ in range(len(population)):
        a, b = rng.choices(population, weights=fitness, k=2)
        child = crossover(problem, a, b, rng)
        if rng.random() < mutation_rate:
            options = problem.neighbors(child)
            if options:
                child = rng.choices(options, weights=fitness_weights(problem, options))[0]
        children.append(child)
    return tuple(children)


def genetic(problem, rng, mutation_rate=DEFAULT_MUTATION_RATE):
    population = problem.initial_pool(10, rng)
    best_cost = min(map(problem.cost, population))
    stale = 0
    for generation in range(1, 61):
        population = next_generation(problem, population, rng, mutation_rate)
        if generation == 1:
            first = population
        winner = min(population, key=problem.cost)
        price = problem.cost(winner)
        if price < best_cost:
            best_cost = price
            stale = 0
        else:
            stale += 1
        if price == 0 or stale == 30:
            break
    return winner, first


def solve(problem, method, rng):
    if method == 1:
        return astar(problem)
    if method == 2:
        return anneal(problem, rng)
    if method == 3:
        return local_beam(problem, rng)
    if method == 4:
        return genetic(problem, rng)
    if method == 5:
        return hill_climb(problem, rng)
    raise ValueError("search_method must be an integer from 1 to 5.")


def format_hub(hub):
    if hub is None:
        return "No hub assigned"
    county, party = hub
    return f"{county} ({party[0].upper()})"


def format_list(hubs):
    return "{" + " ; ".join(map(format_hub, hubs)) + "}"


def print_details(problem, method, trace):
    def describe(state):
        return f"{format_list(state)} cost: {problem.cost(state)}"

    if method == 1:
        print("Heuristic:", trace, sep="\n")
    elif method == 2:
        print("Actions:")
        for t, (old, new, delta, temp, prob, accepted) in enumerate(trace, 1):
            decision = "accepted" if accepted else "rejected"
            change = f"+{delta}" if delta > 0 else str(delta)
            print(f"t={t}, T={temp}, action: replace {format_hub(old)} with {format_hub(new)}, "
                  f"cost change: {change}, probability: {prob}, {decision}")
    elif method == 3:
        print("Beam:")
        for step, bag in enumerate(trace, 1):
            print(f"Step {step}:")
            for state in bag:
                print(f"  {describe(state)}")
    elif method == 4:
        print("Population:")
        for i, state in enumerate(trace, 1):
            print(f"{i}. {describe(state)}")


def print_result(problem, state, method, trace, detail_output):
    assignments = problem.assignments(state)
    print("Hubs:", format_list(state), sep="\n")
    print("Assignments:", format_list(assignments), sep="\n")
    print("Cost:", problem.cost(state), sep="\n")
    if detail_output:
        print_details(problem, method, trace)
    print("Paths:")
    for (start, _), hub in zip(problem.locations, assignments):
        if hub is None:
            print("No hub assigned")
        else:
            route = problem.path(start, hub[0])
            print("{" + " -> ".join(route) + "}")
            print(f"Cost: {len(route) - 1}")


def find_hub(locations, hub_number, search_method, detail_output):
    """Print the selected hubs, assignments, total cost and shortest routes."""
    problem = Problem(load_county_graph(), locations, hub_number)
    state, trace = solve(problem, search_method, random)
    print_result(problem, state, search_method, trace, detail_output)
