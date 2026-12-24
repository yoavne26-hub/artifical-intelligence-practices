#set document(title: "Problem Set 2 - Foundations of Artificial Intelligence")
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

I ran breadth-first search (BFS) from each starting county to find the shortest distances to the other counties. Each move to an adjacent county costs one. Once I choose the hubs, I assign each starting location to the closest reachable hub of its party. Since there is no limit on the number of locations a hub can serve, this choice minimizes the total cost for that placement.

I grouped the locations by party and connected component. One hub is enough to serve a whole group. When there are too few hubs, I first serve as many locations as possible by choosing the largest groups. If two groups have the same size, I prefer the one with the lower cost using one hub. I keep the same groups covered throughout the search.

== 1.2 Simulated annealing

I put one hub at a random starting location in each selected group. For each additional hub, I give a location at distance $D$ from its nearest suitable hub a weight of $D^2$. For example, a location four moves away is four times as likely to be chosen as one two moves away. I recalculate these weights after each choice. If all the distances are zero, I fill any remaining slots at random from the unused sites.

At each step I choose a legal neighbor uniformly at random. A move replaces one hub. I can move it to an adjacent county, to a starting location, or to a county that minimizes the sum of distances for the locations it serves. If a group has another hub, I can also move the spare hub to a starting location in a different group and change its party accordingly.

For a spare hub serving at least two locations, I also try the best county for those locations together with one more location from the same group. This lets me consider how the hub could attract a location currently served by another hub. I recalculate the assignments and total travel cost after each move.

Let $Delta = C_"new" - C_"current"$ be the change in total cost. I accept the move if $Delta <= 0$. If the cost increases, I accept it with probability $exp(-Delta / T(t))$. The minus sign follows from using the negative of the cost as the value of the state.

#formula($ T(t) = 2 dot (0.1 / 2)^((t-1)/199), quad t = 1, dots, 200 $)

I chose geometric cooling so that each step reduces the temperature by the same percentage. The exponent has a denominator of 199 because there are 199 changes between steps 1 and 200. This gives $T(1) = 2$ and $T(200) = 0.1$. I return the current placement after 200 proposals, or earlier if there is no legal move.

== 1.3 Why I chose this schedule

In the example from the exercise, moving the Red hub from Fairfield to neighboring New Haven adds one move. The probability of accepting this change is about 60.65% at step 1, 10.87% at step 100 and 0.00454% at step 200. Early on, a temporary increase can help me leave a local minimum. Near the end, there are few steps left to recover from an increase.

I compared starting temperatures of 2 and 10 with the same final temperature of 0.1. I used eight test cases and the same 20 random seeds, 0 through 19, for each case. For each case I checked the optimum by enumerating all feasible groupings of the served locations and finding the best hub for each group. I found the optimum in 152 of 160 runs when I started at 2 and in 147 when I started at 10. I therefore chose 2.

#pagebreak()

== 1.4 Representation and selection in the genetic algorithm

I used a population of ten individuals. Each individual represents a complete placement, and each gene is a pair consisting of a county and a party. I sort the pairs so that the same placement always has the same representation. I generate the initial placements as in section 1.2, trying to obtain ten different placements when possible.

Since all individuals serve the same locations, I can compare them by their total travel cost. Let $C$ be the cost of an individual and $B$ the lowest cost in the current population. I give each individual the following fitness weight.

#formula($ w(C) = 1 / (1 + C - B)^2 $)

For each child, I draw two parents independently with replacement. The probability of selecting an individual is its weight divided by the sum of the weights in the population. An individual with the lowest cost has weight 1. An individual that costs one move more has weight $1/4$. The cheaper one is four times as likely to be selected, and every individual still has a chance. The formula also works when the best cost is zero.

== 1.5 How I combine two placements

Suppose one parent has two Blue hubs and one Red hub, and the other has one Blue hub and two Red hubs. If I cut the two lists in county name order, the child could inherit three Blue hubs. It would then have no way to serve the Red locations.

Before the crossover, I reserve one position for each group defined in section 1.1. In each parent I randomly choose one of that group's hubs for the reserved position. I put the remaining hubs in random order after these positions. For $k$ hubs, I choose a cut $r$ uniformly from $1, dots, k$. I take the first $r$ genes from one parent and the rest from the other.

Whichever parent supplies a reserved position, the child gets a hub for that group. If the same hub appears twice, I keep one copy and fill the empty position with an unused hub from either parent. This is always possible because each parent already has $k$ distinct hubs.

I tried a cut after the Blue hub on the example from the exercise. The three terms in each sum correspond to Washington (UT), Hudspeth (TX) and Fairfield (CT), in that order.

- Parent A - Apache, AZ (Blue) and New Haven, CT (Red). Cost $3 + 4 + 1 = 8$.
- Parent B - McKinley, NM (Blue) and Fairfield, CT (Red). Cost $4 + 5 + 0 = 9$.
- Child - Apache, AZ (Blue) and Fairfield, CT (Red). Cost $3 + 4 + 0 = 7$.

The child serves Fairfield locally and saves one move for each Blue location compared with B. The Blue locations are seven moves apart. By the triangle inequality, their distances to any shared hub must add up to at least seven. The child attains this bound.

== 1.6 Mutation and stopping condition

Each child has a 15% chance of mutation. If there is a legal move, I replace one hub by drawing a neighboring placement using the same fitness formula, with $B$ now the lowest cost among the neighbors. This can introduce a county absent from both parents. Crossover alone can only reuse their hubs.

On the same test cases and seeds, the genetic algorithm reached the optimum in 57 of 160 runs without mutation and in all 160 runs at both 15% and 30%. I chose 15% because it gave the same result with half as many expected mutation attempts per generation, 1.5 instead of 3. On 12 new cases, this rate reached the optimum in 237 of 240 runs.

The ten children form the next generation. I stop at zero cost, after 30 generations without a new best cost, or after 60 generations, whichever comes first. I return the best individual in the final generation.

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
