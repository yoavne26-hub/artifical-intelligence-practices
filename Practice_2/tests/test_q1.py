"""Behavior tests for the standalone Practice 2 module."""
import contextlib
import inspect
import io
import itertools
import math
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from hub_search import q1
W = ("Washington County, UT", "Blue")
H = ("Hudspeth County, TX", "Blue")
F = ("Fairfield County, CT", "Red")
N = ("New Haven County, CT", "Red")
EXAMPLE = [W, H, F]
STAR = {"A": ["X"], "B": ["X"], "C": ["X"], "X": ["A", "B", "C"], "Z": []}
LEAVES = [(c, "Blue") for c in "ABC"]


def line(n):
    return {str(i): [str(j) for j in (i - 1, i + 1) if 0 <= j < n] for i in range(n)}


class CoreTests(unittest.TestCase):
    def test_loader_keeps_isolates_adds_reverse_and_drops_loops(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "adjacency.csv"
            path.write_text('"A, US",B\n"A, US",B\nZ,Z\n', encoding="utf-8-sig")
            graph = q1.load_county_graph(path)
            self.assertEqual(graph, {"A, US": ["B"], "B": ["A, US"], "Z": []})

    def test_real_counties_and_non_input_hub(self):
        graph = q1.load_county_graph()
        self.assertEqual(len(graph), 3234)
        self.assertIn("Becker County, MN", graph["Otter Tail County, MN"])
        self.assertIn("Blue Earth County, MN", graph["Watonwan County, MN"])
        self.assertEqual(graph["Guam, GU"], [])
        problem = q1.Problem(graph, EXAMPLE, 2)
        self.assertEqual(problem.cost((("McKinley County, NM", "Blue"), F)), 9)
        self.assertEqual(problem.cost((("Apache County, AZ", "Blue"), F)), 7)

    def test_closest_compatible_tie_and_duplicate_inputs(self):
        red = ("X", "Red")
        cases = [LEAVES[2], red, LEAVES[2], LEAVES[1]]
        problem = q1.Problem(STAR, cases, 3)
        state = (LEAVES[0], LEAVES[1], red)
        self.assertEqual(problem.assignments(state), (LEAVES[0], red, LEAVES[0], LEAVES[1]))
        self.assertEqual(problem.cost(state), 4)
        self.assertEqual(problem.path("C", "A"), ["C", "X", "A"])
        self.assertEqual(problem.path("X", "X"), ["X"])

    def test_transfers_only_spare_hubs(self):
        problem = q1.Problem(q1.load_county_graph(), [W, H, F, N], 3)
        before = tuple(sorted((W, F, N)))
        after = tuple(sorted((W, H, F)))
        self.assertIn(after, problem.neighbors(before))
        self.assertEqual((problem.cost(before), problem.cost(after)), (7, 1))
        self.assertTrue(all(W in s or H in s or any(p == "Blue" for _, p in s)
                            for s in problem.neighbors(before)))

    def test_median_jump_and_canonical_neighbors(self):
        graph = line(7)
        starts = [(str(v), "Blue") for v in (0, 4, 6)]
        problem = q1.Problem(graph, starts, 1)
        state = (("0", "Blue"),)
        self.assertEqual(problem.median((0, 1, 2)), ("4", "Blue"))
        moves = problem.neighbors(state)
        self.assertEqual(set(moves), {((v, "Blue"),) for v in ("1", "4", "6")})
        self.assertEqual(len(moves), len(set(moves)))

    def test_median_move_can_account_for_a_neighboring_group(self):
        # A-X-Y-B with another branch Y-Z-W-C. The middle county Y
        # is neither a demand site nor adjacent to the hub A.
        graph = {"A": ["X"], "X": ["A","Y"], "Y": ["X","B","Z"],
                 "B": ["Y"], "Z": ["Y","W"], "W": ["Z","C"], "C": ["W"]}
        a, b, c, y = [(x, "Blue") for x in "ABCY"]
        problem = q1.Problem(graph, [a,b,c], 2)
        self.assertIn((c, y), problem.neighbors((a, c)))

    def test_protect_components_with_mixed_colors(self):
        starts = LEAVES + [("A", "Red"), ("Z", "Blue")]
        problem = q1.Problem(STAR, starts, 3)
        for state in problem.initial_pool(10, random.Random(4)):
            self.assertEqual(len(set(state)), 3)
            for candidate in [state, *problem.neighbors(state)]:
                self.assertNotIn(None, problem.assignments(candidate))
                self.assertIn(("Z", "Blue"), candidate)

    def test_scarce_groups_rank_by_count_then_travel(self):
        starts = LEAVES + [("Z", "Blue")] * 3
        problem = q1.Problem(STAR, starts, 1)
        state = problem.initial_state(random.Random(3), 2)
        self.assertEqual(problem.assignments(state), (None,) * 3 + (("Z", "Blue"),) * 3)
        self.assertEqual(problem.cost(state), 0)

    def test_no_coverage_or_exhausted_pool(self):
        for loc, k, expected in [([], 4, ()), (LEAVES, 0, ()),
                                  ([("Z", "Red")], 5, (("Z", "Red"),))]:
            problem = q1.Problem(STAR, loc, k)
            self.assertEqual(list(problem.initial_pool(10, random.Random(3))), [expected] * 10)
            self.assertFalse(problem.neighbors(expected))
            self.assertEqual(problem.cost(expected), 0)

    def test_zero_weight_fills_distinct_requested_hubs(self):
        problem = q1.Problem(STAR, [LEAVES[0]] * 3, 3)
        state = problem.initial_state(random.Random(1), 2)
        self.assertIn(LEAVES[0], state)
        self.assertEqual(len(set(state)), 3)
        self.assertEqual(problem.cost(state), 0)

    def test_pool_expands_past_campaign_only_starts(self):
        problem = q1.Problem(STAR, [LEAVES[0]], 1)
        pool = problem.initial_pool(3, random.Random(8))
        self.assertEqual(len(set(pool)), 3)
        self.assertEqual(pool, problem.initial_pool(3, random.Random(8)))


def exhaustive(graph, locations, budget):
    """Independent tiny-graph oracle. Floyd-Warshall, then all labeled hub sets."""
    distances = {(v, w): 0 if v == w else 1 if w in graph[v] else math.inf
                 for v in graph for w in graph}
    for mid in graph:
        for a in graph:
            for b in graph:
                distances[a, b] = min(distances[a, b], distances[a, mid] + distances[mid, b])
    options = list(itertools.product(graph, sorted({p for _, p in locations})))
    best = (len(locations), 0)
    for hubs in itertools.combinations(options, min(budget, len(options))):
        costs = [min((distances[v, h] for h, color in hubs if color == p), default=math.inf)
                 for v, p in locations]
        best = min(best, (costs.count(math.inf), sum(c for c in costs if math.isfinite(c))))
    return best


class AStarTests(unittest.TestCase):
    def test_example_and_scarce_hubs(self):
        graph = q1.load_county_graph()
        for budget, missing in [(2, 0), (1, 1)]:
            problem = q1.Problem(graph, EXAMPLE, budget)
            state, initial = q1.astar(problem)
            self.assertEqual((initial, problem.cost(state)), (7, 7))
            self.assertEqual(problem.assignments(state).count(None), missing)

    def test_against_independent_hub_enumeration(self):
        rng = random.Random(20261224)
        for _ in range(100):
            graph = {str(i): [] for i in range(rng.randint(2, 6))}
            for a, b in itertools.combinations(graph, 2):
                if rng.random() < 0.45:
                    graph[a].append(b)
                    graph[b].append(a)
            loc = [(rng.choice(list(graph)), rng.choice(("Blue", "Red")))
                   for _ in range(rng.randrange(1, 8))]
            budget = rng.randrange(6)
            problem = q1.Problem(graph, loc, budget)
            state, initial = q1.astar(problem)
            with self.subTest(loc=loc, budget=budget):
                self.assertEqual(len(set(state)), problem.target)
                score = (problem.assignments(state).count(None), problem.cost(state))
                self.assertEqual(score, exhaustive(graph, loc, budget))
                self.assertTrue(0 <= initial <= score[1])

    def test_optimum_can_exceed_the_heuristic(self):
        graph = {'0': ['1', '2', '3', '5', '6'], '1': ['0', '4', '5'],
                 '2': ['0', '4'], '3': ['0'], '4': ['1', '2'],
                 '5': ['0', '1'], '6': ['0']}
        problem = q1.Problem(graph, [(x, "Blue") for x in "431565"], 2)
        state, initial = q1.astar(problem)
        self.assertEqual((initial, problem.cost(state)), (4, 5))

    def test_best_county_can_be_outside_the_inputs(self):
        problem = q1.Problem(STAR, LEAVES, 1)
        state, _ = q1.astar(problem)
        self.assertEqual(state, (("X", "Blue"),))
        self.assertEqual(problem.cost(state), 3)


class Landscape:
    """Small directed graph of placements with specified costs and starts."""
    def __init__(self, costs, edges, starts):
        self.cost = costs.__getitem__
        self.edges = edges
        self.starts = list(starts)
        self.visits = []

    def initial_state(self, rng, power):
        return self.starts.pop(0)

    def initial_pool(self, size, rng):
        return self.starts[:size]

    def neighbors(self, state, *, include_adjacent=True):
        self.visits.append(state)
        return self.edges.get(state, [])


class LocalSearchTests(unittest.TestCase):
    def test_annealing_proposes_campaign_sites_and_medians_first(self):
        starts = [(str(i), "Blue") for i in (0, 4, 6)]
        problem = q1.Problem(line(7), starts, 1)
        state = (starts[0],)
        self.assertEqual(problem.neighbors(state, include_adjacent=False),
                         [(starts[1],), (starts[2],)])
        # A non-campaign county remains eligible when it is a median.
        star = q1.Problem(STAR, LEAVES, 1)
        self.assertIn((("X", "Blue"),),
                      star.neighbors((LEAVES[0],), include_adjacent=False))
        with patch.object(problem, 'initial_state', return_value=state):
            _, trace = q1.anneal(problem, random.Random(1))
        self.assertEqual(len(trace), 10)
        self.assertTrue(all(move[1] in starts for move in trace))

    def test_annealing_uses_adjacent_moves_when_no_other_site_exists(self):
        start, other = ("0", "Blue"), ("1", "Blue")
        problem = q1.Problem(line(2), [start], 1)
        state, trace = q1.anneal(problem, random.Random(7))
        self.assertEqual(trace[0][:3], (start, other, 1))
        self.assertEqual(len(trace), 10)
        self.assertEqual(state, (start,))

    def test_five_restarts_keep_first_winner_and_stop_on_tie(self):
        costs = dict(a=8, b=6, c=4, d=4, e=2, f=5)
        problem = Landscape(costs, dict(a=['b','c'], c=['d'], d=['e']), 'afffff')
        best, trace = q1.hill_climb(problem, random.Random(6))
        self.assertEqual(best, 'c')
        self.assertFalse(trace)
        self.assertEqual(problem.visits, list('acfffff'))

    def test_annealing_uses_current_cost_not_the_best_so_far(self):
        # The first uphill move is accepted, then a far more costly one is rejected.
        a, b, c = ((x, 'Blue') for x in 'ABC')
        x, y, z = (a,), (b,), (c,)
        problem = Landscape({x: 3, y: 4, z: 10000}, {x: [y], y: [z]}, [x])
        rng = random.Random(1)
        with patch.object(rng, 'random', return_value=0.25):
            state, actions = q1.anneal(problem, rng)
        self.assertEqual(len(problem.visits), 200)
        self.assertEqual(len(actions), 10)
        self.assertEqual(state, y)
        self.assertEqual(actions[0][:3], (a, b, 1))
        self.assertAlmostEqual(actions[0][4], math.exp(-1 / actions[0][3]))
        self.assertAlmostEqual(actions[0][4], math.exp(-1))
        self.assertTrue(actions[0][5])
        self.assertEqual(actions[1][:3], (b, c, 9996))
        self.assertFalse(actions[1][5])
        self.assertEqual(actions[2][0], b)
        self.assertGreater(actions[0][3], actions[-1][3])

    def test_annealing_temperature_at_first_and_last_proposal(self):
        # Reject every uphill move so all 200 proposals have delta = 1.
        x, y = (((v, "Blue"),) for v in "XY")
        problem = Landscape({x: 0, y: 1}, {x: [y]}, [x])
        rng = random.Random(17)
        with patch.object(rng, 'random', return_value=0.99), \
                patch.object(q1.math, 'exp', wraps=math.exp) as exponential:
            state, _ = q1.anneal(problem, rng)
        self.assertEqual(state, x)
        self.assertEqual(exponential.call_count, 200)
        for step, call in enumerate(exponential.call_args_list):
            self.assertAlmostEqual(call.args[0], -1 / 0.01 ** (step / 199))

    def test_annealing_accepts_improvements_and_equal_cost(self):
        x, y, z = (((v, "Red"),) for v in 'XYZ')
        problem = Landscape({x: 5, y: 4, z: 4}, {x: [y], y: [z]}, [x])
        state, actions = q1.anneal(problem, random.Random(31))
        self.assertEqual(state, z)
        self.assertEqual([a[4:] for a in actions], [(1, True), (1, True)])

    def test_beam_all_winners_can_come_from_one_parent(self):
        costs = dict(a=8, b=9, c=7, d=2, e=1, f=3, g=4, h=5)
        edges = dict(a=['d','e','f'], b=['g'], c=['h'], d=['a'], e=['b'], f=['c'])
        problem = Landscape(costs, edges, 'abc')
        state, bags = q1.local_beam(problem, random.Random(7))
        self.assertEqual(state, 'e')
        self.assertEqual(len(bags), 10)
        self.assertEqual(bags[0], ('e', 'd', 'f'))
        self.assertEqual(bags[1], ('c', 'a', 'b'))
        self.assertEqual(bags[0], bags[2])

    def test_beam_small_real_pool_and_no_fake_steps(self):
        problem = q1.Problem(line(2), [('0','Blue')], 1)
        state, bags = q1.local_beam(problem, random.Random(3))
        self.assertEqual(problem.cost(state), 0)
        self.assertEqual([len(bag) for bag in bags], [3] * 10)
        fixed = q1.Problem(STAR, [('Z','Blue')], 1)
        for solve in (q1.anneal, q1.local_beam):
            _, trace = solve(fixed, random.Random(1))
            self.assertFalse(trace)

    def test_beam_returns_final_bag_even_when_an_earlier_bag_was_cheaper(self):
        problem = Landscape(dict(a=7, b=8, c=9, d=1, e=5, f=6, g=3, h=4, i=8),
                            dict(a=['d','e','f'], d=['g','h','i']), 'abc')
        state, bags = q1.local_beam(problem, random.Random(9))
        self.assertEqual(bags, (('d', 'e', 'f'), ('g', 'h', 'i')))
        self.assertEqual(state, 'g')


class GeneticTests(unittest.TestCase):
    def test_mutation_comparison_uses_the_same_initial_population(self):
        # With identical parents and one hub, only mutation can change the site.
        problem = q1.Problem(STAR, LEAVES, 1)
        parents = [(LEAVES[0],)] * 10
        with patch.object(problem, "initial_pool", return_value=parents):
            _, unchanged = q1.genetic(problem, random.Random(7), mutation_rate=0)
            _, mutated = q1.genetic(problem, random.Random(7), mutation_rate=1)
        self.assertEqual(unchanged, tuple(parents))
        self.assertTrue(all(state != parents[0] for state in mutated))

    def test_fitness_handles_equal_costs_and_zero(self):
        problem = Landscape(dict(a=0, b=1, c=0, d=2), {}, [])
        self.assertEqual(q1.fitness_weights(problem, "abcd"), [1, 1/4, 1, 1/9])
        self.assertEqual(q1.fitness_weights(problem, "ddd"), [1, 1, 1])

    def test_genetic_winner_is_from_the_final_population(self):
        problem = Landscape(dict(a=1, b=2, c=3), {}, ['a'] * 10)
        children = ('b',) * 5 + ('c',) * 5
        with patch.object(q1, 'next_generation', return_value=children) as evolve:
            winner, first = q1.genetic(problem, random.Random(3))
        self.assertEqual(winner, 'b')
        self.assertEqual(first, children)
        self.assertEqual(evolve.call_count, 30)

    def test_crossover_mixed_allocations_and_duplicate_repair(self):
        loc = [(str(i), 'Blue' if i < 3 else 'Red') for i in range(6)]
        problem = q1.Problem(line(6), loc, 4)
        a, b = tuple(loc[:4]), (loc[0], *loc[3:])
        offspring = set()
        for i in range(80):
            child = q1.crossover(problem, a, b, random.Random(i))
            self.assertEqual(tuple(sorted(set(child))), child)
            self.assertEqual(len(child), 4)
            self.assertTrue(set(child) <= set(a+b))
            self.assertNotIn(None, problem.assignments(child))
            offspring.add(child)
        self.assertTrue(offspring - {a, b})
        self.assertEqual(q1.crossover(problem, a, a, random.Random(5)), a)

    def test_generation_one_is_a_real_replayable_snapshot(self):
        problem = q1.Problem(line(9), [(str(i), 'Blue') for i in (0, 1, 3, 4, 7, 8)], 2)
        rng = random.Random(10)
        population = problem.initial_pool(10, rng)
        first = q1.next_generation(problem, population, rng)
        self.assertEqual(len(first), 10)
        self.assertNotEqual(tuple(population), first)
        result, snapshot = q1.genetic(problem, random.Random(10))
        self.assertEqual(snapshot, first)
        self.assertEqual(len(result), 2)
        self.assertTrue(all(len(set(s)) == 2 for s in snapshot))

    def test_mutation_can_introduce_a_new_county(self):
        problem = q1.Problem(STAR, LEAVES, 1)
        parents = [(LEAVES[0],)] * 10
        children = [child for seed in range(40)
                    for child in q1.next_generation(problem, parents, random.Random(seed))]
        self.assertIn((("X", "Blue"),), children)
        self.assertIn(parents[0], children)

    def test_mutation_favors_better_sites_without_removing_randomness(self):
        problem = q1.Problem(STAR, LEAVES, 1)
        population = [(LEAVES[0],)] * 10
        outcomes = [s for seed in range(120)
                    for s in q1.next_generation(problem, population, random.Random(seed))
                    if s != population[0]]
        central = outcomes.count((("X", "Blue"),))
        self.assertGreater(central, len(outcomes) / 2)
        self.assertLess(central, len(outcomes))

    def test_saturated_and_empty_always_have_ten_offspring(self):
        for loc in ([("Z","Red")], []):
            problem = q1.Problem(STAR, loc, 5)
            state, first = q1.genetic(problem, random.Random(2))
            self.assertEqual(first, (tuple(loc),)*10)
            self.assertEqual(problem.cost(state), 0)


def output(locations, count, method, detailed, seed=21):
    stream = io.StringIO()
    old = random.getstate()
    try:
        random.seed(seed)
        with contextlib.redirect_stdout(stream):
            q1.find_hub(locations, count, method, detailed)
    finally:
        random.setstate(old)
    return stream.getvalue()


class PublicTests(unittest.TestCase):
    def test_method_numbers_from_december_27(self):
        for method, name in enumerate(('astar', 'anneal', 'local_beam', 'genetic', 'hill_climb'), 1):
            with self.subTest(method=method), patch.object(q1, name, return_value=('state', ())) as fn:
                graph = q1.Problem(STAR, LEAVES, 1)
                rng = random.Random(15)
                self.assertEqual(q1.solve(graph, method, rng), ('state', ()))
                fn.assert_called_once_with(graph, *(() if method == 1 else (rng,)))

    def test_public_entry_point_never_sets_a_seed(self):
        with patch.object(q1.random, 'seed', side_effect=AssertionError('fixed seed')), \
                contextlib.redirect_stdout(io.StringIO()):
            for method in range(2, 6):
                q1.find_hub(EXAMPLE, 2, method, False)

    def test_signature(self):
        self.assertEqual(list(inspect.signature(q1.find_hub).parameters),
                         ['locations', 'hub_number', 'search_method', 'detail_output'])

    def test_exact_output_for_one_county_two_parties(self):
        loc = [F, (F[0], 'Blue'), F]
        text = output(loc, 2, 1, True)
        self.assertEqual(text, '''Hubs:
{Fairfield County, CT (B) ; Fairfield County, CT (R)}
Assignments:
{Fairfield County, CT (R) ; Fairfield County, CT (B) ; Fairfield County, CT (R)}
Cost:
0
Heuristic:
0
Paths:
{Fairfield County, CT}
Cost: 0
{Fairfield County, CT}
Cost: 0
{Fairfield County, CT}
Cost: 0
''')

    def test_all_output_modes_and_trace_lengths(self):
        for method, heading, count in [(1,'Heuristic:',1), (2,'Actions:',10), (3,'Beam:',40),
                                       (4,'Population:',10), (5,None,0)]:
            with self.subTest(method=method):
                plain = output(EXAMPLE, 2, method, False)
                verbose = output(EXAMPLE, 2, method, True)
                intro, paths = plain.split("Paths:\n")
                self.assertEqual(len(intro.splitlines()), 6)
                self.assertIn(" -> ", paths)
                self.assertEqual(paths.count("Cost: "), 3)
                if method == 5:
                    self.assertEqual(plain, verbose)
                    continue
                header, raw = verbose.split(heading + "\n")
                detail, routes = raw.split("Paths:\n")
                self.assertEqual((header, routes), (intro, paths))
                self.assertEqual(len(detail.splitlines()), count)
                if method == 1:
                    self.assertEqual(detail, "7\n")
                lines = detail.splitlines()
                if method == 2:
                    for i, action in enumerate(lines, 1):
                        self.assertTrue(action.startswith(f"t={i}, T="))
                        self.assertIn("action: replace ", action)
                        self.assertIn("cost change: ", action)
                        self.assertIn("probability: ", action)
                if method == 3:
                    for i in range(10):
                        self.assertEqual(lines[4*i], f"Step {i+1}:")
                        for placement in lines[4*i+1:4*i+4]:
                            self.assertRegex(placement, r"^\s*\{.+\} cost: \d+$")
                if method == 4:
                    for i, placement in enumerate(lines, 1):
                        self.assertTrue(placement.startswith(f"{i}. {{"))
                        self.assertIn("} cost: ", placement)

    def test_partial_coverage_and_no_spurious_diagnostics(self):
        for method in range(1, 6):
            plain = output(EXAMPLE, 1, method, False)
            self.assertEqual(plain.count("No hub assigned"), 2)
            self.assertIn("No hub assigned}\nCost:\n7\nPaths:", plain)
            self.assertTrue(plain.endswith("No hub assigned\n"))
            self.assertNotIn("Cost: inf", plain)
            self.assertIn("Paths:\nNo hub assigned\n{", output([F, W, H], 1, method, True))

    def test_no_legal_moves_keep_real_output(self):
        for method in range(1, 6):
            text = output([("Guam, GU","Blue")], 5, method, True)
            self.assertIn("Hubs:\n{Guam, GU (B)}\n", text)
            self.assertTrue(text.endswith("Paths:\n{Guam, GU}\nCost: 0\n"))
            if method in (2, 3):
                heading = "Actions:" if method == 2 else "Beam:"
                self.assertIn(heading + "\nPaths:\n", text)
            self.assertEqual(output([], 0, method, False),
                             "Hubs:\n{}\nAssignments:\n{}\nCost:\n0\nPaths:\n")

    def test_local_methods_do_not_use_astar(self):
        with patch.object(q1, "astar", side_effect=AssertionError('A* fallback')):
            for method in range(2, 6):
                self.assertIn("Paths:\n", output(EXAMPLE, 2, method, False))

    def test_isolated_submission_and_different_working_directory(self):
        with tempfile.TemporaryDirectory() as td:
            module = Path(td) / 'submission'
            module.mkdir()
            shutil.copyfile(HERE / 'hub_search' / 'q1.py', module / 'q1.py')
            shutil.copyfile(HERE / 'adjacency.csv', module / 'adjacency.csv')
            script = ("import sys; sys.path.insert(0, 'submission'); import q1; "
                      "q1.find_hub([('Fairfield County, CT','Red')],1,2,False)")
            proc = subprocess.run([sys.executable, '-B', '-I', '-c', script], cwd=td,
                                  text=True, capture_output=True, check=True, timeout=10)
            self.assertTrue(proc.stdout.startswith("Hubs:\n{Fairfield County, CT (R)}\n"))
            self.assertEqual(proc.stderr, "")


if __name__ == "__main__":
    unittest.main()
