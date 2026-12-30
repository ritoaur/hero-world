"use strict";
/* The page: follows the world's state and draws what the heroes see. The drawings are in art.js. */
const $ = i => document.getElementById(i), cv = $("c"), g = cv.getContext("2d"), LAND = {};
let INV = [], INVS = "", FIRES = [], NODES = {}, built = 0, S = null, off = 0, es = null, FINDS = {}, VIEW = {};
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
const layer = () => Object.assign(document.createElement("canvas"), {width: PW, height: PH}).getContext("2d"),
      buf = layer(), shade = layer();
function where(h, now) {
  if (h.home && S.village) {
    const b = S.village.built.find(b => b.kind === h.home + "'s cottage");
    if (b) {
      const [x, y, w, k] = b.plot;
      return { x: x + w / 2 - .5, y: y + k - .6, dir: "down", go: false }
    }
  }
  const q = S.works && S.works.site;
  if (h.doing === "carrying" && q && !h.path.length && q.run && !still) {
    const u = now * .45 % 2, k = u > 1 ? 2 - u : u;
    return { x: h.pos[0] + q.run * k, y: h.pos[1], dir: u > 1 ? "left" : "right", go: true, load: u > 1 }
  }
  const p = h.path;
  if (!p.length)
    return {
      x: h.pos[0],
      y: h.pos[1],
      dir: h.doing === "searching" || h.place === "library" && h.doing === "working" ||
              h.doing === "holding the lever" || h.doing === "at the computer" || h.doing === "painting" ||
              h.doing === "at the painted cave" || h.doing === "at the tablet house" ||
              h.doing === "at the scriptorium" || h.work && h.work.site ?
          "up" :
          "down",
      go: false
    };
  const d = Math.max(0, (now - h.t0) * h.v), i = Math.min(d | 0, p.length - 1), a = p[i],
        b = p[Math.min(i + 1, p.length - 1)], f = i >= p.length - 1 ? 0 : d - i;
  return {
    x: a[0] + (b[0] - a[0]) * f, y: a[1] + (b[1] - a[1]) * f,
        dir: b[0] > a[0] ? "right" :
        b[0] < a[0]      ? "left" :
        b[1] < a[1]      ? "up" :
                           "down",
        go: i < p.length - 1
  }
}

/* ---- what changes with the era: one entry each, so a later era is a line here and a drawing file ---- */
const ERA_LOOK = {
  1: {
    settled,
    dress: (c, n, X, Y, dir) => hides(c, X, Y, dir),
    foe: MAMMOTH,
    desks: DESKS1,
    studio: studio1,
    part: upright,
    parts: "Stones",
    fire: [0, 0],
    lamp: [0, 0]
  },
  2: {
    settled: settled2,
    dress: tunic,
    foe: MINOTAUR,
    desks: DESKS2,
    studio: studio2,
    part: hoist,
    parts: "Parts",
    fire: [0, -6],
    lamp: [4, 3]
  },
  3: {
    settled: settled3,
    dress: cloak3,
    foe: DRAGON,
    desks: DESKS3,
    studio: studio3,
    part: crane3,
    parts: "Parts",
    fire: [-1, -9],
    lamp: [0, 3],
    live: live3
  }
},
      lookOf = n => ERA_LOOK[n] || ERA_LOOK[1];
/* the grass of an area opened in the Ancient era: drawn onto the ground before anything that stands on it */
THING.meadow = (c, X, Y, w, h, k) => {
  const s = LAND[k], row = rowsNow(s);
  meadow2(
      c, s.at[0] * SW, s.at[1] * SH,
      (x, y) => row[y] && (FLOOR[s.biome] === row[y][x] || (s.cut || {})[x + "," + y] === "X"), s.biome)
};
/* what the Middle Ages add to that ground: shadows of the trees, soft edges at water and road */
THING.shade = (c, X, Y, w, h, k) => {
  const s = LAND[k], row = rowsNow(s);
  shade3(c, row, (x, y) => row[y] && (FLOOR[s.biome] === row[y][x] || (s.cut || {})[x + "," + y] === "X"))
};
/* ---- what the heroes changed: picked-over places, buildings, bridges ---- */
const BARE = (k, g) => "TPONK".includes(k) ? (g ? "2" : "1") : "RrM".includes(k) ? "3" : "4";
/* what a boss broke: BROKEN is what is broken now, MENDED what stood up again a moment ago, both in a screen's own tiles */
let BROKEN = [], MENDED = [];
function change() {
  const V = S.village;
  if (!V)
    return;
  const W = Object.fromEntries(S.wreck || []), was = BROKEN;
  BROKEN = [];
  const C = {}, M = {}, put = (x, y, k) => {
    const cx = Math.floor(x / SW), cy = Math.floor(y / SH);
    (C[cx + "," + cy] = C[cx + "," + cy] || {})[(x - cx * SW) + "," + (y - cy * SH)] = k
  };
  for (const p in V.low)
    for (const a in V.low[p]) {
      const N = (NODES[p] || {})[a] || [], full = V.low[p][a] * N.length;
      N.forEach(([x, y], i) => {
        if (i + 1 <= full + .01)
          return;
        const s = LAND[[Math.floor(x / SW), Math.floor(y / SH)]];
        put(x, y, BARE(s.rows[y - s.at[1] * SH][x - s.at[0] * SW], full > i))
      })
    }
  V.built.forEach(b => {
    if (b.plot) {
      const [x, y, w, h] = b.plot;
      for (let i = 0; i < w; i++)
        for (let j = 0; j < h; j++)
          put(x + i, y + j, "X");
      const at = b.area.join(), X0 = b.area[0] * SW, Y0 = b.area[1] * SH, bad = W[b.n] || 0;
      bad && BROKEN.push({n: b.n, level: bad, at, x: x - X0, y: y - Y0, w, h});
      (M[at] = M[at] || []).push(bad > 2 ? ["rubble", x - X0, y - Y0, w, h, b.n] : [
        b.kind.includes("cottage") ? "cottage" : b.kind.replaceAll(" ", ""), x - X0, y - Y0, w, h,
        b.kind.includes("cottage") ? {
          moss: b.kind.startsWith("Moss"),
          outside: ((S.homes || {})[b.kind.split("'")[0]] || {}).outside,
          level: ((S.homes || {})[b.kind.split("'")[0]] || {}).level
        } :
            b.kind === "painted cave" || b.kind === "tablet house" || b.kind === "scriptorium" ?
                                     (n => ({paintings: n, tablets: n}))(
                                         (S.era && S.era.homes.find(e => e.area.join() === at) || {}).paintings) :
                                     0
      ]);
      bad && bad < 3 && M[at].push([
        "cracks", x - X0, y - Y0, w, h, {n: b.n, level: bad, body: (THING[b.kind.replaceAll(" ", "")] || {}).body}
      ])
    }
    (b.cells || []).forEach(([x, y]) => put(x, y, "b"))
  });
  const U = S.purse;
  if (U) {
    (M["0,0"] = M["0,0"] || []).push(["stall", 2, 11, 2, 1, U.shop.size]);
    if (U.shop.merchant)
      M["0,0"].push(["cart", 8, 11, 2, 1]);
    for (const x of [2, 3])
      put(x, 11, "X");
    V.built.forEach(b => {
      if (b.kind.includes("cottage")) {
        const v = U.heroes[b.kind.split("'")[0]].home;
        v.length && M["0,0"].push(["fittings", ...b.plot, v])
      }
      if (b.kind === "garden" && U.seeds.length && !(W[b.n] > 2))
        M["0,0"].push(["seeds", ...b.plot, U.seeds])
    })
  }
  if (S.devbox) {
    const [x, y, w, h] = S.devbox.plot;
    for (let i = 0; i < w * h; i++)
      put(x + i % w, y + (i / w | 0), "X")
  }
  if (S.farm)
    S.farm.pens.forEach(p => {
      const [x, y] = p.plot, [a, b] = p.area, k = p.area.join();
      for (let i = 0; i < 24; i++)
        put(x + i % 6, y + (i / 6 | 0), "X");
      (M[k] = M[k] || []).push([p.pen, x - a * SW, y - b * SH, 6, 4])
    });
  INV.forEach(v => {
    const [x, y] = v.cell, k = v.area.join();
    for (let i = 0; i < 4; i++)
      put(x + i % 2, y + (i >> 1), "X");
    if (Object.values(S.heroes).some(h => h.work && h.work.n === v.n))
      return;
    (M[k] = M[k] || []).push(["invention", x - v.area[0] * SW, y - v.area[1] * SH, 2, 2, v])
  });
  if (S.era)
    for (const e of S.era.homes) {
      const k = e.area.join(), s = LAND[k];
      if (!s)
        continue;
      e.clear.forEach(([x, y]) => put(x, y, FLOOR[s.biome]));
      put(...e.gate, "X");
      if (e.begun)
        put(...e.hearth, "X");
      const [x, y, w, h] = e.circle;
      if (e.stones)
        for (let i = 0; i < w * h; i++)
          put(x + i % w, y + (i / w | 0), "X");
      (M[k] = M[k] || [])
          .unshift(...lookOf(e.n).settled(
              e, e.area[0] * SW, e.area[1] * SH, V.built.filter(b => b.plot && b.area.join() === k)))
    }
  /* the other peoples the heroes have met: their cleared ground, their houses, the ways between them */
  for (const q of S.neighbours || []) {
    const k = q.area.join(), s = LAND[k];
    if (!s)
      continue;
    q.clear.forEach(([x, y]) => put(x, y, FLOOR[s.biome]));
    for (const n in q.plots) {
      const [x, y, w, h] = q.plots[n];
      for (let i = 0; i < w * h; i++)
        put(x + i % w, y + (i / w | 0), "X")
    }
    (M[k] = M[k] || []).unshift(...neighbours2(q, q.area[0] * SW, q.area[1] * SH))
  }
  for (const k in LAND) {
    if (LAND[k].era === 3)
      (M[k] = M[k] || []).unshift(["shade", 0, -2, 0, 0, k]);
    if (LAND[k].era === 2 || LAND[k].era === 3)
      (M[k] = M[k] || []).unshift(["meadow", 0, -2, 0, 0, k])
  }
  for (const k in LAND) {
    const s = LAND[k], sig = JSON.stringify([C[k], M[k]]);
    if (s.sig === sig)
      continue;
    s.sig = sig;
    s.cut = C[k];
    s.made = M[k];
    s.base = s.mini = null
  }
  const t = Date.now() / 1000 + off;
  MENDED = MENDED.filter(q => t - q.t < 4).concat(was.filter(q => !BROKEN.some(b => b.n === q.n)).map(q => ({...q, t})))
}

