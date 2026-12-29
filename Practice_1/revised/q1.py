"""Revised campaign hub solver after Practice 1 grading feedback."""

import csv
from collections import deque
from functools import lru_cache
from heapq import heappop, heappush
from itertools import combinations, count
from math import inf
from pathlib import Path

# Python can clear __file__ after the script hands control to the interactive prompt.
SCRIPT_DIR = Path(__file__).resolve().parent


def load_county_graph(csv_path=None):
    """Read the CSV into an undirected map of counties to their neighbors."""
    if csv_path is None:
        candidates = (
            SCRIPT_DIR / "adjacency.csv",
            SCRIPT_DIR.parent / "adjacency.csv",
            Path.cwd() / "adjacency.csv",
        )
        csv_path = next((path for path in candidates if path.is_file()), candidates[0])

    graph = {}
    with open(csv_path, encoding="utf-8-sig", newline="") as source:
        for county, neighbor in csv.reader(source):
            graph.setdefault(county, set())
            graph.setdefault(neighbor, set())
            if county != neighbor:
                graph[county].add(neighbor)
                graph[neighbor].add(county)

    return {county: sorted(neighbors) for county, neighbors in graph.items()}


def shortest_paths(graph, start):
    """Return BFS distances and predecessors for all counties reachable from start."""
    if start not in graph:
        raise ValueError(f"Unknown county: {start}")

    distances = {start: 0}
    predecessors = {start: None}
    frontier = deque([start])

    while frontier:
        county = frontier.popleft()
        for neighbor in graph[county]:
            if neighbor in distances:
                continue
            distances[neighbor] = distances[county] + 1
            predecessors[neighbor] = county
            frontier.append(neighbor)

    return distances, predecessors


