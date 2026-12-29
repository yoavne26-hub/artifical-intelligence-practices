# Choosing initial campaign hubs

**Recommendation for the first prototype.** Cover each required party and connected component first. Place spare hubs at campaign locations sampled with probability proportional to their current squared distance to service. This gave the lowest average starting cost and the fewest accepted hill-climbing moves. Linear distance weighting was almost as good. Both methods tied on the 64 new scenarios after five restarts.

## Results

The study used the [Practice 2 county graph](../adjacency.csv), 72 scenarios and 20 batches per scenario. Each batch used one initial climb and five restarts. That gives 8,640 starts and 1,440 best-of-six results per strategy. The main comparison includes duplicate draws. The separate diversity test below measures retries.

| Where we start | Mean starting cost | Mean improving moves per climb | Single climb reached optimum | Best of six reached optimum |
| --- | ---: | ---: | ---: | ---: |
| Random eligible county | 162.85 | 3.77 | 86.49% | 1,360 / 1,440 |
| Random campaign site | 59.17 | 1.75 | 88.91% | 1,430 / 1,440 |
| Campaign site weighted by D | 49.51 | 1.55 | 89.44% | 1,439 / 1,440 |
| Campaign site weighted by D² | 47.00 | 1.44 | 89.55% | 1,437 / 1,440 |

D² reduced starting cost by 20.6% relative to uniform campaign sampling. Its two extra best-of-six misses relative to D occurred in the earlier Practice 1 fixtures. On the 64 new cases, both reached the reference optimum in 1,279 of 1,280 batches. The evidence for better starting placements is stronger than the evidence for a final winner. Accepted moves measure search steps, not runtime.

**When weighting matters.** In 11 scenarios, the minimum coverage requirement used every hub. All three campaign-based methods then made identical draws. In the 61 scenarios with spare capacity, the average starting costs were 52.74 for uniform campaign placement, 41.34 for D and 38.38 for D².

## How a draw works

Start with one hub per selected party-component group, chosen uniformly from that group's campaign locations. For each remaining slot:

1. For each campaign location i, compute D(i), its shortest distance to the nearest reachable hub of its own party.
2. Give the location weight D(i)². Divide by the sum of weights to obtain the probability. Draw a site and add its labeled hub.
3. Recompute the distances before placing another hub. If every weight is zero, sample unused eligible sites without replacement until the hub budget or available sites run out. This edge case did not occur in the test suite.

The score always sums the original distances. Squaring affects only the sampling probabilities. Arthur and Vassilvitskii describe [D² sampling and the generalization to other powers](https://www.cs.columbia.edu/~verma/classes/uml/ref/clustering_kmean_plusplus_arthur_vassilvitskii.pdf) in sections 2 and 5. The party restrictions and group-first rule are adaptations. This study makes no approximation guarantee.

### A four-county example

Suppose Blue starts at Washington County, UT and Hudspeth County, TX, and Red starts at Fairfield County, CT and New Haven County, CT. Fix the first Blue and Red hubs at Washington and Fairfield. One slot remains. Hudspeth is seven county changes from its hub and New Haven is one from its hub.

| Rule | Chance of picking Hudspeth | Chance of picking New Haven | Expected total cost after this draw |
| --- | ---: | ---: | ---: |
| Uniform among remaining campaigns | 50% | 50% | 4.00 |
| D | 87.5% | 12.5% | 1.75 |
| D² | 98% | 2% | 1.12 |

Putting the third hub in Hudspeth leaves New Haven one step away. Choosing New Haven leaves Hudspeth seven steps away. This explains why weighting can help. It does not account for the full benefit a new hub could give several nearby locations.

## Keeping multiple starts distinct

We also tested drawing at most 3m candidates for a pool of size m, keeping distinct placements in order of appearance until the pool is full.

| D² starting pool | Raw mean distinct | With bounded retries |
| --- | ---: | ---: |
| 3 placements for beam search | 2.85 | 2.97 |
| 10 placements for the genetic algorithm | 8.42 | 9.77 |

The handout example permits only two distinct starts when restricted to input counties, so unlimited resampling can hang. If retries run out, try legal adjacent relocations for diversity, then allow repeats when needed. This fallback is a proposal. Only the initial pools were measured for beam search and the genetic algorithm. The study did not run either solver or simulated annealing.

## Reproduce the comparison

From the Practices repository root, run the following command with Python 3.10 or later. The study uses the standard library and the local Practice 1 files.

```sh
python3 -B Practice_2/research/initialization.py
```

[The study script](initialization.py) uses seed 20261224. It evaluates the eight [previous fixtures](../../Practice_1/revised/benchmark_results.csv) and 64 additional cases. The new cases cross four geographic patterns, two input sizes (8 and 10), two party configurations (all Blue or evenly split), and four hub counts (2 to 5). Locations are drawn afresh per case. Patterns are nationwide, within four edges of a center, two clusters with centers at least 20 edges apart, and a regional group with one distant outlier.

Each method covers the same groups first. The broad random baseline samples eligible counties within the connected mainland graph of 3,109 counties. The single scarce case serves the larger party. All other cases allow full coverage. The study uses distinct campaign counties in one component. It does not test duplicate inputs, disconnected groups or the hidden grader cases.

Each climb chooses a strict best improvement among adjacent moves, campaign-site replacements and graph medians. Ties are deterministic. The [revised A* solver](../../Practice_1/revised/q1.py) supplies the benchmark optimum and never chooses a starting placement or a local move. An optimum hit means matching both coverage and travel cost. The batches reuse scenarios, so 1,440 batches do not represent 1,440 independent maps.