/* the news studio is no part of the map: a place far outside it, with the two seats at the camp's computer as its door */
const ASLEEP = () => S.night && S.night.asleep;
const STAGE_AT = 1000, SET = {
  name: "The news studio"
},
      land = s => s[0] === STAGE_AT ? SET : LAND[s], onSet = n => S.heroes[n].set && S.news && S.news.set;
let SHOTS = {run: "", img: [], n: 0, t: 0};
function seat(n) {
  const q = S.news.set, [X, Y] = (q.era ? lookOf(q.era).desks : DESKS)[q.step][n === q.anchor ? 0 : 1];
  return {
    x: STAGE_AT * SW + (X + 16) / T, y: STAGE_AT * SH + (Y - 12) / T, dir: "down", go: false, s: [STAGE_AT, STAGE_AT]
  }
}
function onAir(P, now) {
  const n = S.news.set, t = still ? 0 : now, who = {};
  for (const x in P)
    if (P[x].s[0] === STAGE_AT)
      who[x] = {...(S.purse && S.purse.heroes[x].wear), pet: null};
  if (SHOTS.run !== n.run)
    SHOTS = {run: n.run, img: [], n: n.shots.length, t: 0};
  n.shots.forEach((ok, i) => {
    if (ok && !SHOTS.img[i]) {
      SHOTS.img[i] = new Image;
      SHOTS.img[i].src = `/backdrop/${n.run}/${i}.png`
    }
  });
  if (n.shots.length > SHOTS.n) {
    SHOTS.n = n.shots.length;
    SHOTS.t = now
  }
  SET.name = "The " + n.name;
  const f = (now - SHOTS.t) / .5;
  (n.era ? lookOf(n.era).studio : studio)(
      buf, {...n, split: Object.values(P).some(p => p.s[0] !== STAGE_AT), flash: still || f >= 1 ? 0 : .4 * (1 - f)},
      who, SHOTS.img, t, now)
}

/* a document quest (quest.scroll): the heroes brew in the library, then the world has no colour until the quest is over.
   All of it is worked out from the page's state, so nothing can stay on: a reload in the middle goes straight to the work */
let SC = null, LOST = false;
const SCW = {
  fresh: false,
  at: 0,
  bw: false,
  back: -9
};
function scrolled(now) {
  const q = S.quest;
  if (!(q && q.scroll && S.phase === "quest" && !ASLEEP() && !LOST && S.mind.state !== "resting")) {
    if (SCW.bw && S.phase === "won")
      SCW.back = now;
    SCW.at = 0;
    SCW.fresh = SCW.bw = false;
    return null
  }
  if (q.items.every(i => i.status === "todo")) {
    SCW.at = 0;
    SCW.bw = false;
    SCW.fresh = true;
    return { k: "ready", items: q.items }
  }
  if (!SCW.at)
    SCW.at = SCW.fresh ? now : now - BREW - CROSS;
  const a = now - SCW.at, k = a < BREW ? "brew" : a < BREW + CROSS ? "cross" : "work";
  SCW.bw = a >= BREW + (still ? 0 : CROSS / 2);
  return { k, a, items: q.items }
}

/* ---- the boss on the home screen: it stands at the ruins, and for each strike it runs to a building and back ---- */
const BOSS_HOME = [80, 318], RUN_OUT = 1.6, RUN_STAY = .5, RUN_BACK = 1.8;
let RAID_NEXT = null, RAID_LAST = null,
    BOSS_AT = [...BOSS_HOME, 0];  // a raid: [number of the building, when the strike lands]
function bossAt(b, t) {           // [x, y, is it running] of its top left corner
  if (still)
    return [...BOSS_HOME, 0];
  const spot = r => {
    const q = (S.village ? S.village.built : []).find(x => x.n === r[0] && x.plot && !x.area[0] && !x.area[1]);
    return q && [(q.plot[0] + q.plot[2] / 2) * T - 24, (q.plot[1] + q.plot[3]) * T - 18]
  }, ease = p => p * p * (3 - 2 * p), hx = BOSS_HOME[0] + Math.sin((t - b.t) * .8) * 9, hy = BOSS_HOME[1];
  let to = null, p = 0;
  if (RAID_LAST && t < RAID_LAST[1] + RUN_STAY + RUN_BACK && (to = spot(RAID_LAST)))
    p = t < RAID_LAST[1] + RUN_STAY ? 1 : 1 - ease((t - RAID_LAST[1] - RUN_STAY) / RUN_BACK);
  else if (RAID_NEXT && t > RAID_NEXT[1] - RUN_OUT && (to = spot(RAID_NEXT)))
    p = ease(Math.min(1, (t - RAID_NEXT[1] + RUN_OUT) / RUN_OUT));
  if (!to)
    return [hx | 0, hy, 0];
  const run = p > 0 && p < 1, slam = RAID_LAST && to && t >= RAID_LAST[1] && t < RAID_LAST[1] + .2 ? 4 : 0;
  return [
    hx + (to[0] - hx) * p | 0, hy + (to[1] - hy) * p - (run ? Math.abs(Math.sin(p * 9.4)) * 5 : 0) + slam | 0, run
  ]
}
function smoke(g, q, t) {  // from a building that was struck twice, and thinner from one in rubble
  const thin = q.level > 2;
  for (let i = 0; i < (thin ? 3 : 6); i++) {
    const p = (t * .3 + rnd(q.n, i, 15)) % 1, s = 3 + p * 5 | 0;
    R(g, (q.x + q.w * (.25 + .5 * rnd(q.n, i, 16))) * T + Math.sin(p * 6 + i) * 6 * p | 0,
      (q.y + q.h * .45) * T - p * 34 | 0, s, s,
      `rgba(${thin ? "150,146,142" : "58,54,56"},${(.6 * (1 - p)).toFixed(2)})`)
  }
}

