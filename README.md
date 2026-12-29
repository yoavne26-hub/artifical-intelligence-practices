# Artificial Intelligence Practices

Course exercises in artificial intelligence, with implementations, written explanations, and interactive experiments. Each practice folder has its own guide, source files, and supporting material.

## Practices

| Practice | Topic | What you can explore |
| --- | --- | --- |
| [Practice 1 · Hub Search Lab](Practice_1/README.md) | A* search, shortest paths, and heuristic design | Place campaign hubs on a U.S. county graph, then replay the search state by state |
| [Practice 2 · Local Search and CSPs](Practice_2/README.md) | Hill climbing, simulated annealing, local beam search, genetic algorithms and constraint satisfaction | [Replay four searches on the same map](Practice_2/README.md#explore-hub-search-lab), draw the four-queens constraint graph, and derive the running time of AC-3 |

## Practice 1 - post-grading revision

**Official grade: 93/100.** The [revised Hub Search solution](Practice_1/revised/README.md) fixes partial coverage, reports the initial heuristic, and improves heuristic tightness and runtime. The [grading feedback](Practice_1/revised/GRADING_FEEDBACK.md) and eight reproducible benchmark results are included. The original submission and replay remain intact.

## Practice 1 at a glance

Give each starting county a party and set a hub budget. The solver finds same-party assignments that minimize the total number of county-to-county moves. In the example below, **four hubs serve ten starts in 72 moves** after 50 priority-queue removals.

[![Ten-county A* solution with Blue and Red routes, four hubs, and an optimal cost of 72 moves](Practice_1/search_visualizer/screenshots/nationwide-county-map.jpg)](Practice_1/README.md)

[Open the full practice guide](Practice_1/README.md) for setup instructions, a walkthrough of the solver and heuristics, and a longer replay.

## Practice 2 at a glance

What happens if the Blue hub moves from San Diego to Denver? On the same ten-county map, that move would add ten county changes. Simulated annealing rejects it. The next move cuts the cost from **113 to 83**, and the run finishes at **72**, matching the A* solution above.

[![A dashed amber arrow shows the rejected move to Denver. The solid lines show the routes that stay in use.](Practice_2/search_visualizer/nationwide-proposal.png)](Practice_2/README.md#explore-hub-search-lab)

[Download Hub Search Lab](https://github.com/yoavne26-hub/artifical-intelligence-practices/raw/refs/heads/main/Practice_2/search_visualizer/Hub_Search_Lab.html) and open the HTML file offline. Select **Nationwide mix**, **Simulated annealing** and seed **42** to replay the example. The [Practice 2 guide](Practice_2/README.md) covers all four local searches and links to the [Python solver](Practice_2/hub_search/q1.py) and [written answers in Hebrew](Practice_2/hub_search/answers.pdf).