def search_hubs(locations, hub_limit, distances_by_county, *, stats=None):
    """Return (assignments, served travel cost, initial lower bound).

    Maximize covered input locations first; among those solutions, minimize
    total path length. For full coverage, use A* with a consistent partition
    relaxation. The optional stats dictionary makes performance reproducible.
    """
    if hub_limit < 0:
        raise ValueError("The hub limit must be nonnegative.")
    locations = tuple(map(tuple, locations))
    n = len(locations)
    all_mask = (1 << n) - 1
    metrics = dict(queue_pops=0, expanded=0, scored_groups=0, relaxed_states=0)

    def indices(mask):
        while mask:
            bit = mask & -mask
            yield bit.bit_length() - 1
            mask ^= bit

    # A hub can serve only one party within a single connected component.
    component_masks = []
    available = all_mask
    compatible = {}
    while available:
        first = next(indices(available))
        county, party = locations[first]
        component = sum(1 << i for i in indices(available)
                        if locations[i][1] == party
                        and locations[i][0] in distances_by_county[county])
        component_masks.append(component)
        for i in indices(component):
            compatible[i] = component
        available ^= component

    @lru_cache(maxsize=None)
    def matching_bound(mask):
        """Maximum sum of distances over disjoint pairs in a group."""
        if not mask:
            return 0
        first = next(indices(mask))
        rest = mask ^ (1 << first)
        best = matching_bound(rest)
        distances = distances_by_county[locations[first][0]]
        for j in indices(rest):
            best = max(best, distances[locations[j][0]] + matching_bound(rest ^ (1 << j)))
        return best

    @lru_cache(maxsize=None)
    def group_bound(mask):
        members = tuple(indices(mask))
        m = len(members)
        if m <= 1:
            return 0
        pair_sum = sum(distances_by_county[locations[i][0]][locations[j][0]]
                       for i, j in combinations(members, 2))
        count_bound = len({locations[i][0] for i in members}) - 1
        return max(count_bound, (pair_sum + m - 2) // (m - 1), matching_bound(mask))

    @lru_cache(maxsize=None)
    def sorted_candidates(county):
        return sorted(distances_by_county[county])

    @lru_cache(maxsize=None)
    def score_group(mask):
        """Exact group median; stop early only if the proved bound is met."""
        metrics['scored_groups'] += 1
        members = tuple(indices(mask))
        county, party = locations[members[0]]
        if len(members) == 1:
            return (county, party), 0
        maps = [distances_by_county[locations[i][0]] for i in members]
        lower = group_bound(mask)
        best_cost, best_hub = inf, None
        # All the group's members belong to the same connected component.
        # Sorted candidates preserve deterministic alphabetical tie-breaking.
        for candidate in sorted_candidates(county):
            cost = sum(d[candidate] for d in maps)
            if cost < best_cost:
                best_cost, best_hub = cost, candidate
                if cost == lower:
                    break
        return (best_hub, party), best_cost

    def groups_for(mask):
        anchor = mask & -mask
        partners = (mask & compatible[anchor.bit_length() - 1]) ^ anchor
        subset = partners
        while True:
            yield anchor | subset
            if not subset:
                break
            subset = (subset - 1) & partners

    @lru_cache(maxsize=None)
    def min_required(mask):
        return sum(bool(mask & component) for component in component_masks)

    @lru_cache(maxsize=None)
    def relaxed(mask, slots):
        """Optimal partition cost with lower-bound group costs, not medians."""
        metrics['relaxed_states'] += 1
        if not mask:
            return 0, 0
        if slots < min_required(mask):
            return inf, 0
        if slots >= mask.bit_count():
            return 0, mask & -mask
        if slots == 1:
            return group_bound(mask), mask
        best_cost, best_group = inf, 0
        for group in groups_for(mask):
            rest, _ = relaxed(mask ^ group, slots - 1)
            if rest == inf:
                continue
            value = group_bound(group) + rest
            if value < best_cost:
                best_cost, best_group = value, group
                if value == 0:
                    break
        return best_cost, best_group

    def finish(groups, cost, bound):
        assignments = [None] * n
        for group in groups:
            hub, _ = score_group(group)
            for i in indices(group):
                assignments[i] = hub
        if stats is not None:
            stats.update(metrics)
        return assignments, cost, bound

    if hub_limit < len(component_masks):
        # Full coverage is impossible. Maximum coverage requires one hub in
        # each of the k largest party-components. At the size cutoff, choose
        # the cheapest whole components; splitting one cannot cover more.
        ranked = sorted(component_masks, key=lambda m: (-m.bit_count(), group_bound(m), m))
        bound = sum(group_bound(m) for m in ranked[:hub_limit])
        if not hub_limit:
            return finish((), 0, bound)
        cutoff = ranked[hub_limit - 1].bit_count()
        fixed = [m for m in ranked if m.bit_count() > cutoff]
        tied = [m for m in ranked if m.bit_count() == cutoff]
        chosen = fixed + sorted(tied, key=lambda m: (score_group(m)[1], m))[:hub_limit - len(fixed)]
        return finish(chosen, sum(score_group(m)[1] for m in chosen), bound)

    initial_bound, _ = relaxed(all_mask, hub_limit)

    # Seed an upper bound by evaluating a partition that minimizes the
    # relaxed cost. This is a feasible solution, not the claimed optimum.
    mask, slots = all_mask, hub_limit
    incumbent_groups = []
    while mask:
        _, group = relaxed(mask, slots)
        incumbent_groups.append(group)
        mask ^= group
        slots -= 1
    incumbent_cost = sum(score_group(group)[1] for group in incumbent_groups)
    order = count()
    frontier = [(initial_bound, initial_bound, next(order), all_mask, hub_limit, (), 0)]
    best_cost = {(all_mask, hub_limit): 0}
    while frontier:
        priority, _, _, remaining, slots, groups, cost = heappop(frontier)
        metrics['queue_pops'] += 1
        if priority >= incumbent_cost:
            break  # All still-open states have a lower bound >= feasible cost.
        if cost != best_cost[remaining, slots]:
            continue
        if not remaining:
            incumbent_cost, incumbent_groups = cost, groups
            break
        metrics['expanded'] += 1
        for group in groups_for(remaining):
            next_remaining = remaining ^ group
            next_slots = slots - 1
            next_bound, _ = relaxed(next_remaining, next_slots)
            if cost + group_bound(group) + next_bound >= incumbent_cost:
                continue  # Avoid expensive graph-wide median scoring.
            _, group_cost = score_group(group)
            next_cost = cost + group_cost
            state = next_remaining, next_slots
            if next_cost + next_bound >= incumbent_cost or next_cost >= best_cost.get(state, inf):
                continue
            best_cost[state] = next_cost
            next_groups = groups + (group,)
            if not next_remaining:
                incumbent_cost, incumbent_groups = next_cost, next_groups
                continue
            heappush(frontier, (next_cost + next_bound, next_bound, next(order),
                               next_remaining, next_slots, next_groups, next_cost))
    return finish(incumbent_groups, incumbent_cost, initial_bound)


def find_hub(locations, hub_number, search_method, detail_output):
    """Find same-party campaign hubs and print assignments and routes."""
    if search_method != 1:
        raise ValueError("Search method 1 (A*) is supported.")

    locations = list(locations)
    graph = load_county_graph()
    distances_by_county = {}
    predecessors_by_county = {}
    for county, _ in locations:
        if county not in distances_by_county:
            distances, predecessors = shortest_paths(graph, county)
            distances_by_county[county] = distances
            predecessors_by_county[county] = predecessors

    result = search_hubs(locations, hub_number, distances_by_county)
    assignments, total_cost, heuristic = result

    def format_hub(hub):
        if hub is None:
            return "No hub assigned"
        county, party = hub
        return f"{county} ({party[0].upper()})"

    hubs = dict.fromkeys(hub for hub in assignments if hub is not None)
    print("Hubs:", "{" + " ; ".join(map(format_hub, hubs)) + "}", sep="\n")
    print("Assignments:", "{" + " ; ".join(map(format_hub, assignments)) + "}", sep="\n")
    print("Cost:", total_cost, sep="\n")
    if detail_output:
        print("Heuristic:", heuristic, sep="\n")

    print("Paths:")
    for (start, _), hub in zip(locations, assignments):
        if hub is None:
            print("No hub assigned")
            print("Cost: inf")
            continue

        destination, _ = hub
        predecessors = predecessors_by_county[start]
        route = [destination]
        while route[-1] != start:
            route.append(predecessors[route[-1]])

        print("{" + " ; ".join(reversed(route)) + "}")
        print(f"Cost: {distances_by_county[start][destination]}")