/* ---- each frame ---- */
let SHOWN = [];  // the areas seen last: older pictures are drawn again when needed
const screenOf = p => [Math.floor(Math.round(p.x) / SW), Math.floor(Math.round(p.y) / SH)];
function scene(s, P, now) {  // draws one whole screen into buf
  const g = buf, t = still ? 0 : now, [cx, cy] = s.at, home = !cx && !cy, ox = cx * SW, oy = cy * SH;
  if (!s.base)
    s.base = ground(s);
  if (SHOWN[0] !== s) {
    SHOWN = [s, ...SHOWN.filter(q => q !== s)];
    SHOWN.splice(8).forEach(q => {q.base = null})
  }
  g.drawImage(s.base, 0, 0);
  s.live.forEach(([x, y, k]) => {
    if (s.cut && s.cut[x + "," + y])
      return;
    const X = x * T, Y = y * T;
    if (k === "~" || k === "v") {
      const v = k === "v";
      R(g, X, Y, T, T, v ? "#4fb0b8" : "#2f6f9e");
      const w = (t * 1.2 + rnd(x, y) * 6) % 6;
      R(g, X + (w * 2 | 0), Y + 4, 6, 1, v ? "#a5e3e3" : "#5fa3cc");
      R(g, X + (12 - w * 2 | 0), Y + 11, 5, 1, v ? "#7fd0d2" : "#4a8db9");
      if (y > 0 && !"~bTqvPXN".includes(s.rows[y - 1][x]))
        R(g, X, Y, T, 3, v ? "#8b909c" : s.biome === "coast" ? "#f3e6bd" : "#8a6d45");
      if (v) {
        const q = (t * .5 + rnd(x, y, 3)) % 1;
        R(g, X + 4 + (rnd(y, x) * 8 | 0), Y + 4 - q * 16 | 0, 3, 3, `rgba(255,255,255,${.55 * (1 - q)})`)
      }
    }
    if (k === "F") {
      const f = (t * 8 | 0) % 3;
      R(g, X + 2, Y + 12, 12, 3, "#5e3b1e");
      R(g, X + 5 - f % 2, Y + 4 + f, 7, 8 - f, "#e8642c");
      R(g, X + 6, Y + 7 + f % 2, 4, 5, "#f9c74f")
    }
    if (k === "G") {
      R(g, X, Y - 12, T, 12, "#77748c");
      if (!S.gate) {
        R(g, X + 1, Y, 14, T, "#6d4524");
        for (let i = 0; i < 4; i++)
          R(g, X + 2 + i * 4, Y, 1, T, "#3b2614");
        R(g, X + 7, Y + 6, 4, 5, "#f2c14e");
        R(g, X + 8, Y + 8, 2, 2, "#3b2614")
      } else {
        R(g, X, Y, 2, T, "#6d4524");
        R(g, X, Y + 14, T, 2, "#6d4524")
      }
    }
    if (k === "D" && !S.lever && !S.free) {
      for (let i = 0; i < 4; i++)
        R(g, X + 1 + i * 4, Y, 2, T, "#c9c6d6");
      R(g, X, Y + 4, T, 2, "#8f8ca0");
      R(g, X, Y + 11, T, 2, "#8f8ca0")
    }
    if (k === "L") {
      R(g, X + 4, Y + 10, 8, 4, "#474459");
      if (S.lever) {
        R(g, X + 9, Y + 4, 2, 7, "#c08a58");
        R(g, X + 10, Y + 2, 4, 4, "#7bd389")
      } else {
        R(g, X + 5, Y + 4, 2, 7, "#c08a58");
        R(g, X + 2, Y + 2, 4, 4, "#e05a47")
      }
    }
    if (k === "h") {
      R(g, X + 1, Y + 5, 14, 10, "#8f5a2b");
      R(g, X + 1, Y + 9, 14, 1, "#5e3b1e");
      R(g, X + 1, Y + 5, 2, 10, "#f2c14e");
      R(g, X + 13, Y + 5, 2, 10, "#f2c14e");
      if (S.chest) {
        R(g, X + 1, Y + 1, 14, 4, "#8f5a2b");
        R(g, X + 3, Y + 4, 10, 4, "#fff2b3")
      } else
        R(g, X + 7, Y + 8, 3, 4, "#f2c14e")
    }
  });
  if (home)
    THING.computer(
        g, 10 * T, 10 * T,
        Object.values(S.heroes).some(h => h.doing === "at the computer") ?
            1 + (t * 4 | 0) % 2 :
            (S.desk && S.desk.reading.some(b => b.look) ? 3 : 0));
  s.objects.forEach(
      ([k, x, y, w, h]) =>
          k === "boat" && THING.boat(g, x * T, y * T, w * T, h * T));  // afloat: the water is drawn anew each frame
  if (S.tidy) {
    const on = ([x, y]) => Math.floor(x / SW) === cx && Math.floor(y / SH) === cy;
    S.tidy.sprouts.forEach(q => on(q) && sprout(g, (q[0] - ox) * T, (q[1] - oy) * T));
    S.tidy.litter.forEach(q => on(q.cell) && LITTER[q.kind](g, (q.cell[0] - ox) * T, (q.cell[1] - oy) * T))
  }
  const q = S.works && S.works.site;
  if (q && q.area[0] === cx && q.area[1] === cy) {
    const X = (q.plot[0] - ox) * T, Y = (q.plot[1] - oy) * T,
          k = q.kind.includes("cottage") ? "cottage" : q.kind.replaceAll(" ", ""),
          v = k === "cottage" ? {moss: q.kind.startsWith("Moss"), level: 1} : 0, p = q.done / q.turns;
    if (q.sort === "stone")
      lookOf(S.era && S.era.n).part(g, X, Y, S.era ? S.era.stones : 0, p);
    else
      rising(
          g, q, X, Y, p,
          Object.assign((c, a, b) => THING[k](c, a, b, q.plot[2] * T, q.plot[3] * T, v), {tall: THING[k].tall}), t);
    if (q.sort !== "bridge" && q.sort !== "stone")
      pile(
          g, X + q.plot[2] * T + 6, Y + q.plot[3] * T + 13,
          /cottage|cider|well|kiln|forge|tower/.test(q.kind) && p > .4 && p < .6, 6 - (p * 5 % 1 * 5 | 0))
  }
  INV.forEach(v => {
    const h = Object.values(S.heroes).find(h => h.work && h.work.n === v.n);
    if (!h || v.area[0] !== cx || v.area[1] !== cy)
      return;
    const X = (v.cell[0] - ox) * T, Y = (v.cell[1] - oy) * T, k = (h.work.i + .5) / h.work.of;
    R(g, X, Y + 4, 32, 28, "rgba(120,95,60,.55)");
    g.save();
    g.beginPath();
    g.rect(X - 6, Y + 34 - 56 * k, 46, 56 * k);
    g.clip();
    THING.invention(g, X, Y, 32, 32, v);
    g.restore();
    for (const a of [-2, 16, 33])
      R(g, X + a, Y - 8, 2, 40, "#c9a86a");
    for (const b of [-4, 10, 24])
      R(g, X - 4, Y + b, 40, 2, "#c9a86a")
  });
  const old = s.era && S.era && S.era.homes.find(e => e.area[0] === cx && e.area[1] === cy);
  if (old) {
    const {fire: [fx, fy], lamp: [lx, ly]} = lookOf(old.n);
    if (old.fire)
      flame(g, (old.hearth[0] - ox) * T + fx, (old.hearth[1] - oy) * T + fy, t, 1);
    old.torches.forEach(([x, y]) => flame(g, (x - ox) * T + lx, (y - oy) * T + ly, t + x));
    const live = lookOf(old.n).live;
    live &&
        live(
            g, old, ox, oy, t,
            S.village.built.filter(  // not what lies in rubble: no smoke from its chimney, no bell
                b => b.plot && b.area[0] === cx && b.area[1] === cy && !BROKEN.some(q => q.n === b.n && q.level > 2)),
            Object.values(S.heroes).some(h => h.doing === "crying the news"))
  }
  const folk = (S.neighbours || []).filter(q => q.area[0] === cx && q.area[1] === cy);
  folk.forEach(q => flame(g, (q.plots.hearth[0] - ox) * T, (q.plots.hearth[1] - oy) * T - 6, t, 1));
  FIRES.forEach(({fire: [fx, fy], tent: [tx, ty], hut, cold}) => {
    if (Math.floor(fx / SW) !== cx || Math.floor(fy / SH) !== cy)
      return;
    if (cold)
      return oldCamp(g, (tx - ox) * T, (ty - oy) * T, (fx - ox) * T, (fy - oy) * T);
    THING[hut ? "shelter" : "tent"](g, (tx - ox) * T, (ty - oy) * T);
    const X = (fx - ox) * T, Y = (fy - oy) * T, f = (t * 8 | 0) % 3;
    R(g, X + 2, Y + 12, 12, 3, "#5e3b1e");
    R(g, X + 5 - f % 2, Y + 4 + f, 7, 8 - f, "#e8642c");
    R(g, X + 6, Y + 7 + f % 2, 4, 5, "#f9c74f")
  });
  for (const p in S.finds || {}) {
    const q = FINDS[p];
    if (!q || Math.floor(q[0] / SW) !== cx || Math.floor(q[1] / SH) !== cy)
      continue;
    const X = (q[0] - ox) * T + 7, Y = (q[1] - oy) * T + 10, b = still ? 0 : Math.sin(t * 4) * 1.5;
    R(g, X - 1, Y + 4, 5, 1, "rgba(15,25,20,.35)");
    R(g, X, Y + b, 3, 3, "#fff2b3");
    R(g, X + 1, Y - 1 + b, 1, 5, "#fff2b3");
    R(g, X - 1, Y + 1 + b, 5, 1, "#fff2b3")
  }
  if (S.farm) {
    for (const p of S.farm.pens)
      if (p.area[0] === cx && p.area[1] === cy)
        penLife(g, p, (p.plot[0] - ox) * T, (p.plot[1] - oy) * T, t);
    const [mx, my] = S.farm.mill;
    if (S.farm.stage !== "village" && Math.floor(mx / SW) === cx && Math.floor(my / SH) === cy)
      hero(g, "Odo", (mx - ox + 3) * T - 6, (my - oy) * T - 9, "down", 0, "")
  }
  if (home && SC)
    elixir(
        g, t, SC,
        Object.keys(P)
            .filter(n => !S.heroes[n].home && P[n].s[0] === cx && P[n].s[1] === cy)
            .map(n => [(P[n].x - ox) * T + 8, (P[n].y - oy) * T + 4]));
  else if (home && now - SCW.back < 1.6 && !still)
    colourBack(g, (now - SCW.back) / 1.6);
  if (home && S.devbox) {
    const B = S.devbox;
    devbox(
        g, (B.plot[0] - ox) * T, (B.plot[1] - 1 - oy) * T, t, {...B, since: still ? 9 : now - B.t}, S.era ? S.era.n : 0)
  }
  /* where a villager is follows from the clock alone, so every page shows the same */
  const hid = !!S.doom && S.doom.stage !== "warn";  // the end of a world: everyone is in the shelter
  const own = still ? 0 : Date.now() / 1000, indoors = ASLEEP() || hid || S.phase === "boss",
        left = key => i => !still && !!fleeing(S.doom, key, i, () => null, now);
  folk.forEach(q => folkmoot(g, q, ox, oy, own, ASLEEP() || hid, left(q.area.join())));
  if (S.era)
    S.era.homes.filter(e => e.area[0] === cx && e.area[1] === cy)
        .forEach(e => dwellers(g, e, ox, oy, own, indoors, left(e.area.join())));
  doomShelter(g, S.doom, home);
  still || exodus(g, S, cx, cy, ox, oy, now, own);
  const here = Object.keys(P)
                   .filter(n => !hid && !S.heroes[n].home && P[n].s[0] === cx && P[n].s[1] === cy)
                   .sort((a, b) => P[a].y - P[b].y);
  here.forEach(n => {
    const h = S.heroes[n], p = P[n], X = (p.x - ox) * T, Y = (p.y - oy) * T - 3,
          flat = h.doing === "resting" || h.doing === "sleeping";
    const pose = flat && !p.go ? "rest" :
        (h.doing === "holding the lever" || S.phase === "won" || SC && (SC.k === "brew" || SC.k === "cross")) && !p.go ?
                                 "hold" :
                                 "";
    hero(
        g, n, X, Y + (S.phase === "won" && !still ? -Math.abs(Math.sin(t * 6 + (n === "Moss"))) * 4 : 0), p.dir,
        p.go && (t * 7 | 0) % 2, pose, S.purse && S.purse.heroes[n].wear);
    if (s.era && pose !== "rest")
      lookOf(s.era).dress(g, n, X, Y, p.dir);
    if (S.key === n && !S.gate) {
      R(g, X + 13, Y + 1, 3, 3, "#f2c14e");
      R(g, X + 14, Y + 4, 1, 5, "#f2c14e");
      R(g, X + 15, Y + 7, 1, 1, "#f2c14e")
    }
    const sign = signOf(h, S.era && S.era.n);
    if (sign && !p.go)
      sign(g, X | 0, (Y | 0) - 14, (t * 3 | 0) % 2);
    if (p.load) {
      R(g, X - 3, Y - 5, 22, 4, "#c08a58");
      R(g, X - 3, Y - 5, 22, 1, "#d9a86a");
      R(g, X - 1, Y - 8, 18, 3, "#a87a45")
    }
    if (h.work && !p.go) {
      const w = h.work, n = w.of, x = X + 8 - n * 2 | 0;
      for (let i = 0; i < n; i++)
        R(g, x + i * 4, Y - 20, 3, 3,
          i < w.i                          ? "#f2c14e" :
              i === w.i && (t * 2 | 0) % 2 ? "#fff2b3" :
                                             "rgba(20,30,26,.6)")
    }
    if (h.doing === "searching") {
      const a = t * 5;
      R(g, X + 7 + Math.cos(a) * 9, Y + 7 + Math.sin(a) * 7, 2, 2, "#fff2b3");
      R(g, X + 7 - Math.cos(a) * 9, Y + 7 - Math.sin(a) * 7, 2, 2, "#fff2b3")
    }
  });
  /* a tower stands far above its plot: whoever stands behind it was drawn over it, so that part is drawn once more */
  const above = (X, Y, w, tall, f) => {
    g.save();
    g.beginPath();
    g.rect(X - 14, Y - tall - 24, w + 28, tall + 24);
    g.clip();
    f();
    g.restore()
  }, ring = Object.values(S.heroes).some(h => h.doing === "crying the news");
  S.village && S.village.built.forEach(b => {
    const f = b.plot && THING[b.kind.replaceAll(" ", "")];
    if (!f || !f.top || b.area[0] !== cx || b.area[1] !== cy || BROKEN.some(q => q.n === b.n && q.level > 2))
      return;
    const X = (b.plot[0] - ox) * T, Y = (b.plot[1] - oy) * T;
    above(X, Y, b.plot[2] * T, f.tall, () => f.top(g, X, Y, t, ring))
  });
  if (q && q.area[0] === cx && q.area[1] === cy && (THING[q.kind.replaceAll(" ", "")] || {}).top) {
    const X = (q.plot[0] - ox) * T, Y = (q.plot[1] - oy) * T, f = THING[q.kind.replaceAll(" ", "")];
    above(
        X, Y, q.plot[2] * T, f.tall,
        () => rising(g, q, X, Y, q.done / q.turns, Object.assign((c, a, b) => f.top(c, a, b), {tall: f.tall}), t))
  }
  if (home)
    Object.keys(P).filter(n => S.heroes[n].home && !P[n].s.some(v => v)).forEach((n, i, l) => {
      const p = P[n], k = l.slice(0, i).filter(o => S.heroes[o].home === S.heroes[n].home).length;
      within(g, n, k, (p.x + .5) * T | 0, (p.y + .6) * T | 0, S.heroes[n].doing, (t * 3 | 0) % 2)
    });
  // what a boss broke smokes; what stands again glitters for a moment
  BROKEN.forEach(q => q.at === cx + "," + cy && q.level > 1 && smoke(g, q, still ? 0 : t));
  MENDED.forEach(q => {
    const a = t - q.t;
    if (still || q.at !== cx + "," + cy || a < 0 || a > 3.5)
      return;
    for (let i = 0; i < 6 + q.w * q.h; i++) {
      const p = (a * .6 + rnd(q.n, i, 20)) % 1;
      R(g, (q.x + rnd(q.n, i, 21) * q.w) * T | 0, (q.y + q.h - p * q.h * 1.3) * T | 0, 3, 3,
        `rgba(255,226,130,${((1 - p) * (1 - a / 3.5)).toFixed(2)})`)
    }
  });
  if (home && S.boss) {
    const b = S.boss, at = b.over ? BOSS_AT : bossAt(b, t), [X, Y, run] = at, gone = b.over === "won",
          f = still ? 0 : (Math.sin(t * (run ? 14 : 3)) + 1) / 2,
          hit = !run && here.some(n => S.heroes[n].doing === "fighting") && (t * 6 | 0) % 3 === 0;
    BOSS_AT = at;  // where it fell is where the sparks rise
    if (!b.over)
      (S.era ? lookOf(S.era.n).foe : FOE)[b.look](g, X + (hit && !still ? (t * 20 | 0) % 2 * 2 - 1 : 0), Y, f, hit);
    else
      for (let i = 0; i < 14; i++) {
        const q = still ? .5 : (t * .7 + rnd(i, 3)) % 1;
        R(g, X + rnd(i, 1) * 46 | 0, Y + 44 - q * 40 | 0, 3, 3,
          gone ? `rgba(255,226,130,${1 - q})` : `rgba(120,110,140,${1 - q})`)
      }
    if (b.weak && !b.over) {
      R(g, X + 22, Y + 26, 4, 4, (t * 4 | 0) % 2 ? "#fff" : "#ff5a3c")
    }
    const hurt = RAID_LAST && !still && BROKEN.find(q => q.n === RAID_LAST[0] && q.at === "0,0"),
          a = hurt ? t - RAID_LAST[1] : 9;
    if (a >= 0 && a < .9)  // the strike has just landed: stones fly
      for (let i = 0; i < 14; i++) {
        const w = rnd(hurt.n, i, 22) * 6.28, v = 22 + rnd(hurt.n, i, 23) * 40;
        R(g, (hurt.x + hurt.w / 2) * T + Math.cos(w) * v * a | 0,
          (hurt.y + hurt.h * .6) * T - Math.abs(Math.sin(w)) * v * a + 70 * a * a | 0, 3, 3,
          `rgba(${i % 2 ? "150,142,134" : "96,70,50"},${(1 - a / .9).toFixed(2)})`)
      }
  }
  // Pip, the lantern moth: near Fern, or at the desk while working
  if (S.pip ? home : here.includes("Fern")) {
    const w = S.pip ? {x: 35.6, y: 10.3} : {x: P.Fern.x - ox + .9, y: P.Fern.y - oy - .8},
          X = w.x * T + Math.sin(t * 1.7) * 4, Y = w.y * T + Math.sin(t * 2.6) * 3, f = (t * 10 | 0) % 2;
    g.fillStyle = "rgba(255,226,130,.25)";
    g.beginPath();
    g.arc(X + 2, Y + 2, S.pip ? 11 + Math.sin(t * 6) * 2 : 7, 0, 7);
    g.fill();
    R(g, X - 3, Y - f, 3, 3, "#fdf3cf");
    R(g, X + 4, Y - f, 3, 3, "#fdf3cf");
    R(g, X, Y, 4, 5, "#f2c14e")
  }
  // evening light, by the viewer's clock
  const hr = new Date().getHours() + new Date().getMinutes() / 60,
        dark = ASLEEP() || hr < 6 || hr >= 20 ? .5 :
      hr < 8                                  ? (8 - hr) * .25 :
      hr > 17                                 ? (hr - 17) / 6 :
                                                0;
  if (dark > 0) {
    shade.clearRect(0, 0, PW, PH);
    shade.globalCompositeOperation = "source-over";
    shade.fillStyle = `rgba(16,22,58,${dark})`;
    shade.fillRect(0, 0, PW, PH);
    shade.globalCompositeOperation = "destination-out";
    const L = home ? [[5.5, 10.5, 64], [31, 6, 40], [35.5, 11, 58], [27, 17, 34], [10.5, 10.2, 26]] : [];
    if (home && SC && SC.k !== "ready")
      L.push([ELIX.x / T, ELIX.y / T, 72]);
    for (const n of here)
      L.push([P[n].x - ox + .5, P[n].y - oy + .4, 38]);
    FIRES.forEach(q => q.cold || L.push([q.fire[0] - ox + .5, q.fire[1] - oy + .5, 64]));
    s.objects.concat(s.made || [])
        .forEach(
            ([k, x, y, w, h]) =>
                /house|bakery|hut|light|shrine|igloo|cottage|kiln|forge|lodge|cabin/.test(k) && L.push([
                  x + w / 2, y + (k.startsWith("light") ? -.6 : h * .7),
                  k === "lighttower"     ? 150 :
                      k === "lighthouse" ? 90 :
                                           44
                ]));
    folk.forEach(q => L.push([q.plots.hearth[0] - ox + .5, q.plots.hearth[1] - oy + .5, 72]));
    if (old) {
      if (old.fire)
        L.push([old.hearth[0] - ox + .5, old.hearth[1] - oy + .5, 72]);
      old.torches.forEach(([x, y]) => L.push([x - ox + .5, y - oy, 40]))
    }
    if (q && q.area[0] === cx && q.area[1] === cy)
      L.push([q.plot[0] - ox + q.plot[2] / 2, q.plot[1] - oy + q.plot[3] * .5, 96]);
    (s.made || [])
        .forEach(
            ([k, x, y, , , v]) => k === "invention" &&
                (v.need === "dark" || v.form === "lantern post" || v.adds.includes("lamp")) &&
                L.push([x + 1, y + .6, v.need === "dark" ? 80 : 44]));
    L.forEach(([x, y, r]) => {
      const q = shade.createRadialGradient(x * T, y * T, 2, x * T, y * T, r);
      q.addColorStop(0, "rgba(0,0,0,.9)");
      q.addColorStop(1, "rgba(0,0,0,0)");
      shade.fillStyle = q;
      shade.fillRect(x * T - r, y * T - r, 2 * r, 2 * r)
    });
    g.drawImage(shade.canvas, 0, 0)
  }
}
function frame() {
  requestAnimationFrame(frame);
  if (!S)
    return;
  const now = Date.now() / 1000 + off, P = {};
  for (const n in S.heroes) {
    if (onSet(n)) {
      P[n] = seat(n);
      continue
    }
    P[n] = where(S.heroes[n], now);
    P[n].s = screenOf(P[n]);
    if (!LAND[P[n].s])
      return
  }
  SC = scrolled(now);
  cv.classList.toggle("bw", SCW.bw);
  const show = s => s[0] === STAGE_AT ? onAir(P, now) : scene(LAND[s], P, now), a = P.Fern, b = P.Moss,
        one = a.s + "" === b.s + "";
  if (one) {
    show(a.s);
    g.drawImage(buf.canvas, 0, 0);
    VIEW = {Fern: {sx: 0, dx: 0, w: PW}};
    VIEW.Moss = VIEW.Fern
  } else {
    const w = PW / 2 - 2;
    ["Fern", "Moss"].forEach((n, i) => {
      const p = P[n], sx = Math.round(Math.max(0, Math.min(PW - w, (p.x - p.s[0] * SW) * T + 8 - w / 2)));
      show(p.s);
      g.drawImage(buf.canvas, sx, 0, w, PH, i * (w + 4), 0, w, PH);
      VIEW[n] = { sx, dx: i * (w + 4), w }
    });
    R(g, w, 0, 4, PH, "#0e1714")
  }
  const flash = still        ? 0 :
      SC && SC.k === "cross" ? Math.max(0, 1 - Math.abs(SC.a - BREW - CROSS / 2) / (CROSS / 2)) :
      now - SCW.back < .6    ? .55 * (1 - (now - SCW.back) / .6) :
                               0;
  if (flash > 0)
    R(g, 0, 0, PW, PH, `rgba(255,255,255,${flash})`);
  if (S.doom)
    doomSky(g, S.doom, now, still);
  if ($("doom").hidden !== !S.doom)
    $("doom").hidden = !S.doom;
  if (S.doom && $("doom").textContent !== doomWords(S.doom))
    $("doom").textContent = doomWords(S.doom);
  $("a-Fern").textContent = land(a.s).name;
  $("a-Moss").textContent = land(b.s).name;
  $("a-Moss").hidden = one;
  // a boss stands at the ruins, in the corner under Fern's plate: the plates step aside while the home screen is on view
  cv.parentNode.classList.toggle("fight", !!S.boss && [a.s, b.s].some(s => !s[0] && !s[1]));
  const age = (land(a.s).era || 0) === (land(b.s).era || 0) ? land(a.s).era || 0 : 0;
  if (age !== AGE) {
    AGE = age;
    document.body.dataset.era = age
  }  // the page around the window wears the age they are in
  bubbles(P, now);
  inside()
}
/* what a hero carries, on their plate: the most of it first, and gold when the pack holds no more of a thing */
const THINGS = (k, v) => `${v} ${v > 1 && k === "meal" ? "meals" : k}`;
let CARRY = {}, STORED = "", AGE = -1;
function carry(n) {
  const p = (S.packs || {})[n] || {}, most = S.village ? S.village.limit : 1 / 0, k = JSON.stringify([p, most]);
  if (CARRY[n] === k)
    return;
  CARRY[n] = k;
  const E = Object.entries(p).sort((a, b) => b[1] - a[1]), u = $("k-" + n);
  u.replaceChildren(
      ...E.slice(0, 6).map(([i, v]) => el("li", v >= most ? "full" : "", THINGS(i, v))),
      ...(E.length > 6 ? [el("li", "", `+${E.length - 6}`)] : []));
  u.title = E.map(([i, v]) => THINGS(i, v)).join(", ")
}
const GAUGE = {
  fine: "as usual",
  watch: "keep an eye on it",
  act: "needs a look"
};
/* the dev box: practice, and said so. What was really broken is not on this page; the server does not tell */
const PRACTICE = {
  off: "The practice machine is asleep, under its cloth.",
  well: "All is quiet. The imps are in their crate.",
  alert: "The imps are out and have broken something. Whoever feels like it may go and look.",
  mended: "Mended! The imps are caught.",
  missed: "Not this time. The imps take a nap."
};
let BOXED = "";
function practice() {
  const B = S.devbox, k = JSON.stringify(B ? [B.state, B.seen, B.n, B.moves, B.who] : 0), b = $("devbox");
  if (k === BOXED)
    return;
  BOXED = k;
  b.hidden = !B;
  if (!B)
    return;
  const on = B.state === "broken";
  $("devbox-n").textContent = on ? `practice, step ${B.n} of 15` : "practice only";
  $("devbox-t").textContent = on ? "A visitor sees: " + B.seen : PRACTICE[B.state];
  $("devbox-l").replaceChildren(...(on || B.state === "mended" || B.state === "missed" ? B.moves : []).map(([n, a]) => {
    const l = el("li");
    l.append(el("b", "", n), el("span", "", a));
    return l
  }))
}
let GAUGED = "";
function gauges() {
  const G = S.gauges, k = JSON.stringify(G || 0), b = $("gauges");
  if (k === GAUGED)
    return;
  GAUGED = k;
  b.hidden = !G;
  if (!G)
    return;
  $("gauges-n").textContent = G.left ? `${G.left} to check` : "";
  $("gauges-l").replaceChildren(...G.areas.map(a => {
    const l = el("li", a.state);
    l.append(el("b", "", a.key), el("span", "", GAUGE[a.state] || ""), el("small", "", a.hero));
    return l
  }))
}
function stores() {
  const D = S.stores || {}, k = JSON.stringify([D, S.village && S.village.cap]), b = $("stores");
  if (k === STORED)
    return;
  STORED = k;
  const E = Object.entries(D);
  b.hidden = !E.length;
  if (!E.length)
    return;
  $("stores-n").textContent = S.village && S.village.cap ? `up to ${S.village.cap} of each` : "";
  $("stores-l").replaceChildren(...E.map(([p, d]) => {
    const l = el("li");
    l.append(el("b", "", p), el("span", "", Object.entries(d).map(([i, v]) => THINGS(i, v)).join(", ")));
    return l
  }))
}
function bubbles(P, now) {
  const box = cv.getBoundingClientRect(), k = box.width / PW, B = [], split = !$("a-Moss").hidden;
  for (const n in P) {
    const b = $("b-" + n), h = S.heroes[n], v = VIEW[n], zz = ASLEEP(),
          on = zz ? h.say && now - h.say_t < 60 :
        S.doom    ? S.doom.stage === "warn" && h.say && now - h.say_t < 20 :
                    h.say && now - h.say_t < 6.5 && (S.phase === "quest" || S.phase === "roam" || S.phase === "boss") &&
            (S.mind.state !== "resting" || onSet(n));
    b.classList.toggle("dream", !!zz);
    b.hidden = !on;
    if (!on)
      continue;
    if (b.textContent !== h.say)
      b.textContent = h.say;
    const w = b.offsetWidth / 2 + 4, lo = v.dx * k + w, hi = (v.dx + v.w) * k - w,
          x = ((P[n].x - P[n].s[0] * SW) * T + 8 - v.sx + v.dx) * k;
    B.push({
      b,
      x: Math.max(lo, Math.min(hi, x)),
      y: Math.max(b.offsetHeight + 4, ((P[n].y - P[n].s[1] * SH) * T - (SIGN[h.doing] ? 22 : 10)) * k),
      w: b.offsetWidth,
      h: b.offsetHeight
    })
  }
  if (B.length === 2 && !split) {
    const [a, c] = B[0].y < B[1].y ? B : [B[1], B[0]];
    if (Math.abs(a.x - c.x) < (a.w + c.w) / 2 + 4 && c.y - a.y < c.h + 5) {
      a.y = c.y - c.h - 5;
      if (a.y < a.h + 4) {
        a.y = a.h + 4;
        c.y = a.y + c.h + 5
      }
    }
  }
  B.forEach(o => {
    o.b.style.left = o.x + "px";
    o.b.style.top = o.y + "px"
  })
}
const TINT = {
  1: "rgba(168,96,48,.22)",
  2: "rgba(222,184,112,.24)",
  3: "rgba(112,124,150,.28)"
};
/* the map of the world: areas nobody has walked in yet stay dark */
function chart() {
  const m = $("map"), K = Object.values(LAND);
  if (!K.length)
    return;
  const G = (S.growth || {}).trails || [], A = [...K.map(s => s.at), ...G.map(q => q.cell)],
        x0 = Math.min(...A.map(a => a[0])), y0 = Math.min(...A.map(a => a[1])), x1 = Math.max(...A.map(a => a[0])),
        y1 = Math.max(...A.map(a => a[1])), w = (x1 - x0 + 1) * SW, h = (y1 - y0 + 1) * SH;
  if (m.width !== w * 2 || m.height !== h * 2) {
    m.width = w * 2;
    m.height = h * 2
  }
  const c = m.getContext("2d");
  c.imageSmoothingEnabled = false;
  R(c, 0, 0, w * 2, h * 2, "#1c2b25");
  const now = Date.now() / 1000 + off, P = {};
  for (const n in S.heroes) {
    P[n] = where(S.heroes[n], now);
    P[n].s = screenOf(P[n])
  }
  const seen = new Set([...S.known.map(String), ...Object.values(P).map(p => p.s + "")]);
  K.forEach(s => {
    const X = (s.at[0] - x0) * SW * 2, Y = (s.at[1] - y0) * SH * 2;
    if (seen.has(s.at + "")) {
      s.mini = s.mini || mini(s);
      c.drawImage(s.mini, X, Y, SW * 2, SH * 2);
      if (s.era) {
        R(c, X, Y, SW * 2, SH * 2, TINT[s.era] || TINT[1]);
        c.strokeStyle = "#c08a58";
        c.lineWidth = 2;
        c.strokeRect(X + 1, Y + 1, SW * 2 - 2, SH * 2 - 2)
      }
    } else
      R(c, X + 1, Y + 1, SW * 2 - 2, SH * 2 - 2, "#22342c")
  });
  G.forEach(({cell: [a, b]}) => {
    const X = (a - x0) * SW * 2, Y = (b - y0) * SH * 2;
    c.setLineDash([6, 5]);
    c.strokeStyle = "#c9b073";
    c.lineWidth = 2;
    c.strokeRect(X + 5, Y + 5, SW * 2 - 10, SH * 2 - 10);
    c.setLineDash([]);
    R(c, X + SW - 2, Y + SH - 8, 4, 16, "#c9b073");
    R(c, X + SW - 8, Y + SH - 2, 16, 4, "#c9b073")
  });
  const at = (x, y) => [(x - x0 * SW) * 2, (y - y0 * SH) * 2];
  FIRES.forEach(q => {
    const [a, b] = at(...q.fire);
    R(c, a - 1, b - 1, 5, 5, "#3b2614");
    R(c, a, b, 3, 3, q.cold ? "#8b909c" : "#f9a03f")
  });
  for (const n in P) {
    const [a, b] = at(P[n].x, P[n].y);
    R(c, a - 3, b - 3, 8, 8, "#17231f");
    R(c, a - 2, b - 2, 6, 6, n === "Fern" ? "#f08a5d" : "#9fa8f0")
  }
  if (S.boss) {
    const [a, b] = at(6, 21);
    R(c, a - 4, b - 4, 9, 9, "#17231f");
    R(c, a - 3, b - 3, 7, 7, "#e0473a")
  }
  $("mapped").textContent = `${K.filter(s => seen.has(s.at + "")).length} of ${K.length} areas discovered`;
  care();
  growing()
}
function growing() {
  const G = S.growth, b = $("growth");
  b.hidden = !G;
  if (!G)
    return;
  const left = G.next - G.points;
  b.textContent = G.new.length ? `New land: ${G.new.map(q => q.name).join(", ")}. Nobody has been there yet.` :
      G.trails.length ? `New land can be opened: ${G.trails.map(q => `${q.way} of ${q.area}`).join(", ")}.` :
      G.full   ? "The mainland is as big as it will get." :
      G.age    ? "All the land of this age is open. More comes with the next age." :
      left > 0 ? `${left} more ${left === 1 ? "thing" : "things"} built or invented, and new land can be opened.` :
      G.wait > 90 ? `More new land is earned. It can be opened in ${
                        G.wait > 5400 ? `about ${Math.round(G.wait / 3600)} hours` :
                                        `${Math.round(G.wait / 60)} minutes`}.` :
                                        "They have earned more new land and will open it soon."
}
function care() {
  const Y = S.tidy, b = $("care");
  b.hidden = !Y;
  if (!Y)
    return;
  const n = (k, a, z) => `${k} ${k === 1 ? a : z}`;
  b.textContent = (Y.now ? "Tidying time. " : "") +
      (Y.messy ? `${n(Y.messy, "place needs", "places need")} care` : "The land is clean") +
      `. So far they picked up ${n(Y.picked, "piece", "pieces")} of litter and packed up ${
                      n(Y.cleared, "camp", "camps")}` +
      (Y.bag ? `; ${n(Y.bag, "piece waits", "pieces wait")} in the bag to be sorted.` : ".")
}

