"use strict";
/* The people of the heroes' own settlements: one for each building that stands, in the clothes of the settlement's age.
   Where they are follows from the clock alone, as with the other peoples. When a world ends, everyone who has been
   warned walks to the shelter: these people and the other peoples alike. Needs art.js, the era files, folk.js and
   doom.js before it; game.js names the age's clothes. */
const DWELLER = [
  {hair: "#3a2a1c", skin: "#e8b88f", cloak: "#8a7a5a", dark: "#665a40", trim: "#d9cdb0"},
  {hair: "#d8cfc0", skin: "#c98f66", cloak: "#6f8a6a", dark: "#4f6650", trim: "#cfd9c2"},
  {hair: "#7a4a26", skin: "#a8714a", cloak: "#9a6a52", dark: "#74503c", trim: "#e3cdb6"},
  {hair: "#1f1a16", skin: "#f3c7a0", cloak: "#7d7f8c", dark: "#5b5d68", trim: "#d5d7e0"},
  {hair: "#c9a24a", skin: "#d9a67c", cloak: "#a08a4a", dark: "#776634", trim: "#ece0b4"}
];
DWELLER.forEach((k, i) => {LOOK["villager " + i] = k});
/* what each does by their building, by what the building is for: the sign over their head and which way they face.
   An era without a row here has villagers who stand by their building */
const DWELLER_SIGN = {
  1: {
    bed: () => CRAFT_SIGN.hides,
    bench: () => CRAFT_SIGN.flint,
    study: () => SIGN.painting,
    news: () => SIGN.drumming
  },
  2: {
    bed: () => SIGN2.sweeping,
    bench: () => CRAFT_SIGN2.pot,
    study: () => CRAFT_SIGN2.tablet,
    news: () => SIGN2.heralding
  },
  3: {
    bed: () => SIGN3.sweeping,
    bench: () => CRAFT_SIGN3.iron,
    study: () => CRAFT_SIGN3.book,
    news: () => SIGN3["crying the news"]
  }
};
const dwellerLook = (e, i) => (e.n * 2 + i) % DWELLER.length;
/* one of them, 16 x 16 like the heroes */
function dweller(c, e, i, X, Y, dir, step) {
  const n = "villager " + dwellerLook(e, i);
  X |= 0;
  Y |= 0;
  body(c, n, X, Y, dir, step ? 1 : 0, "", LOOK[n]);
  lookOf(e.n).dress(c, n, X, Y, dir)
}
/* e: one settlement of the state, i: which of its people, now: seconds, asleep: it is night. Tiles of the world */
function dwelling(e, i, now, asleep) {
  const F = e.folk, v = F[i];
  if (asleep)
    return {inside: true};
  const n = e.n * 5 + i, at = [v.at[0] + .1, v.at[1] + .1], C = 150 + n % 5 * 19, u0 = now + n * 41,
        cyc = Math.floor(u0 / C), u = u0 - cyc * C, others = F.filter((_, j) => j !== i), fire = v.way[0],
        fireside = !others.length || rnd(cyc, n, 33) < .5, o = others[rnd(n, cyc, 34) * others.length | 0],
        by = [fire[0] + (i - (F.length - 1) / 2) * .9, fire[1] + .4], home = [at, ...[...v.way].reverse()],
        there = fireside ? [...home, by] : [...home, ...o.way.slice(1), [o.at[0] - 1, o.at[1] + .2]],
        L = lengthOf(there) / PACE2, work = C - 2 * L - STAY2, step = (now * 6 | 0) % 2,
        sweeps = v.role === "bed" && e.n > 1;
  if (u < work || work < 12) { /* at their work; one whose way is too long for the day stays there */
    const env = work < 12 ? 1 : Math.min(1, u / 3, (work - u) / 3), sway = Math.sin(u * (sweeps ? .45 : .21));
    return {
      x: at[0] + sway * env * (sweeps ? 1.1 : .3), y: at[1],
          dir: sweeps                             ? (Math.cos(u * .45) > 0 ? "right" : "left") :
          v.role === "news" || v.role === "great" ? "down" :
                                                    "up",
          step: sweeps && env > .2 ? step : 0, doing: v.role === "news" && u % 24 > 13 ? "" : v.role
    }
  }
  const w = u - work; /* on the way, a while there, and back */
  if (w < L)
    return {...along(there, w * PACE2), step};
  if (w < L + STAY2)
    return {x: there[there.length - 1][0], y: there[there.length - 1][1], dir: fireside ? "up" : "right", step: 0};
  return { ...along([...there].reverse(), (w - L - STAY2) * PACE2), step }
}
/* everybody of one settlement who is outside, on its screen. gone: who has left for the shelter */
function dwellers(c, e, ox, oy, now, asleep, gone) {
  (e.folk || [])
      .map((_, i) => [dwelling(e, i, now, asleep), i])
      .filter(a => !a[0].inside && !(gone && gone(a[1])))
      .sort((a, b) => a[0].y - b[0].y)
      .forEach(([v, i]) => {
        const X = (v.x - ox) * T | 0, Y = (v.y - oy) * T - 2 | 0, k = DWELLER_SIGN[e.n],
              s = v.doing && k && k[v.doing] && k[v.doing]();
        dweller(c, e, i, X, Y, v.dir, v.step);
        s && s(c, X, Y - (s === SIGN2.sweeping || s === SIGN3.sweeping ? 0 : 17), (now * 3 | 0) % 2)
      })
}
/* ---- the end of a world: the walk to the shelter ----
   D.flee[area] = {t, way}: when a hero warned those who live there, and the way from their fire to the camp. Each
   sets out a moment after the one before, from where they were, and walks fast enough to be inside before it strikes.
   from(t): where they are at that time in their daily life. null: not on the way (not warned yet); gone: inside */
