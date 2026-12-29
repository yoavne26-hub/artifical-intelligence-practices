"""Check the offline engine against the unmodified Python submission. Requires Node.js."""

import json
from pathlib import Path
import random
import re
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from hub_search import q1

GRAPH = q1.load_county_graph()
SITES = sorted(GRAPH)
NATION = ["San Diego County, CA", "King County, WA", "Miami-Dade County, FL",
          "Cook County, IL", "Harris County, TX", "Maricopa County, AZ",
          "Denver County, CO", "Suffolk County, MA", "Fulton County, GA",
          "Philadelphia County, PA"]


def mixed(points, colors):
    return [(v, "Blue" if c == "B" else "Red") for v, c in zip(points, colors)]


def cases():
    handout = mixed(["Washington County, UT", "Hudspeth County, TX", "Fairfield County, CT"], "BBR")
    nationwide = mixed(NATION, "BBRRBBBRRR")
    for seed in (0, 21, 42, 311, 4294967295):
        yield nationwide, 4, seed
    yield handout, 2, 1
    yield handout, 1, 12
    yield handout, 2, 7
    yield handout, 1, 7
    yield mixed(["Pope County, MN", "King County, WA", "Foster County, ND", "Cross County, AR",
                 "Mason County, KY", "Cooper County, MO", "Bannock County, ID", "Pennington County, SD",
                 "Sanilac County, MI", "Gray County, TX"], "BBRBBRRBBR"), 4, 342601
    yield mixed(["Washington County, UT", "Hudspeth County, TX", "Apache County, AZ", "Kane County, UT",
                 "San Juan County, UT", "Otero County, NM", "Lincoln County, NM", "McKinley County, NM"],
                "BBBBBBBB"), 3, 16
    yield mixed(["Hawaii County, HI", "Denali Borough, AK", "Anchorage Municipality, AK",
                 "Boulder County, CO", "Denver County, CO", "Adams County, CO"], "RBBRRB"), 4, 83
    yield [handout[0]] * 2 + [(handout[0][0], "Red")], 5, 29
    yield mixed(["Guam, GU", "Honolulu County, HI", "Denver County, CO"], "BRR"), 2, 7
    yield [("Guam, GU", "Blue")], 5, 55
    yield mixed(["Maui County, HI", "Kalawao County, HI"], "BB"), 2, 99
    rng = random.Random(13872)
    for i in range(20):
        sites = rng.sample(SITES, 6 + i % 5)
        yield mixed(sites, rng.choices("BR", k=len(sites))), 1 + i % 5, rng.randrange(2**32)


def browser_results(fixtures):
    # Evaluate the same local files used in the browser with no web server.
    script = """
const fs = require("node:fs");
const files = ["graph.js", "engine.js"].map(x => fs.readFileSync(x, "utf8"));
const lab = Function(files.join("\\n") + "\\nreturn Lab;")();
const cases = JSON.parse(fs.readFileSync(0, "utf8"));
const result = cases.map(args => {
  const s = lab.scenario(...args);
  const methods = ['anneal', 'beam', 'genetic', 'hill'].map(name => {
    const frames = s.runs[name];
    const last = frames.at(-1);
    return {state:last.state, cost:last.cost, paths:s.routes(last.state).map(r=>r.path),
            costs:frames.map(f=>f.cost), best:frames.map(f=>f.best),
            proposals:frames.slice(1,11).map(f=>[f.from,f.to,f.delta,f.temp,f.prob,f.kind==='accept']),
            pools:frames.slice(1,11).filter(f=>f.pool).map(f=>f.pool)};
  });
  return {methods,optimal:s.optimal,served:s.served};
});
console.log(JSON.stringify(result));
"""
    return json.loads(subprocess.check_output(["node", "-e", script], cwd=HERE, text=True,
                                              input=json.dumps(fixtures), timeout=90))


def encoded(hub):
    return SITES.index(hub[0]) * 2 + int(hub[1] == "Red")


def encode_pool(states):
    return [list(map(encoded, state)) for state in states]


class ReplayTests(unittest.TestCase):
    def test_offline_file_is_current(self):
        portable = (HERE / "Hub_Search_Lab.html").read_text(encoding="utf-8")
        self.assertNotRegex(portable, r'<script\s+src=|<link\s+rel="stylesheet"')
        scripts = re.findall(r"<script>(.*?)</script>", portable, re.S)
        names = ["graph.js", "atlas.js", "engine.js", "map.js", "app.js"]
        self.assertEqual(len(scripts), len(names))
        for script, name in zip(scripts, names):
            self.assertTrue(script == (HERE / name).read_text(encoding="utf-8"), f"Rebuild {name}")
        for name in ("style.css", "font.css"):
            self.assertTrue((HERE / name).read_text(encoding="utf-8") in portable, f"Rebuild {name}")
        subprocess.run(["node", "--check"], input="\n".join(scripts), check=True, text=True, timeout=10)

    def test_python_parity(self):
        fixtures = list(cases())
        results = browser_results(fixtures)
        self.assertEqual(len(results), len(fixtures))
        for (loc, k, seed), result in zip(fixtures, results):
            problem = q1.Problem(GRAPH, loc, k)
            self.assertEqual(len(result["methods"]), 4)
            self.assertEqual(result['optimal'], problem.cost(q1.astar(problem)[0]))
            self.assertEqual(result['served'], len(problem.active))
            for method, replay in enumerate(result['methods'], 2):
                with self.subTest(method=method, seed=seed, hubs=k):
                    state, detail = q1.solve(problem, method, random.Random(seed))
                    self.assertEqual(replay["state"], list(map(encoded, state)))
                    self.assertEqual(replay["cost"], problem.cost(state))
                    assignments = problem.assignments(state)
                    paths = [problem.path(v, hub[0]) if hub else []
                             for (v, _), hub in zip(loc, assignments)]
                    self.assertEqual(replay['paths'], paths)
                    running = float("inf")
                    for score, best in zip(replay["costs"], replay["best"]):
                        running = min(running, score)
                        self.assertEqual(best, running)
                        self.assertGreaterEqual(score, result["optimal"])
                    if method == 2:
                        self.assertEqual(len(replay["proposals"]), len(detail))
                        self.assertLessEqual(len(replay["costs"]), 201)
                        for got, (a, b, delta, t, p, accepted) in zip(replay["proposals"], detail):
                            self.assertEqual(got[:3], [encoded(a), encoded(b), delta])
                            self.assertAlmostEqual(got[3], t)
                            self.assertAlmostEqual(got[4], p)
                            self.assertEqual(got[5], accepted)
                    elif method == 3:
                        self.assertEqual(replay["pools"], [encode_pool(x) for x in detail])
                    elif method == 4:
                        self.assertEqual(replay["pools"][0], encode_pool(detail))


if __name__ == "__main__":
    unittest.main()
