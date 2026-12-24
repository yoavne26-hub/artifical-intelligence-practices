#set document(date: none, title: "Problem Set 2 - Foundations of Artificial Intelligence")
#set page(paper: "a4", margin: (top: 2.2cm, bottom: 2.2cm, left: 2.35cm, right: 2.35cm))
#set text(font: "Arial", size: 11pt, lang: "en", dir: ltr)
#set par(leading: 0.6em, spacing: 0.72em, first-line-indent: 0.35cm)
#set heading(numbering: none)
#show heading.where(level: 1): it => {
  set text(size: 17pt, weight: "bold")
  block(above: 0.9em, below: 0.6em, sticky: true)[#it.body]
}
#show heading.where(level: 2): it => {
  set text(size: 12pt, weight: "bold")
  block(above: 0.95em, below: 0.55em, sticky: true)[#pad(left: 0.3cm)[#it.body]]
}
#let formula(body) = block(width: 100%, above: 0.4em, below: 0.65em)[#align(center)[#body]]

#block(above: 0.45cm, below: 0.45cm)[
  #text(size: 23pt, weight: "bold")[Problem Set 2]
  #linebreak()
  #text(size: 11pt)[Foundations of Artificial Intelligence (364-1-1441)]
]

= Question 1 - Choosing campaign hubs

== 1.1 The cost of a placement

Each move to an adjacent county costs one, so I used breadth-first search (BFS) from each starting county to find the shortest paths. I assign each location to the nearest reachable hub of its party. A hub can serve any number of locations, so minimizing each distance separately minimizes their sum for a given placement.

I grouped locations by party and connected component. One hub can serve a whole group. If there are too few hubs, I choose the largest groups first to serve as many locations as possible. I break ties by the lower cost of using one hub. I keep these groups covered and sum the distances of the locations I serve.

== 1.2 Simulated annealing

I put one hub at a random starting location in each selected group. For each extra hub, I give each location a weight of $D^2$, where $D$ is its distance to its closest suitable hub. A location four moves away is four times as likely to be chosen as one two moves away. I update the distances after each choice. If all distances are zero, I fill as many spare slots as possible by randomly selecting unused eligible sites.

A move replaces one hub. I consider moving it to a starting location or to a county minimizing the sum of distances for the locations it serves. If another hub covers the same group, I can move the spare hub to a starting location in a different group and assign it to that group's party.

If the spare hub serves at least two locations, I also add one other location from its group at a time and find the best county for each enlarged set. This lets the hub attract a location from another hub. If there is no such move, I try adjacent counties.

I choose one of these placements uniformly at random. I then reassign the locations and calculate $Delta = C_"new" - C_"current"$. If $Delta <= 0$, I accept the move. Otherwise, I accept it with probability $exp(-Delta / T(t))$. The minus sign follows from using the negative travel cost as the value of a state.

#formula($ T(t) = 0.01^((t-1)/199), quad t = 1, dots, 200 $)

There are 199 intervals between 200 proposals. Geometric cooling reduces the temperature by the same percentage at each step, from $T(1) = 1$ to $T(200) = 0.01$. I return the current placement after 200 proposals, or earlier if no legal move exists.

== 1.3 Why I chose this schedule

In the example from the exercise, moving the Red hub from Fairfield to New Haven adds one move. I accept that increase with probability 36.79% at step 1, 4.47% at step 50 and about 0.0051% at step 100. Early on, accepting a longer route can help me leave a local minimum. Later there are fewer steps left to recover.

I tested eight layouts from Practice 1 with seeds 0 through 19. I found each optimum by enumerating compatible groupings of the locations served and finding the cheapest hub for each group. Cooling from 2 to 0.1 gave 152 optimal results in 160 runs when I always included adjacent counties. Using them only as a fallback raised the count to 158. I kept this rule and chose the schedule from 1 to 0.01, which gave 160.

I then tested both versions on 24 new layouts. Eight had one party, eight had both parties spread across the country and eight had a cluster with two distant locations. I used the same 20 seeds for both versions on each layout. The original version reached the optimum in 335 of 480 runs and the final version in 433.

#pagebreak()

== 1.4 Representation and selection in the genetic algorithm

I used a population of ten individuals. Each individual represents a complete placement, with one gene per hub. A gene is a county and a party. I sort the pairs so that a placement always has the same representation. I generate the initial population as in section 1.2, trying to obtain ten different placements.

All individuals serve the same locations, so I compare their total travel costs. Let $C$ be the cost of an individual and $B$ the lowest cost in the current population. My fitness weight is

#formula($ w(C) = 1 / (1 + C - B)^2 $)

For each child, I draw two parents independently with replacement. Each individual's selection probability is its weight divided by the sum of all weights. An individual with the lowest cost has weight 1. One that costs a single move more has weight $1/4$. The cheaper one is four times as likely to be selected, but every individual has a chance. The formula also works when the best cost is zero.