const DOOM_DOOR = [DOOM_AT[0] + 2, DOOM_AT[1] + 1.9];
function fleeing(D, key, i, from, now) {
  const F = D && D.stage === "warn" && D.flee && D.flee[key];
  if (!F)
    return null;
  const start = F.t + 2 + i * 1.6;
  if (now < start)
    return null;
  const a = from(start), path = [...(a ? [[a.x, a.y]] : []), ...F.way, DOOM_DOOR], l = lengthOf(path),
        pace = Math.max(PACE2 * 1.3, l / Math.max(8, D.until - start - 8)), d = (now - start) * pace;
  return d >= l ? {gone: true} : {...along(path, d), step: (now * 9 | 0) % 2}
}
/* everybody who is on the way, on the screen cx, cy. now: the game's clock; own: the clock daily life is told by */
function exodus(c, S, cx, cy, ox, oy, now, own) {
  const D = S.doom, out = [];
  if (!D || D.stage !== "warn" || !D.flee)
    return;
  const add = (key, i, from, draw) => {
    const v = fleeing(D, key, i, from, now);
    v && !v.gone && Math.floor(v.x / SW) === cx && Math.floor(v.y / SH) === cy && out.push([v, draw])
  }, seen = v => v.inside ? null : v;
  for (const e of S.era ? S.era.homes : [])
    (e.folk || [])
        .forEach(
            (_, i) =>
                add(e.area.join(), i, t => seen(dwelling(e, i, t - now + own, false)),
                    (v, X, Y) => dweller(c, e, i, X, Y, v.dir, v.step)));
  for (const q of S.neighbours || [])
    TRADE2.forEach(
        (_, i) =>
            add(q.area.join(), i, t => seen(life2(q, i, t - now + own, false)),
                (v, X, Y) => villager(c, q.people, i, X, Y, v.dir, v.step)));
  out.sort((a, b) => a[0].y - b[0].y).forEach(([v, draw]) => draw(v, (v.x - ox) * T | 0, (v.y - oy) * T - 2 | 0))
}
