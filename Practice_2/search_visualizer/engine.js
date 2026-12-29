"use strict";

// Browser implementation of q1.py. Names are sorted as in Python. A labeled
// hub is 2 * county index plus 0 for Blue or 1 for Red, so numeric order also
// breaks assignment ties in (county, party) order.
const Lab = (() => {
  const [names, graph] = countyGraph;
  const ids = new Map(names.map((n, i) => [n, i]));
  const name = hub => names[hub >> 1];
  const party = hub => hub & 1 ? 'Red' : 'Blue';
  const order = (a, b) => a - b;
  const tupleOrder = (a, b) => {
    for (let i = 0; i < a.length; ++i) if (a[i] !== b[i]) return a[i] - b[i];
    return 0;
  };
  const unique = states => [...new Map(states.map(s => [s.join(), s])).values()];

  // Match random.Random(integer) so a seed from the lab can be replayed in Python.
  class Random {
    constructor(seed) {
      const a = this.a = new Uint32Array(624);
      a[0] = 19650218;
      const mix = (x, m) => Math.imul(x ^ (x >>> 30), m);
      for (let i = 1; i < 624; ++i) a[i] = mix(a[i-1], 1812433253) + i;
      let i = 1;
      for (let j = 0; j < 624; ++j) {
        a[i] = (a[i] ^ mix(a[i-1], 1664525)) + seed;
        if (++i === 624) { a[0] = a[623]; i = 1; }
      }
      for (let j = 0; j < 623; ++j) {
        a[i] = (a[i] ^ mix(a[i-1], 1566083941)) - i;
        if (++i === 624) { a[0] = a[623]; i = 1; }
      }
      a[0] = 0x80000000;
      this.index = 624;
    }
    word() {
      const a = this.a;
      if (this.index === 624) {
        for (let i = 0; i < 624; ++i) {
          const w = (a[i] & 0x80000000) | (a[(i+1) % 624] & 0x7fffffff);
          a[i] = a[(i+397) % 624] ^ (w >>> 1) ^ (w & 1 ? 0x9908b0df : 0);
        }
        this.index = 0;
      }
      let y = a[this.index++];
      y ^= y >>> 11; y ^= (y << 7) & 0x9d2c5680; y ^= (y << 15) & 0xefc60000;
      return (y ^ (y >>> 18)) >>> 0;
    }
    random() { return ((this.word() >>> 5) * 67108864 + (this.word() >>> 6)) / 9007199254740992; }
    below(n) {
      let i;
      do { i = this.word() >>> Math.clz32(n); } while (i >= n);
      return i;
    }
    pick(a) { return a[this.below(a.length)]; }
    weighted(a, weights) {
      const roll = this.random() * weights.reduce((x, y) => x + y, 0);
      let cumulative = 0;
      for (let i = 0; i < a.length; ++i) if ((cumulative += weights[i]) > roll) return a[i];
      return a[a.length-1];
    }
    shuffle(list) {
      const a = list.slice();
      for (let i = a.length - 1; i > 0; --i) {
        const j = this.below(i + 1);
        [a[i], a[j]] = [a[j], a[i]];
      }
      return a;
    }
    sample(a, k) {
      const out = [];
      if (a.length <= 21 + (k > 5 ? 4 ** Math.ceil(Math.log(3*k)/Math.log(4)) : 0)) {
        const pool = a.slice();
        for (let i = 0; i < k; ++i) {
          const j = this.below(a.length - i);
          out.push(pool[j]); pool[j] = pool[a.length - i - 1];
        }
      } else {
        const seen = new Set();
        while (out.length < k) {
          const j = this.below(a.length);
          if (!seen.has(j)) { out.push(a[j]); seen.add(j); }
        }
      }
      return out;
    }
  }

  function bfs(start) {
    const queue = [start], dist = new Int16Array(names.length).fill(-1);
    const prev = new Int16Array(names.length).fill(-1);
    dist[start] = 0;
    for (let head = 0; head < queue.length; ++head) {
      const u = queue[head];
      for (const v of graph[u]) if (dist[v] < 0) {
        queue.push(v); prev[v] = u; dist[v] = dist[u] + 1;
      }
    }
    return {dist, prev, queue};
  }

  function scenario(locations, slots, seed) {
    if (!Number.isInteger(slots) || slots < 1 || slots > 5 ||
        !Number.isInteger(seed) || seed < 0 || seed > 4294967295 ||
        !locations.length || locations.length > 10) throw Error("Check the county count, hubs and seed.");
    const starts = locations.map(([county, p]) => {
      if (!ids.has(county) || !['Red','Blue'].includes(p)) throw Error('Choose a valid county and party.');
      return 2 * ids.get(county) + Number(p === 'Red');
    });
    const maps = starts.map(h => bfs(h >> 1)), groupOf = new Map();
    const medians = new Map(), costs = new Map(), neighborCache = new Map();
    const indices = starts.map((_, i) => i);
    function distance(i, h) {
      const d = maps[i].dist[h >> 1];
      return (starts[i] & 1) === (h & 1) && d >= 0 ? d : Infinity;
    }
    function median(group) {
      const mask = group.reduce((m, i) => m | (1 << i), 0);
      if (medians.has(mask)) return medians.get(mask);
      let best = Infinity, site;
      if (group.length <= 2) site = Math.min(...group.map(i => starts[i]));
      else for (const j of maps[group[0]].queue) {
        let total = 0;
        for (const i of group) total += maps[i].dist[j];
        if (total < best) { best = total; site = 2*j + (starts[group[0]] & 1); }
      }
      medians.set(mask, site);
      return site;
    }
    const groupPrice = g => g.reduce((sum, i) => sum + distance(i, median(g)), 0);
    const all = [];
    for (const i of indices) if (!all.some(g => g.includes(i)))
      all.push(indices.filter(j => Number.isFinite(distance(i, starts[j]))));
    if (all.length > slots) all.sort((a,b) => b.length - a.length || groupPrice(a)-groupPrice(b) || a[0]-b[0]);
    const groups = all.slice(0, slots);
    const active = groups.flat().sort(order), demand = active.map(i => starts[i]);
    for (const g of groups) for (const county of maps[g[0]].queue)
      groupOf.set(2*county+(starts[g[0]] & 1),g);
    const target = Math.min(slots, groupOf.size);
    function assignments(state) {
      return indices.map(i => {
        let closest = null, d = Infinity;
        for (const h of state) if (distance(i,h) < d) { closest = h; d = distance(i,h); }
        return closest;
      });
    }
    function routes(state) {
      return assignments(state).map((hub, i) => {
        const path = [];
        if (hub !== null) for (let v = hub >> 1; v !== -1; v = maps[i].prev[v]) path.push(names[v]);
        return {start:starts[i], hub, path:path.reverse(), i};
      });
    }
    function cost(state) {
      const key = state.join();
      if (!costs.has(key)) {
        let sum = 0;
        for (const i of active) {
          let d = Infinity;
          for (const h of state) d = Math.min(d, distance(i, h));
          sum += d;
        }
        costs.set(key,sum);
      }
      return costs.get(key);
    }
    function start(rng, power) {
      const chosen = groups.map(g => starts[rng.pick(g)]);
      while (chosen.length < target) {
        const weights = active.map(i => Math.min(...chosen.map(h => distance(i,h))) ** power);
        if (!weights.some(Boolean)) {
          chosen.push(...rng.sample([...groupOf.keys()].filter(h => !chosen.includes(h)),target-chosen.length));
          break;
        }
        chosen.push(rng.weighted(demand,weights));
      }
      return chosen.sort(order);
    }
    function neighbors(state, adjacent = true) {
      const key = Number(adjacent) + ':' + state.join();
      if (neighborCache.has(key)) return neighborCache.get(key);
      const assigned = assignments(state);
      const moves = [];
      for (const old of state) {
        const group = groupOf.get(old), rest = state.filter(h => h !== old);
        const spare = rest.some(h => groupOf.get(h) === group);
        const candidates = new Set(demand.filter(h => spare || groupOf.get(h) === group));
        if (adjacent) for (const v of graph[old >> 1]) candidates.add(2*v + (old & 1));
        const members = active.filter(i => assigned[i] === old);
        if (members.length) candidates.add(median(members));
        if (spare && members.length >= 2) for (const i of group)
          if (!members.includes(i)) candidates.add(median([...members,i].sort(order)));
        for (const h of candidates) if (!state.includes(h)) moves.push([...rest,h].sort(order));
      }
      moves.sort(tupleOrder); neighborCache.set(key,moves);
      return moves;
    }
    function pool(n,rng) {
      const list = [], has = s => list.some(a => !tupleOrder(s,a));
      for (let i = 0; i < 3*n && list.length < n; ++i) {
        const s = start(rng,2);
        if (!has(s)) list.push(s);
      }
      for (let i = 0; list.length < n && i < list.length; ++i) {
        const candidates = neighbors(list[i]).filter(s => !has(s));
        list.push(...rng.sample(candidates,Math.min(n-list.length,candidates.length)));
      }
      const size = list.length;
      while (list.length < n) list.push(list[Math.floor(rng.random()*size)]);
      return list;
    }
    const best = a => a.reduce((s,v) => cost(v) < cost(s) ? v : s);
    function record(frames, state, extra) {
      const value = cost(state);
      frames.push({state, cost:value, best:Math.min(value,frames.at(-1)?.best ?? Infinity), ...extra});
    }
    function hill(rng) {
      const frames = [], ends = [];
      for (let attempt = 0; attempt < 6; ++attempt) {
        let s = start(rng,1);
        record(frames,s,{kind:attempt ? 'restart' : 'start',attempt});
        for (;;) {
          const moves = neighbors(s);
          const next = moves.length ? best(moves) : s;
          if (cost(next) >= cost(s)) break;
          const delta = cost(next)-cost(s);
          const from = s.find(h => !next.includes(h)), to = next.find(h => !s.includes(h));
          s = next;
          record(frames,s,{kind:'improve',attempt,count:moves.length,delta,from,to});
        }
        ends.push(s);
      }
      record(frames,best(ends),{kind:'return',attempt:ends.indexOf(best(ends)),pool:ends});
      return frames;
    }
    function anneal(rng) {
      const frames = [];
      let s = start(rng,2), accepted = 0;
      record(frames,s,{kind:'start',temp:1,accepted});
      for (let t = 1; t <= 200; ++t) {
        const temp = 0.01 ** ((t-1)/199);
        let moves = neighbors(s,false);
        if (!moves.length) moves = neighbors(s);
        if (!moves.length) break;
        const candidate = rng.pick(moves);
        const delta = cost(candidate) - cost(s);
        const prob = delta <= 0 ? 1 : Math.exp(-delta/temp);
        const take = delta <= 0 || rng.random() < prob;
        const from = s.find(h => !candidate.includes(h)), to = candidate.find(h => !s.includes(h));
        if (take) { s = candidate; ++accepted; }
        record(frames,s,{kind:take?'accept':'reject',from,to,delta,prob,temp,accepted});
      }
      return frames;
    }
    function beam(rng) {
      const frames = [];
      let bag = pool(3,rng), stale = 0;
      record(frames,best(bag),{kind:'start',pool:bag});
      for (let round = 1; round <= 50; ++round) {
        const options = unique(bag.flatMap(s => neighbors(s)));
        if (!options.length) break;
        options.sort((a,b) => cost(a)-cost(b) || tupleOrder(a,b));
        bag = [0,1,2].map(i => options[i % options.length]);
        if (cost(bag[0]) < frames.at(-1).best) stale = 0;
        else ++stale;
        record(frames,bag[0],{kind:'beam',pool:bag,count:options.length,stale});
        if (stale === 10) break;
      }
      return frames;
    }
    function crossover(a,b,rng) {
      if (a.length < 2 || !tupleOrder(a,b)) return a;
      function chromosome(s) {
        const required = new Map(), spare = [];
        for (const h of rng.shuffle(s)) {
          const g = groupOf.get(h);
          if (required.has(g)) spare.push(h);
          else required.set(g,h);
        }
        return [...groups.map(g => required.get(g)), ...spare];
      }
      const x = chromosome(a), y = chromosome(b), cut = 1 + rng.below(a.length);
      const child = [...new Set([...x.slice(0,cut),...y.slice(cut)])];
      if (child.length < a.length) {
        const unused = [...new Set([...a,...b])].filter(h => !child.includes(h)).sort(order);
        child.push(...rng.sample(unused,a.length-child.length));
      }
      return child.sort(order);
    }
    function fitness(states) {
      const lo = cost(best(states));
      return states.map(s => 1/(1 + cost(s)-lo)**2);
    }
    function genetic(rng) {
      const frames = [];
      let population = pool(10,rng), stale = 0, lo = cost(best(population));
      record(frames,best(population),{kind:'start',pool:population});
      for (let generation = 1; generation <= 60; ++generation) {
        const weights = fitness(population), children = [], parents = [];
        for (let i = 0; i < 10; ++i) {
          const a = rng.weighted(population,weights), b = rng.weighted(population,weights);
          const child = crossover(a,b,rng);
          const moves = rng.random() < 0.15 ? neighbors(child) : [];
          children.push(moves.length ? rng.weighted(moves,fitness(moves)) : child);
          parents.push({a:cost(a), b:cost(b), mutated:!!moves.length});
        }
        population = children;
        const winner = best(population);
        if (cost(winner) < lo) { lo = cost(winner); stale = 0; }
        else ++stale;
        record(frames,winner,{kind:'generation',pool:population,parents,stale});
        if (lo === 0 || stale === 30) break;
      }
      return frames;
    }
    // Compute the exact cost for the same coverage independently of the four
    // replays. Group the first remaining request with every compatible subset.
    function reference() {
      const memo = new Map();
      function partition(left,k) {
        if (!left.length) return 0;
        if (!k || new Set(left.map(i => groupOf.get(starts[i]))).size > k) return Infinity;
        if (k >= left.length) return 0;
        if (k === 1) return groupPrice(left);
        const key = k+':'+left.join();
        if (memo.has(key)) return memo.get(key);
        const [i,...tail] = left;
        const choices = tail.filter(j => groupOf.get(starts[j]) === groupOf.get(starts[i]));
        let value = Infinity;
        for (let mask=0; mask < (1 << choices.length); ++mask) {
          const g = [i,...choices.filter((_,b) => mask & (1 << b))];
          const sub = partition(tail.filter(j => !g.includes(j)),k-1);
          if (sub < value) value = Math.min(value,sub + groupPrice(g));
        }
        memo.set(key,value);
        return value;
      }
      return partition(active,target);
    }
    const methods = {hill,anneal,beam,genetic};
    const runs = Object.fromEntries(Object.entries(methods).map(([id,run]) => [id,run(new Random(seed))]));
    const optimal = reference();
    return {locations, starts, slots, target, seed, served:active.length, optimal, runs, routes, cost};
  }
  return {names, name, party, scenario};
})();
