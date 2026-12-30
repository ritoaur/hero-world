"use strict";
/* The other peoples of the Ancient era: a set of buildings each, and villagers of the heroes' size. Needs art.js,
   era1.js, pieces.js, era2.js and folk_pieces.js before it. */
const PEOPLE2 = {
  ibis: {
    name: "Ibis folk",
    cloth: "#3f8a78",
    dark: "#2a6354",
    skin: ["#f4f1ea", "#eef0f2", "#e9e2d2", "#dfe6ea"],
    mark: ["#2b2f3a", "#3a3f4a", "#4a3a34", "#2b2f3a"]
  },
  cat: {
    name: "Cat folk",
    cloth: "#d99628",
    dark: "#a3701c",
    skin: ["#3a3640", "#c98a4a", "#b9b2a8", "#e6d3ac"],
    mark: ["#24212a", "#9a6430", "#8a837a", "#b08c5a"]
  },
  goat: {
    name: "Goat folk",
    cloth: "#7a54a0",
    dark: "#573a76",
    skin: ["#e9e2d2", "#b08a62", "#8a7a70", "#6a4e3c"],
    mark: ["#c9bda6", "#8a6844", "#6a5c54", "#4a3428"]
  },
  bull: {
    name: "Bull folk",
    cloth: "#be3e28",
    dark: "#8a2a1c",
    skin: ["#8a5a3a", "#6e5148", "#a3754a", "#5d5a66"],
    mark: ["#5e3a24", "#48332d", "#74502f", "#3d3a46"]
  }
};
/* one villager, 16 x 16 like the heroes. i: which of four coats */
function villager(c, f, i, X, Y, dir, step) {
  X |= 0;
  Y |= 0;
  const P = PEOPLE2[f], a = P.skin[i % 4], b = P.mark[i % 4], q = pen(c, X, Y), s = step ? 1 : 0, up = dir === "up",
        side = dir === "left" ? -1 :
      dir === "right"         ? 1 :
                                0,
        big = f === "bull";
  q(3, 14, 10, 2, "rgba(15,25,20,.35)");
  q(5, 13 - s, 2, 2 + s, b);
  q(9, 12 + s, 2, 3 - s, b);
  if (big) {
    q(3, 8, 10, 5, a);
    q(2, 9, 2, 4, a);
    q(12, 9, 2, 4, a);
    q(4, 11, 8, 3, P.cloth);
    q(4, 11, 8, 1, "#d9a441");
    q(7, 8, 2, 3, b)
  } else {
    q(4, 8, 8, 6, "#f4ecd8");
    q(4, 13, 8, 1, P.dark);
    q(4, 8, 8, 1, P.cloth);
    q(4, 11, 8, 1, "#d9a441");
    q(3, 9, 2, 4, P.cloth);
    q(11, 9, 2, 4, P.cloth);
    if (up)
      q(5, 8, 6, 3, P.cloth)
  }
  const eye = (l, r, y) => {
    if (up)
      return;
    if (side <= 0)
      q(l, y, 1, 2, "#1c1512");
    if (side >= 0)
      q(r, y, 1, 2, "#1c1512")
  };
  if (f === "bull") {
    q(4, 1, 8, 7, a);
    q(4, 0, 8, 2, b);
    q(1, 0, 3, 2, "#f0e4c4");
    q(0, -3, 2, 4, "#f0e4c4");
    q(12, 0, 3, 2, "#f0e4c4");
    q(14, -3, 2, 4, "#f0e4c4");
    if (!up) {
      q(5 + side, 5, 6, 3, b);
      q(6 + side, 6, 1, 1, "#1c1512");
      q(9 + side, 6, 1, 1, "#1c1512");
      q(7 + side, 7, 2, 1, "#f2c14e")
    }
    eye(5, 10, 3)
  }
  if (f === "cat") {
    q(4, 2, 8, 6, a);
    q(4, -1, 2, 3, a);
    q(10, -1, 2, 3, a);
    if (!up) {
      q(5, 0, 1, 2, "#e8a9a0");
      q(10, 0, 1, 2, "#e8a9a0");
      q(7 + side, 6, 2, 1, "#e8a9a0");
      const g = ["#ffe08a", "#2b1d14", "#3f7a48", "#2b1d14"][i % 4];
      if (side <= 0)
        q(5, 4, 2, 1, g);
      if (side >= 0)
        q(9, 4, 2, 1, g)
    }
    q(7, 2, 2, 1, b);
    q(4, 8, 8, 1, "#d9a441");
    q(side < 0 ? 12 : 2, 10 + s, 2, 1, a);
    q(side < 0 ? 14 : 1, 7 + s, 1, 4, a)
  }
  if (f === "goat") {
    q(4, 2, 8, 6, a);
    q(4, 1, 8, 2, b);
    q(4, -2, 2, 3, "#c9b48a");
    q(3, -4, 2, 3, "#a8925f");
    q(10, -2, 2, 3, "#c9b48a");
    q(11, -4, 2, 3, "#a8925f");
    q(2, 3, 2, 2, b);
    q(12, 3, 2, 2, b);
    if (!up) {
      q(6 + side, 6, 4, 2, "#f0e6d4");
      q(7 + side, 8, 2, 3, b)
    }
    eye(5, 10, 4)
  }
  if (f === "ibis") {
    q(5, 1, 6, 7, a);
    q(6, 0, 4, 1, a);
    if (up)
      q(5, 1, 6, 5, b);
    else {
      q(5, 0, 6, 2, b);
      const z = side || (i % 2 ? -1 : 1), x = z > 0 ? 11 : 4;
      q(x, 4, 1, 2, b);
      q(x + z, 5, 1, 2, b);
      q(x + 2 * z, 6, 1, 3, b);
      q(x + 3 * z, 8, 1, 3, b);
      q(z > 0 ? 9 : 6, 3, 1, 2, "#1c1512");
      if (!side)
        q(z > 0 ? 6 : 9, 3, 1, 2, "#1c1512")
    }
  }
}
/* a building of a people. The wheel is the game's own, as in the heroes' pottery; tablets fill the shelves */
function folkhouse(c, f, k, X, Y, v) {
  piece2(c, k, X, Y, FOLK2[f], f);
  const q = pen(c, X - 4, Y - 16), P = PEOPLE2[f];
  if (k === "pottery") {
    q(10, 54, 16, 4, "#8b909c");
    q(10, 54, 16, 1, "#b9bec8");
    q(22, 55, 4, 3, "#747986");
    q(14, 58, 8, 6, "#6c717d");
    q(19, 58, 3, 6, "#565b67");
    const pot = {
      ibis: [CLAY.pot, CLAY.potdark],
      cat: ["#d9a86a", "#a87a3c"],
      goat: ["#8a6a8e", "#634a68"],
      bull: ["#a8452a", "#74301c"]
    }[f];
    q(14, 47, 8, 7, pot[0]);
    q(19, 47, 3, 7, pot[1]);
    q(16, 45, 4, 3, pot[1])
  }
  if (k === "tablethouse") {
    const n = v && v.tablets || 0;
    let at = 0;
    for (let r = 0; r < 3; r++)
      for (const [a, m] of [[14, 2], [30, 4], [51, 2]])
        for (let i = 0; i < m; i++, at++)
          if (at < n) {
            const x = a + i * (m === 4 ? 3.4 : 4);
            q(x, 28 + r * 9, 3, 5, at % 3 ? "#d9a86a" : P.cloth);
            q(x, 30 + r * 9, 2, 1, "#6d3a20")
          }
  }
  if (k === "heraldstone" && f === "ibis") {
    q(18, 34, 2, 25, "#7a5230");
    q(16, 33, 14, 1, "#7a5230")
  }
  if (f === "bull" && k === "brickhouse") {
    q(26, 29, 3, 2, "#f0e4c4");
    q(25, 26, 2, 4, "#f0e4c4");
    q(41, 29, 3, 2, "#f0e4c4");
    q(43, 26, 2, 4, "#f0e4c4");
    q(29, 28, 12, 4, "#8a5a3a");
    q(32, 31, 6, 2, "#5e3a24")
  }
}
/* --- their day. Everybody has a trade and the shop for it; where they are follows from the clock alone, so every
   open page shows the same and nothing is sent --- */
