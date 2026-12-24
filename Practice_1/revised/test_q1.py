"""Regression tests and an independent small-graph exhaustive oracle."""
import contextlib
import io
import itertools
import random
import unittest
from math import inf

import q1


def line_graph(n):
    return {str(i): [str(j) for j in (i - 1, i + 1) if 0 <= j < n]
            for i in range(n)}


def distances(graph, locations):
    return {county: q1.shortest_paths(graph, county)[0] for county, _ in locations}


def exhaustive_hubs(graph, locations, budget, distance_maps):
    """Enumerate hub sets independently of the partition-based A* search."""
    candidates = list(itertools.product(graph, sorted({party for _, party in locations})))
    best = (len(locations), inf)
    for size in range(min(budget, len(candidates)) + 1):
        for hubs in itertools.combinations(candidates, size):
            costs = [min((distance_maps[county].get(hub, inf) for hub, color in hubs
                          if party == color), default=inf) for county, party in locations]
            best = min(best, (sum(c == inf for c in costs), sum(c for c in costs if c != inf)))
    return best


class RevisedSolverTests(unittest.TestCase):
    def assert_optimal(self, graph, locations, budget):
        maps = distances(graph, locations)
        result = q1.search_hubs(locations, budget, maps)
        self.assertIsNotNone(result)
        assignments, cost, bound = result
        self.assertEqual(len(assignments), len(locations))
        self.assertLessEqual(len({a for a in assignments if a is not None}), budget)
        for (county, party), hub in zip(locations, assignments):
            if hub is not None:
                self.assertEqual(hub[1], party)
                self.assertIn(hub[0], maps[county])
        actual = sum(maps[county][hub[0]] for (county, _), hub in zip(locations, assignments)
                     if hub is not None)
        self.assertEqual(cost, actual)
        self.assertEqual((assignments.count(None), cost), exhaustive_hubs(graph, locations, budget, maps))
        self.assertLessEqual(bound, cost)
        self.assertGreaterEqual(bound, 0)
        return result

    def test_fewer_hubs_than_colors_maximizes_coverage(self):
        graph = line_graph(5)
        locations = [('0', 'Blue'), ('4', 'Blue'), ('2', 'Red')]
        assignments, cost, bound = self.assert_optimal(graph, locations, 1)
        self.assertEqual(assignments[2], None)
        self.assertEqual(cost, 4)
        self.assertEqual(bound, 4)

    def test_partial_coverage_tie_minimizes_travel(self):
        graph = line_graph(5)
        locations = [('0', 'Blue'), ('4', 'Blue'), ('1', 'Red'), ('2', 'Red')]
        assignments, cost, _ = self.assert_optimal(graph, locations, 1)
        self.assertEqual(assignments[:2], [None, None])
        self.assertEqual(cost, 1)

    def test_zero_budget_and_disconnected_components(self):
        graph = {'0': ['1'], '1': ['0'], '2': [], '3': []}
        locations = [('0', 'Blue'), ('1', 'Blue'), ('2', 'Blue'), ('3', 'Red')]
        self.assert_optimal(graph, locations, 0)
        self.assert_optimal(graph, locations, 1)
        self.assert_optimal(graph, locations, 2)

    def test_pairwise_bound_is_exact_for_two_starts(self):
        graph = line_graph(7)
        locations = [('0', 'Blue'), ('6', 'Blue')]
        _, cost, bound = self.assert_optimal(graph, locations, 1)
        self.assertEqual((cost, bound), (6, 6))

    def test_detailed_output_prints_initial_bound(self):
        locations = [('Washington County, UT', 'Blue'), ('Hudspeth County, TX', 'Blue'),
                     ('Fairfield County, CT', 'Red')]
        with contextlib.redirect_stdout(io.StringIO()) as output:
            q1.find_hub(locations, 2, 1, True)
        self.assertIn('Cost:\n7\nHeuristic:\n7\nPaths:', output.getvalue())
        with contextlib.redirect_stdout(io.StringIO()) as output:
            q1.find_hub(locations, 1, 1, True)
        self.assertIn('No hub assigned', output.getvalue())
        self.assertIn('Cost:\n7\nHeuristic:\n7\nPaths:', output.getvalue())

    def test_random_mixed_and_duplicate_instances(self):
        rng = random.Random(20261224)
        for i in range(60):
            graph = line_graph(5)
            locations = [(str(rng.randrange(5)), rng.choice(('Blue', 'Red')))
                         for _ in range(rng.randrange(1, 7))]
            with self.subTest(case=i, locations=locations):
                self.assert_optimal(graph, locations, rng.randrange(4))

    def test_nonzero_heuristic_gap_still_finds_optimum(self):
        graph = {'0': ['1', '2', '3', '5', '6'], '1': ['0', '4', '5'],
                 '2': ['0', '4'], '3': ['0'], '4': ['1', '2'],
                 '5': ['0', '1'], '6': ['0']}
        locations = [(c, 'Blue') for c in ('4', '3', '1', '5', '6', '5')]
        _, cost, bound = self.assert_optimal(graph, locations, 2)
        self.assertEqual((cost, bound), (5, 4))

    def test_consistency_for_feasible_group_transitions(self):
        graph = {'0': ['1', '4'], '1': ['0', '2'], '2': ['1', '3'],
                 '3': ['2', '4'], '4': ['3', '0']}
        locations = [('0', 'Blue'), ('2', 'Blue'), ('4', 'Blue'),
                     ('1', 'Red'), ('3', 'Red')]
        maps = distances(graph, locations)
        for size in range(1, len(locations) + 1):
            for state in itertools.combinations(locations, size):
                for slots in range(1, size + 1):
                    assignments, _, h = q1.search_hubs(state, slots, maps)
                    if None in assignments:
                        continue
                    first = state[0]
                    partners = [i for i in range(1, size) if state[i][1] == first[1]]
                    for count in range(len(partners) + 1):
                        for subset in itertools.combinations(partners, count):
                            group = [state[i] for i in (0, *subset)]
                            rest = [state[i] for i in range(1, size) if i not in subset]
                            remaining_assignments, _, next_h = q1.search_hubs(rest, slots - 1, maps)
                            if None in remaining_assignments:
                                continue
                            _, group_cost = exhaustive_hubs(graph, group, 1, maps)
                            self.assertLessEqual(h, group_cost + next_h)

    def test_output_without_details(self):
        locations = [('Washington County, UT', 'Blue'), ('Hudspeth County, TX', 'Blue'),
                     ('Fairfield County, CT', 'Red')]
        with contextlib.redirect_stdout(io.StringIO()) as output:
            q1.find_hub(locations, 1, 1, False)
        self.assertNotIn('Heuristic:', output.getvalue())
        self.assertEqual(output.getvalue().count('No hub assigned'), 2)
        self.assertIn('Cost: inf', output.getvalue())

    def test_empty_input(self):
        self.assertEqual(q1.search_hubs([], 0, {}), ([], 0, 0))


if __name__ == '__main__':
    unittest.main()