== 1.5 How I combine two placements

Suppose one parent has two Blue hubs and one Red hub, and the other has one Blue hub and two Red hubs. If I cut both lists in county name order, the child could inherit three Blue hubs and leave every Red location unserved.

Before crossover, I reserve one position for each group from section 1.1. In each parent I randomly choose one of that group's hubs for the reserved position. I put the remaining hubs in random order after these positions. For $k$ hubs, I choose a cut $r$ uniformly from $1, dots, k$. I take the first $r$ genes from one parent and the rest from the other.

Whichever parent supplies a reserved position, the child gets a hub for that group. If a hub appears twice, I keep one copy and fill the empty position with an unused hub from either parent. This is always possible because each parent already has $k$ distinct hubs.

For the example from the exercise, I cut after the Blue hub. The three costs correspond to Washington (UT), Hudspeth (TX) and Fairfield (CT), in that order.

- Parent A - Apache, AZ (Blue) and New Haven, CT (Red). Cost $3 + 4 + 1 = 8$.
- Parent B - McKinley, NM (Blue) and Fairfield, CT (Red). Cost $4 + 5 + 0 = 9$.
- Child - Apache, AZ (Blue) and Fairfield, CT (Red). Cost $3 + 4 + 0 = 7$.

The child serves Fairfield locally. The two Blue locations are seven moves apart. By the triangle inequality, their distances to any shared hub must add up to at least seven. The child attains this bound.

== 1.6 Mutation and stopping condition

Each child has a 15% chance of mutation. I use the moves in section 1.2 and always include adjacent counties. If a move is possible, I draw one neighboring placement using the same fitness weights, with $B$ now the lowest cost among the neighbors. This can introduce a county absent from both parents. Crossover alone can only reuse their hubs.

On the eight Practice 1 layouts with seeds 0 through 19, I reached the optimum in 57 of 160 runs without mutation and in all 160 runs at both 15% and 30%. I chose 15% because it gave the same result with half as many expected mutation attempts per generation, 1.5 instead of 3.

I tested 12 more layouts with 8 to 10 locations and 2 to 5 hubs. Four were all Blue, four had two Red locations and the rest Blue, and four had a cluster with two distant locations. With 20 seeds per layout, the genetic algorithm matched the exact optimum in 237 of 240 runs.

The ten children form the next generation. I stop when a generation reaches zero cost, after 30 generations without improvement, or after 60 generations, whichever comes first. I return the best individual in the final generation.

#pagebreak()

= Question 2 - Four queens as a CSP

== 2.1 Variables and domains

I used one variable for each column of the $4 times 4$ board. There are four queens and four columns, and two queens in the same column would attack each other. Therefore, every solution must have exactly one queen in each column.

I number the columns from left to right and the rows from top to bottom. The value of $X_i$ is the row of the queen in column $i$. For example, $X_3 = 1$ places the queen in the top square of the third column. The variables and their initial domains are

#formula($ X = {X_1, X_2, X_3, X_4}, quad D_i = {1, 2, 3, 4} " for every " i in {1, 2, 3, 4}. $)

== 2.2 Constraints

The choice of variables already prevents two queens from sharing a column. For each pair of columns $i$ and $j$ with $1 <= i < j <= 4$, I define one binary constraint $C_(i j)$ that requires both conditions below.

#formula($ X_i != X_j quad "and" quad abs(X_i - X_j) != abs(i - j). $)

The first condition prevents a shared row. The second prevents a shared diagonal. On a diagonal, moving one column changes the row by one, so the horizontal and vertical distances are equal.

For example, if $X_1 = 2$, the queen in column 2 cannot be in row 2, and it cannot be in rows 1 or 3 because they are one diagonal move away. The only remaining value for $X_2$ is 4.

== 2.3 Constraint graph and an example

I drew a vertex for each variable and an undirected edge for each pair that must satisfy the two conditions. Every queen can threaten a queen in any other column, so the constraint graph is the complete graph $K_4$. It has four vertices and $binom(4, 2) = 6$ edges.