const TRADE2 =
          [
            ["pottery", "potter"], ["tablet house", "scribe"], ["herald stone", "herald"],
            ["brick house", "housekeeper"]
          ],
      KEY2 = k => k.replaceAll(" ", ""), PACE2 = 2.2, STAY2 = 16;
const lengthOf = p => p.reduce((s, a, i) => i ? s + Math.abs(a[0] - p[i - 1][0]) + Math.abs(a[1] - p[i - 1][1]) : 0, 0);
function along(p, d) {
  for (let i = 1; i < p.length; i++) {
    const [a, b] = [p[i - 1], p[i]], l = Math.abs(b[0] - a[0]) + Math.abs(b[1] - a[1]);
    if (d <= l && l) {
      const k = d / l, x = b[0] - a[0], y = b[1] - a[1];
      return {
        x: a[0] + x * k, y: a[1] + y * k,
            dir: Math.abs(x) >= Math.abs(y) ? (x > 0 ? "right" : "left") : (y > 0 ? "down" : "up")
      }
    }
    d -= l
  }
  const z = p[p.length - 1];
  return { x: z[0], y: z[1], dir: "up" }
}
/* q: one people of the state, i: which villager, now: seconds, asleep: it is night. Tiles of the world */
function life2(q, i, now, asleep) {
  const [shop, trade] = TRADE2[i], n = Object.keys(PEOPLE2).indexOf(q.people) * 4 + i;
  if (asleep)
    return {trade, inside: true};
  const spot = k => {
    const [x, y] = q.plots[k];
    return k === "pottery"   ? [x + .3, y + 2.9] :
        k === "tablet house" ? [x + 1.5, y + 3] :
        k === "herald stone" ? [x + 1, y + 3] :
                               [x + 1.4, y + 3.1]
  }, C = 130 + n % 5 * 23, u0 = now + n * 37, cyc = Math.floor(u0 / C), u = u0 - cyc * C;
  const others = TRADE2.map(t => t[0]).filter(k => k !== shop), fireside = rnd(cyc, n, 31) < .45,
        goal = others[rnd(n, cyc, 32) * 3 | 0], F = q.ways[shop][0], by = [F[0] + (i - 1.5) * .9, F[1] + .3],
        home = [spot(shop), ...[...q.ways[shop]].reverse()],
        there =
            fireside ? [...home, by] : [...home, ...q.ways[goal].slice(1), [spot(goal)[0] + 1.2, spot(goal)[1] + .2]],
        L = lengthOf(there) / PACE2, work = C - 2 * L - STAY2, step = (now * 6 | 0) % 2;
  if (u < work) {
    const env = Math.min(1, u / 3, (work - u) / 3), [x, y] = spot(shop);
    if (trade === "housekeeper") {
      const v = Math.sin(u * .45);
      return {
        trade, x: x + v * 1.3 * env, y, dir: Math.cos(u * .45) > 0 ? "right" : "left", step: env > .2 ? step : 0,
            doing: "sweeping", work: 1
      }
    }
    if (trade === "scribe") {
      const v = Math.max(-1, Math.min(1, Math.sin(u * .21) * 2.4));
      return { trade, x: x + v * env * 1.1, y, dir: "up", step: 0, doing: "tablet", work: 1 }
    }
    return {
      trade, x, y, dir: trade === "herald" ? "down" : "up", step: 0,
          doing: trade === "herald" ? (u % 24 < 13 ? "heralding" : "") : "pot", work: 1
    }
  }
  const w = u - work; /* on the way, a while there, and back */
  if (w < L)
    return {trade, ...along(there, w * PACE2), step};
  if (w < L + STAY2)
    return {
      trade,
      x: there[there.length - 1][0],
      y: there[there.length - 1][1],
      dir: fireside ? "up" : "left",
      step: 0,
      doing: ""
    };
  return { trade, ...along([...there].reverse(), (w - L - STAY2) * PACE2), step }
}
/* the ground and buildings of a people's area, for the list settled() makes; the page draws THING[kind], so every
   people's building gets a name of its own */