/* ---- words around the world ---- */
const el = (t, c, x) => {
  const e = document.createElement(t);
  if (c)
    e.className = c;
  if (x != null)
    e.textContent = x;
  return e
};
const REST = {
  picture: "The heroes are camping while FLUX paints a picture.",
  windows: "The heroes are camping: something else has the graphics card.",
  nocard: "The heroes are camping: the graphics card set in config.json was not found.",
  trouble: "The heroes are dizzy. Trying again shortly.",
  unwatched: "The heroes are waking up."
};
function words() {
  const m = S.mind, q = S.quest;
  more();
  $("mind").textContent = {
    awake: (m.name || "The model") + " is playing both heroes",
    waking: "The heroes are waking up",
    scripted: "Scripted heroes",
    resting: "The heroes are resting",
    off: "The heroes are resting"
  }[m.state] ||
      "";
  if (ASLEEP())
    $("mind").textContent = `Asleep until ${S.night.dawn}`;
  $("card").textContent = (m.card && m.card.watts != null ? `Card ${m.card.watts} W, ${m.card.temp} °C` : "") +
      (m.card && m.card.watts != null ? " · " : "") +
      `${S.finished} ${S.finished === 1 ? "quest" : "quests"} finished` +
      (S.waiting ? `, ${S.waiting} on the board` : "");
  const ban = ASLEEP()      ? "" :
      m.state === "resting" ? REST[m.why] :
      m.state === "waking"  ? "The heroes are waking up." :
      S.phase === "won"     ? (S.boss ? "Victory!" : "Quest complete!") :
                              "",
        onair = Object.keys(S.heroes).some(onSet);
  $("banner").hidden = !ban || onair;
  $("banner").textContent = ban || "";
  for (const n in S.heroes) {
    const h = S.heroes[n];
    $("d-" + n).textContent = h.work ? `${h.work.what.replace(/^./, c => c.toUpperCase())}: ${h.work.stage}` :
        h.dest   ? "walking to the " + h.dest :
        onSet(n) ? h.doing + ", " + S.news.set.name :
                   h.doing + (h.place && !h.doing.includes("lever") ? ", " + h.place : "");
    $("f1-" + n).style.width = h.food + "%";
    $("e1-" + n).style.width = h.energy + "%";
    $("t-" + n).textContent = h.think || (h.doing === "resting" ? "Warming hands by the fire." : "");
    if (h.by === "nudge")
      $("t-" + n).textContent = "Lost for a while, so Pip pointed the way.";
    carry(n)
  }
  stores();
  gauges();
  practice();
  const F = S.boss, raid = F && !F.over ? F.raid : RAID_NEXT;
  if (!F) {
    RAID_NEXT = RAID_LAST = null;
    BOSS_AT = [...BOSS_HOME, 0]
  } else if (JSON.stringify(raid) !== JSON.stringify(RAID_NEXT)) {
    RAID_LAST = RAID_NEXT;  // a new one is planned, so the last one has landed
    RAID_NEXT = raid
  }
  $("boss").hidden = !F;
  if (F) {
    $("boss-name").textContent = F.name[0].toUpperCase() + F.name.slice(1) + (F.practice ? " (practice)" : "");
    $("boss-hp").style.width = F.hp + "%"
  }
  change();
  FIRES = S.camps.concat(
      (S.village ? S.village.built : []).filter(b => b.fire).map(b => ({fire: b.fire, tent: b.tent, hut: 1})));
  tale();
  chart();
  village();
  era();
  purse();
  homes();
  farm();
  market();
  news();
  dreams();
  inventions();
  const K = S.desk || {reading: [], notes: []}, kb = $("books");
  kb.hidden = !K.reading.length && !K.notes.length;
  $("book-list")
      .replaceChildren(
          ...K.reading.map(b => {
            const l = el("li", "", b.title);
            l.append(el(
                "i", "",
                b.look ? "to look up at the camp's computer" : `${b.left} ${b.left === 1 ? "piece" : "pieces"} left`));
            return l
          }),
          ...K.notes.map(n => {
            const l = el("li", "", n.text);
            l.append(el("i", "", `${n.who}, from ${n.doc}`));
            return l
          }));
  if (!q) {
    const busy = S.phase === "study" || S.phase === "gather", roam = S.phase === "roam" || S.journal.length;
    $("tag").textContent = S.doom ? `World ${S.doom.n}` :
        S.phase === "roam" ? "No quest waiting" :
        S.boss             ? (S.boss.practice ? "Practice fight" : "The village is under attack") :
                             "";
    $("title").textContent = S.doom ? "The world is ending" :
        S.boss                      ? S.boss.name[0].toUpperCase() + S.boss.name.slice(1) :
        ASLEEP()                    ? "Good night" :
        busy ? (Object.values(S.heroes).some(h => h.place === "library" || h.dest === "library") ?
                    "In the library" :
                    "At the camp's computer") :
        roam ? "A free day" :
               "Hero World";
    $("steps").replaceChildren(
        ...(roam ?
                [
                  el("li", S.explored >= S.places ? "done" : "now", `Explored ${S.explored} of ${S.places} places`),
                  ...(S.slain ? [el("li", "done", `${S.slain} ${S.slain === 1 ? "boss" : "bosses"} slain`)] : [])
                ] :
                                []));
    if (onair) {
      const n = S.news.set;
      $("tag").textContent = "News quest";
      $("title").textContent = n.era ? "At the " + n.name : "In the news studio";
      $("steps").replaceChildren(...n.steps.map(
          (x, i) =>
              el("li",
                 i < n.at       ? "done" :
                     i === n.at ? "now" :
                                  "",
                 x + (i === 1 && n.of && n.shots.length ? ` (${n.shots.length} of ${n.of})` : ""))))
    }
    const L = [], K = Object.entries(S.shelf);
    if (K.length) {
      const l = el("li", "fin draft"), list = A => A.map(([k, v]) => v > 1 ? `${k} ×${v}` : k).join(", ");
      l.append(el("span", "", "On the camp shelf"));
      if (K.length <= 12)
        l.append(el("b", "", list(K)));
      else {  // a long shelf: the trophies and what there is most of; the whole list folds out
        const n = K.reduce((a, [, v]) => a + v, 0), T = K.filter(([k]) => k.endsWith(" trophy")),
              most = K.filter(([k]) => !k.endsWith(" trophy")).sort((a, b) => b[1] - a[1]).slice(0, 4),
              d = el("details");
        d.open = SHELF;
        d.ontoggle = () => {
          SHELF = d.open
        };
        d.append(el("summary", "", `All ${K.length} kinds`), el("b", "", list(K)));
        l.append(el("i", "", `${n} things`), el("b", "", list([...T, ...most]) + " and more"), d)
      }
      L.push(l)
    }
    [...S.journal].reverse().slice(0, 6).forEach(e => {
      const l = el("li", "note");
      l.append(el("span", "", e.text), el("i", "", `${e.who}, ${e.place}`));
      L.push(l)
    });
    $("items").replaceChildren(...L);
    return
  }
  $("tag").textContent = q.practice ? "Practice quest" : "Quest from your list";
  $("title").textContent = q.title;
  const left = q.items.filter(i => i.status !== "done").length,
        D = [!!S.key, S.gate, !!S.lever || left < q.items.length, !left, S.chest],
        N =
            [
              "Find the iron key", "Open the castle gate", "Hold the lever for the library door",
              `Finish the work (${q.items.length - left} of ${q.items.length})`, "Open the treasure chest"
            ],
        cur = D.indexOf(false);
  $("steps").replaceChildren(...N.map((x, i) => el("li", D[i] ? "done" : i === cur ? "now" : "", x)));
  $("items").replaceChildren(...q.items.map(i => {
    const l =
        el("li",
           (i.status === "done"      ? "fin " :
                i.status === "doing" ? "doing " :
                                       "") +
               (i.status === "done" && !i.sure ? "ask " : "") + (q.kind === "write" ? "draft" : ""));
    l.append(el("span", "txt", i.text));
    if (i.result)
      l.append(el("b", "", i.result));
    return l
  }));
}
function village() {
  const V = S.village, b = $("village");
  b.hidden = !V;
  if (!V)
    return;
  const p = V.plan, cap = t => t[0].toUpperCase() + t.slice(1);
  const W = S.works, q = W && W.site;
  $("site").hidden = !q;
  if (q) {
    $("site-t").textContent = `Building ${q.name.includes("'s cottage") ? "" : "the "}${q.name}: ${q.stage}`;
    $("site-b").style.width = 100 * q.done / q.turns + "%"
  }
  $("plan").textContent = q && !p ? "" :
      !p && !V.left && W          ? `The village is complete. ${W.houses} of ${W.of} areas have a house.` :
               p ? `Next: ${p.name.includes("'") ? "" : "the "         }${p.name}, ${p.why}` :
               V.left ? "Choosing what to build next" :
                        "The village is finished";
  $("cost").replaceChildren(...(p ? p.cost : []).map(([k, h, n]) => el("li", h >= n ? "got" : "", `${k} ${h}/${n}`)));
  const tip = (l, x) => {
    l.title = `Made by ${x.by}.${x.rune ? ` Rune: ${x.rune}.` : ""} C235 record: ${x.c235.join(" ")}`;
    return l
  };
  $("tools").replaceChildren(...V.tools.map(t => {
    const l = el("li"), i = el("i"), w = el("b");
    w.style.width = 100 * t.left / t.of + "%";
    i.append(w);
    l.append(
        el("span", "", cap(`${t.word} ${t.kind}`)), i,
        el("small", "", `${t.left} ${t.left === 1 ? "use" : "uses"} left`));
    return tip(l, t)
  }));
  $("built").replaceChildren(...V.built.map(x => {
    const l = el("li", "", cap(x.kind === "shelter" ? `shelter, ${x.name}` : x.kind === "bridge" ? x.name : x.kind));
    l.append(el("small", "", `${x.word}, by ${x.by}`));
    return tip(l, x)
  }))
}
let ERAK = "", SHELF = false;  // SHELF: the camp shelf's whole list is folded out
function era() {
  const E = S.era, b = $("era");
  b.hidden = !E;
  if (!E)
    return;
  const k = JSON.stringify([E, S.now / 600 | 0]);
  if (k === ERAK)
    return;
  ERAK = k;
  $("era-n").textContent = E.name;
  const left = E.of - E.areas;
  $("era-t").textContent = E.ended ? `${E.name} is over.${E.last ? " The next age is still being prepared." : ""}` :
      E.feast  ? "Everything is done. The age ends with a feast." :
      !E.place ? "They have yet to find a place to settle in the new land." :
                 `Their settlement is at the ${E.place}. The age ends with a feast once all four are reached.`;
  const row = (t, a, z) => {
    const l = el("li"), i = el("i"), w = el("b");
    w.style.width = Math.min(100, 100 * a / z) + "%";
    i.append(w);
    l.append(el("span", "", t), el("strong", "", `${Math.min(a, z)} of ${z}`), i);
    return l
  };
  $("era-b").replaceChildren(
      row("Points for finished tasks", E.deeds, E.need), row("Buildings of the age", E.stand, E.builds),
      row(`${lookOf(E.n).parts} of the ${E.great}`, E.stones, E.parts), row("Areas opened in this age", E.areas, E.of));
  $("era-s").replaceChildren(...E.skills.map(
      x =>
          el("li", x.n >= x.of ? "got" : "",
             x.name[0].toUpperCase() + x.name.slice(1) + (x.n >= x.of ? "" : ` ${x.n}/${x.of}`))))
}
let FARMK = "";
function farm() {
  const F = S.farm, b = $("farm");
  b.hidden = !F || F.stage === "village";
  if (b.hidden)
    return;
  const now = S.now, left = p => {
    const s = p.fed + F.round - now;
    return s > 5400 ? `in ${Math.round(s / 3600)} hours` : s > 90 ? `in ${Math.round(s / 60)} minutes` : "in a minute"
  }, list = a => a.length > 1 ? a.slice(0, -1).join(", ") + " and " + a[a.length - 1] : a[0];
  const P = F.pens.map(
            p => ({
              ...p,
              when: p.hungry ? p.kind === "bees" ? "want a look" : "want their round" : `next round ${left(p)}`
            })),
        k = JSON.stringify(
            [F.stage, F.kind, F.done, F.lessons, F.next, P.map(p => [p.when, p.ready, p.feed, p.today])]);
  if (k === FARMK)
    return;
  FARMK = k;
  $("farm-n").textContent = F.stage === "done" ? "farmstead complete" :
      F.pens.length                            ? `${F.done} of ${F.of} good days` :
                                                 "";
  $("farm-t").textContent = F.stage === "learn" ?
      `Odo the miller teaches them to keep ${F.kind}. Lessons learned: ${
          Object.entries(F.lessons).map(([n, v]) => `${n} ${v} of 3`).join(", ")}.` :
      F.stage === "build" ? `Next: the ${F.next.name}` :
      F.stage === "keep" ? `A day is good when every pen gets a round. After ${F.of === 1 ? "one" : F.of} of them ${
                               F.pens.length > 3 ? "the farmstead is complete" : "Odo has something new to teach"}.` :
                           "All four kinds have a home in Barleydown.";
  $("farm-c").replaceChildren(
      ...(F.next ? F.next.cost : []).map(([k, h, n]) => el("li", h >= n ? "got" : "", `${k} ${h}/${n}`)));
  $("pens").replaceChildren(...P.map(p => {
    const l = el("li"), c = el("canvas"), d = el("div"), x = c.getContext("2d");
    c.width = c.height = 24;
    c.setAttribute("aria-hidden", "true");
    if (p.kind === "bees") {
      [[7, 2, 10], [5, 5, 14], [3, 9, 18], [3, 14, 18]].forEach(([a, b, w], i) => {
        const h = i < 2 ? 4 : 5;
        R(x, a, b, w, h, i % 2 ? "#d9a441" : "#e8bd5c");
        R(x, a, b + h - 1, w, 1, "#b57a22")
      });
      R(x, 9, 14, 6, 4, "#3b2614");
      R(x, 2, 19, 20, 2, "#8f6536")
    } else
      BEAST[p.kind](x, 3, 6, 0, false, 1, false);
    d.append(
        el("span", "", list(p.names)),
        el("small", "",
           `${p.pen}, ${p.when}` +
               (p.ready ? `. ${p.ready} ${p.item} ready` :
                    p.young ? ". No honey yet: the bees come first" :
                              "")));
    if (p.hungry && p.feed.length) {
      const u = el("ul", "cost");
      u.append(...p.feed.map(([k, h, n]) => el("li", h >= n ? "got" : "", `${k} ${h}/${n}`)));
      d.append(u)
    }
    l.append(c, d);
    l.title = `Built by ${p.by}.${p.rune ? ` Rune: ${p.rune}.` : ""} C235 record: ${p.c235.join(" ")}`;
    return l
  }))
}
let WORN = "";
let reelKey = "";
function news() {
  const N = S.news, b = $("news");
  b.hidden = !N;
  if (!N)
    return;
  $("news-n").textContent = `${N.done} of ${N.of} today`;
  const w = Object.keys(N.showing);
  $("news-t").textContent = w.length ? `${w.join(" and ")} ${w.length > 1 ? "are" : "is"} watching a reel.` :
      N.stage ? N.stage + (N.title ? `: “${N.title}”` : "") :
      N.done >= N.of               ? "All of today's reels are made." :
                                     "The next story waits at the camp's computer.";
  const Z = N.set, said = Z ? line(Z, Date.now() / 1000 + off) : "", z = $("news-l");
  z.hidden = !said;
  z.textContent = said ? `On the prompter: “${said}”` : "";
  const k = JSON.stringify(N.reels);
  if (k === reelKey)
    return;
  if (document.querySelector("#reels video.on"))
    return;
  reelKey = k;  // never pull a video away from someone watching it
  $("reels").replaceChildren(...N.reels.map(r => {
    const l = document.createElement("li"), t = document.createElement("b"), s = document.createElement("small"),
          p = document.createElement("button");
    t.textContent = r.title;
    s.textContent = r.source + (r.ok ? "" : ", needs work");
    p.type = "button";
    p.textContent = "Play";
    p.setAttribute("aria-label", "Play: " + r.title);
    p.onclick = () => {
      const v = document.createElement("video");
      v.controls = v.autoplay = v.playsInline = true;
      v.className = "on";
      v.src = `/reels/${r.id}.mp4`;
      v.onended = () => v.className = "";
      p.replaceWith(v)
    };
    l.append(t, s, p);
    return l
  }))
}
/* the night: what they dreamt, the newest first */
let DREAMK = "", FILMK = "";
function films(N) {
  const w = N.seat;
  $("dreams-t").textContent = N.asleep ? `Fern and Moss are asleep until ${N.dawn}.` :
      w.length ? `${w.join(" and ")} ${w.length > 1 ? "are" : "is"} watching last night's reel.` :
                 "";
  const k = JSON.stringify(N.reels), b = $("dreams-r");
  if (k === FILMK || b.querySelector("video.on"))
    return;
  FILMK = k;
  b.replaceChildren(...N.reels.map((r, i) => {
    const p = el("button", "", ""),
          d = new Date(r.id + "T12:00").toLocaleDateString("en-US", {month: "long", day: "numeric"}),
          s = Math.round(r.seconds);
    p.type = "button";
    p.append(
        el("b", "", i ? d : "Play the dream reel"),
        el("small", "", `${i ? "" : "Night of " + d + ", "}${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`));
    p.onclick = () => {
      const v = document.createElement("video");
      v.controls = v.autoplay = v.playsInline = true;
      v.className = "on";
      v.src = `/dreams/${r.id}.mp4`;
      v.onended = () => v.className = "";
      p.replaceWith(v)
    };
    return p
  }))
}
function dreams() {
  const N = S.night, b = $("dreams");
  b.hidden = !N || !N.dreams.length && !N.asleep;
  if (b.hidden)
    return;
  films(N);
  const k = JSON.stringify([N.night, N.asleep, N.dreams.length]);
  if (k === DREAMK)
    return;
  DREAMK = k;
  const D = [...N.dreams].reverse(), n = D.length;
  $("dreams-n").textContent =
      n ? `${n} ${n === 1 ? "dream" : "dreams"} ${N.asleep ? "so far tonight" : "last night"}` : "";
  const row = d => {
    const l = el("li", d.bad ? "bad" : "", d.text);
    l.prepend(el("b", d.who, d.both ? "Both" : d.who));
    l.append(el("time", "", d.at + (d.bad ? ", a bad dream" : "")));
    return l
  };
  $("dreams-l").replaceChildren(...D.slice(0, 5).map(row));
  $("dreams-m").hidden = n < 6;
  $("dreams-m").firstElementChild.textContent = `${n - 5} earlier`;
  $("dreams-o").replaceChildren(...D.slice(5).map(row))
}
/* the insides of the cottages */
let ROOMK = "";
function homes() {
  const U = S.homes || {}, b = $("homes"), K = Object.keys(U);
  b.hidden = !K.length;
  if (!K.length)
    return;
  const cap = t => t[0].toUpperCase() + t.slice(1), a = x => (/^[aeiou]/.test(x) ? "an " : "a ") + x;
  const k = JSON.stringify([U, K.map(n => S.heroes[n].home)]);
  if (k === ROOMK)
    return;
  ROOMK = k;
  const list = $("rooms");
  if (list.children.length !== K.length)
    list.replaceChildren(...K.map(n => {
      const l = el("li"), c = el("canvas"), d = el("div");
      c.width = 180;
      c.height = 140;
      c.id = "r-" + n;
      c.setAttribute("role", "img");
      d.id = "h-" + n;
      l.append(c, d);
      return l
    }));
  K.forEach(n => {
    const H = U[n], who = Object.keys(S.heroes).filter(x => S.heroes[x].home === n), put = Object.entries(H.put),
          d = $("h-" + n);
    $("r-" + n).setAttribute(
        "aria-label",
        `${n}'s cottage: ${H.walls} walls, ${H.floor} floor` + (H.second ? `, ${a(H.second)}` : "") +
            (put.length ? ", " + put.map(([s, w]) => `${w} ${s}`).join(", ") : "") +
            (who.length ? `. ${who.join(" and ")} inside` : ""));
    const h = el("h3", n, n + "'s cottage "), q = [];
    h.append(
        el("small", "", who.length ? `${who.join(" and ")} ${who.length > 1 ? "are" : "is"} inside` : "nobody home"));
    q.push(
        h,
        el("p", "",
           `${cap(H.walls)} walls, ${H.floor} floor` +
               (H.rooms.length ? `. Built on: ${H.rooms.map(r => r.name).join(", ")}` : "") + "."));
    if (H.chest.length)
      q.push(el("p", "", `In the chest: ${H.chest.join(", ")}.`));
    if ((H.keeps || []).length)
      q.push(el("p", "", `Keepsakes from the camp shelf: ${H.keeps.join(", ")}.`));
    if (H.next) {
      q.push(el("p", "", `Next: the ${H.next.name}`));
      const u = el("ul", "cost");
      u.append(...H.next.cost.map(([k, g, c]) => el("li", g >= c ? "got" : "", `${k} ${g}/${c}`)));
      q.push(u)
    }
    d.replaceChildren(...q)
  });
  inside(true)
}
let LAST_IN = 0;
const COPY = {};
function inside(now) {
  const t = Date.now() / 1000;
  if (!now && (still || t - LAST_IN < .25))
    return;
  LAST_IN = t;
  for (const n in S.homes || {}) {
    const v = $("r-" + n);
    if (!v)
      continue;
    const q = v.getBoundingClientRect();
    if (!now && (q.bottom < 0 || q.top > innerHeight))
      continue;
    const In = {};
    for (const x in S.heroes)
      if (S.heroes[x].home === n)
        In[x] = [S.heroes[x].doing, S.purse && S.purse.heroes[x].wear];
    const mine = INV.filter(x => x.by === n).pop(), key = mine && mine.n + ":" + mine.adds.length;
    if (mine && (!COPY[n] || COPY[n][0] !== key))
      COPY[n] = [key, invention(mine)];
    homeRoom(
        v.getContext("2d"), n, S.homes[n],
        {t: still ? 0 : t, in : In, on: !!(S.news && S.news.showing[n]), last: COPY[n] && COPY[n][1]});
    if (In[n] && In[n][0] === "decorating")
      SIGN.decorating(v.getContext("2d"), 78, 88, still ? 0 : (t * 3 | 0) % 2)
  }
}
let SHELVES = "";
function market() {
  const U = S.purse && S.purse.shop, b = $("market");
  b.hidden = !U;
  if (!U)
    return;
  const k = JSON.stringify(U);
  if (k === SHELVES)
    return;
  SHELVES = k;
  $("market-t").textContent = U.season + " shelves";
  $("market-p").textContent = (U.merchant ? "The travelling merchant is here today. " : "") +
      `${U.core} more pieces are always here.` +
      (U.next ? ` ${
                    U.next === 1 ? "One more purchase" :
                                   U.next + " more purchases"} and the shop adds something for its regulars.` :
                "") +
      (U.leftovers && U.leftovers.pieces ?
           ` The merchant would buy ${U.leftovers.pieces} left-over ${
               U.leftovers.pieces === 1 ?
                   "thing" :
                   "things"} for ${U.leftovers.worth} ${U.leftovers.worth === 1 ? "coin" : "coins"}` +
               (U.leftovers.today < U.leftovers.worth ? `, ${U.leftovers.today} of them today.` : ".") :
                                                        "");
  const says = {today: "today only", season: "this season", merchant: "travelling merchant", regular: "for regulars"};
  $("goods").replaceChildren(...U.goods.map(x => {
    const l = el("li", x.shelf), c = el("canvas"), d = el("div");
    c.width = c.height = 24;
    good(c.getContext("2d"), x.id);
    c.setAttribute("aria-hidden", "true");
    d.append(
        el("span", "", x.name[0].toUpperCase() + x.name.slice(1)),
        el("small", "",
           says[x.shelf] + (x.has.length ? `, ${x.has.join(" and ")} ${x.has.length > 1 ? "have" : "has"} it` : "")));
    l.append(c, d, el("strong", "", `${x.price}`));
    return l
  }))
}
function purse() {
  const U = S.purse, b = $("purse");
  b.hidden = !U;
  if (!U)
    return;
  const save = (g, c) => g ? `saving for ${g.name}: ${Math.min(c, g.price)} of ${g.price}` : "nothing chosen yet";
  $("purse-t").textContent = U.titles.join(", ");
  const row = (n, c, g) => {
    const l = el("li"), i = el("i"), w = el("b");
    w.style.width = (g ? Math.min(100, 100 * c / g.price) : 0) + "%";
    i.append(w);
    l.append(el("span", "", n), el("strong", "", `${c} ${c === 1 ? "coin" : "coins"}`), i, el("small", "", save(g, c)));
    return l
  };
  $("purses").replaceChildren(
      ...Object.entries(U.heroes).map(([n, h]) => row(n, h.coins, h.goal)), row("The village", U.fund, U.goal));
  $("owned").textContent = U.village.length ? "The village owns: " + U.village.join(", ") : "";
  const w = JSON.stringify(Object.values(U.heroes).map(h => h.wear));
  if (w !== WORN) {
    WORN = w;
    for (const n in U.heroes) {
      const c = $("f-" + n).getContext("2d");
      c.clearRect(0, 0, 16, 24);
      hero(c, n, 0, 7, "down", 0, "", {...U.heroes[n].wear, pet: null})
    }
  }
}
/* inventions come on their own, and only when there is something new */
function inventions() {
  const v = S.village && S.village.inventions;
  if (!v || v === INVS)
    return;
  INVS = v;
  fetch("/inventions")
      .then(r => r.json())
      .then(L => {
        INV = L;
        change();
        chart();
        const cap = t => t[0].toUpperCase() + t.slice(1), b = $("inventions");
        b.hidden = !L.length;
        $("inv-n").textContent = `${L.length} so far`;
        $("inv").replaceChildren(...L.slice(-12).reverse().map(x => {
          const l = el("li"), c = invention(x);
          l.append(
              c, el("b", "", `${x.word} ${x.form}`),
              el("small", "",
                 `${x.of === "reeds" ? "reed" : x.of}, by ${x.by}${x.adds.length ? `, v${x.adds.length + 1}` : ""}`),
              el("small", "", x.rune ? `${x.at} · ${x.rune}` : x.at));
          l.title = `${cap(x.good)}.${x.rune ? ` Rune: ${x.rune}.` : ""} C235 record: ${x.c235.join(" ")}`;
          return l
        }))
      })
      .catch(() => {INVS = ""})
}
function tale() {
  const f = $("feed"), low = f.scrollHeight - f.scrollTop - f.clientHeight < 40;
  f.replaceChildren(...S.feed.map(e => {
    const l = el("li", e.who.split(" ")[0] + " " + e.kind);
    l.append(el("b", "", e.who), e.kind === "say" ? `: “${e.text}”` : (e.kind === "note" ? ": " : " ") + e.text);
    return l
  }));
  if (low)
    f.scrollTop = f.scrollHeight
}
function connect() {
  if (es)
    return;
  es = new EventSource("/events");
  es.onmessage = e => {
    LOST = false;
    S = JSON.parse(e.data);
    if (built && S.build !== built)
      return location.reload();
    built = S.build;
    const d = S.now - Date.now() / 1000;
    off = off ? Math.max(off - .01, Math.min(off + .5, d > off ? d : off * .9 + d * .1)) : d;
    words()
  };
  es.onerror = () => {
    LOST = true;
    $("banner").hidden = false;
    $("banner").textContent = "Lost sight of the heroes. Looking again."
  }
}
document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    es && es.close();
    es = null
  } else
    connect()
});
/* the land, again whenever the heroes have opened more of it: areas that did not change keep their pictures */
let AREAS = 0, asking = false;
function lay(m) {
  m.screens.forEach(s => {
    const o = LAND[s.at];
    if (o && o.rows.join() === s.rows.join())
      return;
    LAND[s.at] = s;
    s.live = [];
    s.rows.forEach((row, y) => [...row].forEach((k, x) => "~FGDLhv".includes(k) && s.live.push([x, y, k])))
  });
  FINDS = m.finds;
  NODES = m.nodes || {};
  AREAS = m.areas
}
function more() {
  if (asking || !S.growth || S.growth.areas === AREAS)
    return;
  asking = true;
  fetch("/map")
      .then(r => r.json())
      .then(m => {
        lay(m);
        change();
        chart()
      })
      .catch(() => {})
      .finally(() => {setTimeout(() => {asking = false}, 3000)})
}
fetch("/map").then(r => r.json()).then(m => {
  lay(m);
  connect();
  requestAnimationFrame(frame)
});