#let constraint-graph = box(width: 175pt, height: 150pt, {
  let nodes = ((88pt, 18pt), (18pt, 130pt), (88pt, 88pt), (158pt, 130pt))
  for i in range(4) {
    for j in range(i+1, 4) {
      place(top + left, line(start: nodes.at(i), end: nodes.at(j), stroke: 0.95pt))
    }
  }
  for (i, pos) in nodes.enumerate() {
    place(top + left, dx: pos.at(0) - 15pt, dy: pos.at(1) - 15pt,
      circle(radius: 15pt, stroke: 1pt, fill: white, inset: 0pt,
        align(center+horizon, text(12pt)[$X_#(i+1)$])))
  }
})
#let solution = (2, 4, 1, 3)
#let board = box(width: 150pt, height: 150pt, {
  let side = 31pt
  for i in range(4) {
    let offset = 20pt + i * side
    place(top + left, dx: offset, dy: 1pt, box(width: side, height: 18pt, align(center+horizon, text(9pt)[#(i+1)])))
    place(top + left, dx: 1pt, dy: offset, box(width: 17pt, height: side, align(center+horizon, text(9pt)[#(i+1)])))
    for j in range(4) {
      let tone = if calc.even(i+j) {white} else {luma(220)}
      place(top + left, dx: offset, dy: 20pt + j * side,
        rect(width: side, height: side, stroke: 0.48pt, fill: tone, inset: 0pt, {
          if solution.at(i) == j+1 {
            align(center+horizon, text(font: ("Apple Symbols", "Arial Unicode MS"), size: 24pt)[♛])
          }
        }))
    }
  }
})
#block(above: 13pt, below: 12pt, width: 100%)[
  #grid(columns: (1fr,1fr), align: center, row-gutter: 6pt,
    constraint-graph, board,
    text(10pt)[Constraint graph], text(10pt)[Placement $(2, 4, 1, 3)$])
]

The placement on the right uses every row once. To check both diagonal directions, I calculated $X_i - i$ and $X_i + i$ for each column.

#formula($ (X_i - i)_(i=1)^4 = (1, 2, -2, -1), quad (X_i + i)_(i=1)^4 = (3, 6, 4, 7). $)

Along one diagonal direction the difference is constant, and along the other the sum is constant. Each list contains four different values, so no two queens share a diagonal. The placement satisfies all six constraints.

#pagebreak()

= Question 3 - Time complexity of AC-3

== 3.1 Parameters

I analyzed the version of AC-3 from the CSP lecture, slide 3. It uses a queue of directed arcs and calls REVISE whenever it removes an arc from the queue.

- $n$ is the number of variables.
- $c$ is the number of constrained pairs of variables, or edges in the constraint graph.
- $d$ is the largest initial domain size, so $d = max_i abs(D_i)$.

I chose $c$ because two problems with the same number of variables can have very different numbers of constraints. Each undirected edge gives two directed arcs, one for each direction of the check. The queue therefore starts with $2c$ arcs. In Question 2, $n = 4$, $c = 6$ and $d = 4$, giving 12 initial arcs. I use $d$ as an upper bound because AC-3 only removes values from domains.

== 3.2 The cost of one call to REVISE

When AC-3 removes $(X_i, X_j)$ from the queue, it checks whether each $x in D_i$ has a supporting value $y in D_j$. A supporting value is one that satisfies the constraint together with $x$. If no such value exists, REVISE deletes $x$ from $D_i$.

There are at most $d$ choices for $x$. For each one, I may have to check all $d$ values of $D_j$ before finding a support or concluding that there is none. The number of pairs I have to check is bounded by

#formula($ abs(D_i) dot abs(D_j) <= d dot d = d^2. $)

Assuming each pair takes constant time to check, a call to REVISE takes $O(d^2)$ time.

== 3.3 How often an arc returns to the queue

Suppose that revising $(X_i, X_j)$ removes a value from $D_i$. A value in a neighboring domain $D_k$ may have relied on that deleted value as its only support. I therefore put $(X_k, X_i)$ back in the queue for each neighbor $X_k$ other than $X_j$. I can skip $X_j$ because the removed value had no support in $D_j$, so it could not have supported any value there.

For example, suppose I fix $X_2 = 4$ in the four queens problem. Revising $(X_1, X_2)$ removes 4 from $D_1$ because of the row constraint and 3 because of the diagonal constraint. The remaining domain is $D_1 = {1, 2}$. AC-3 now adds $(X_3, X_1)$ and $(X_4, X_1)$ to the queue.

A particular arc $(X_k, X_i)$ can be added again only when $D_i$ shrinks. Each such change removes at least one value, and $D_i$ initially contains at most $d$ values. Counting the initial entry, each arc is processed at most $1+d$ times. If a domain becomes empty, AC-3 stops even earlier.

== 3.4 Total running time

There are at most $2c(1+d)$ calls to REVISE. Multiplying by the cost of one call gives the worst-case time bound

#formula($ O(2c(1+d) dot d^2) = O(c d^3). $)

With constant-time queue operations, the initial insertions and the scans of the neighbor lists take $O(c + c d)$ time in total. Each variable's list is scanned at most $d$ times, and the sum of the list lengths is $2c$. This work is already covered by the bound above.

If every pair of variables has a constraint, then $c = n(n-1)/2$ and the bound becomes $O(n^2 d^3)$. For a chain, $c = n-1$ and the bound is only $O(n d^3)$. This is why I used the number of constrained pairs in the analysis.