for (const f in PEOPLE2)
  for (const k of ["brickhouse", "pottery", "tablethouse", "heraldstone"])
    THING[f + k] = (c, X, Y, w, h, v) => folkhouse(c, f, k, X, Y, v);
function neighbours2(q, ox, oy) {
  const W = new Map(), mark = (x, y) => W.set(x + "," + y, [x, y]);
  for (const k in q.ways) {
    const p = q.ways[k];
    for (let i = 0; i < lengthOf(p) + .5; i++) {
      const a = along(p, i);
      mark(Math.round(a.x) - ox, Math.round(a.y) - oy)
    }
  }
  const [fx, fy] = q.ways.pottery[0];
  for (let i = -1; i < 2; i++)
    mark(fx - ox + i, fy - oy);
  return [
    ["slabs", 0, -1, 0, 0, [...W.values()]], ["brazier", q.plots.hearth[0] - ox, q.plots.hearth[1] - oy, 1, 1, 0],
    ...TRADE2.map(([k], i) => [q.people + KEY2(k), q.plots[k][0] - ox, q.plots[k][1] - oy, 4, 3, {
                    tablets: 10 + Object.keys(PEOPLE2).indexOf(q.people) * 4
                  }])
  ]
}
/* everybody who is outside, on one screen. gone: who has left for the shelter (villagers.js) */
function folkmoot(c, q, ox, oy, now, asleep, gone) {
  TRADE2.map((_, i) => [life2(q, i, now, asleep), i])
      .filter(a => !a[0].inside && !(gone && gone(a[1])))
      .sort((a, b) => a[0].y - b[0].y)
      .forEach(([v, i]) => {
        const X = (v.x - ox) * T | 0, Y = (v.y - oy) * T - 2 | 0;
        villager(c, q.people, i, X, Y, v.dir, v.step);
        const s = SIGN2[v.doing] || CRAFT_SIGN2[v.doing];
        s && s(c, X, Y - (v.doing === "sweeping" ? 0 : 17), (now * 3 | 0) % 2)
      })
}
