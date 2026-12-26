"use strict";
/* The look of Prehistory. A frozen set: once live it is not edited, later eras bring files of their own. Used only in areas opened in that era. */
const pen = (c, X, Y) => (x, y, w, h, k) => R(c, X + x | 0, Y + y | 0, w | 0, h | 0, k);
const stoneAt = i => {
  const a = (i * 5 % 12) * Math.PI / 6 - Math.PI / 2;
  return [64 + Math.cos(a) * 53, 46 + Math.sin(a) * 29]
};  // twelve places on a ring, filled here and there
const monolith = (c, x, y, h, i) => {
  const w = 9 + i % 3;
  R(c, x - w / 2 - 1 | 0, y - 2 | 0, w + 5, 3, "rgba(20,30,25,.35)");
  R(c, x - w / 2 | 0, y - h | 0, w, h, "#8b909c");
  R(c, x - w / 2 + 1 | 0, y - h - 2 | 0, w - 3, 2, "#9aa0ab");
  R(c, x - w / 2 | 0, y - h | 0, 2, h, "#aeb4bf");
  R(c, x + w / 2 - 2 | 0, y - h + 2 | 0, 2, h - 2, "#6c717d");
  R(c, x - 1 | 0, y - h + 6 + i % 4 * 2 | 0, 3, 1, "#6c717d");
  if (i % 3 === 1)
    R(c, x - w / 2 | 0, y - 4 | 0, 4, 3, "#6c9a4f")
};
Object.assign(THING, {
  hidetent(c, X, Y) {
    const q = pen(c, X - 4, Y - 16);
    q(8, 62, 56, 3, "rgba(20,30,25,.3)");
    q(28, 2, 2, 12, "#6d4524");
    q(42, 2, 2, 12, "#6d4524");
    for (let i = 0; i < 26; i++)
      q(36 - i * 1.15 - 2, 10 + i * 2, i * 2.3 + 4, 2, i % 6 === 5 ? "#8a6238" : i % 2 ? "#b88a56" : "#c2955f");
    for (let i = 0; i < 13; i++)
      q(36 - i * .55 - 2, 36 + i * 2, i * 1.1 + 4, 2, "#3b2614");
    for (const [a, b] of [[24, 38], [20, 46], [47, 40], [52, 50]]) {
      q(a, b, 4, 2, "#8e3b2a");
      q(a + 1, b - 2, 2, 6, "#8e3b2a")
    }
  },
  knappingplace(c, X, Y) {
    const q = pen(c, X - 4, Y - 16);
    q(5, 61, 28, 2, "rgba(20,30,25,.3)");
    q(6, 50, 26, 12, "#8b909c");
    q(6, 50, 26, 3, "#aab0bb");
    q(9, 54, 4, 3, "#6c717d");
    q(24, 48, 5, 3, "#3a3f4a");
    q(12, 47, 6, 3, "#5f6570");
    for (const [a, b] of [[3, 60], [34, 61], [29, 63], [36, 57]])
      q(a, b, 3, 2, "#5f6570");
    for (const x of [40, 64])
      q(x, 26, 2, 36, "#6d4524");
    q(38, 28, 30, 2, "#8f6536");
    for (const [a, k] of [[43, "#a8523c"], [50, "#c2955f"], [57, "#a8523c"]]) {
      q(a, 30, 5, 14, k);
      q(a, 42, 5, 2, "#7a4a24")
    }
  },
  paintedcave(c, X, Y, w, h, v) {
    const q = pen(c, X - 4, Y - 16), n = v && v.paintings || 0;
    q(0, 18, 72, 46, "#77717a");
    q(6, 8, 56, 14, "#8a848c");
    q(16, 2, 34, 8, "#9a949b");
    q(0, 60, 72, 4, "#565159");
    q(8, 22, 56, 36, "#b59a78");
    q(8, 22, 56, 2, "#97805f");
    for (const [a, b] of [[13, 27], [52, 40]]) {
      q(a, b + 3, 6, 5, "#8e3b2a");
      for (let i = 0; i < 4; i++)
        q(a + i * 2 - 1, b, 1, 3, "#8e3b2a")
    }
    for (let i = 0; i < Math.min(n, 8); i++) {
      const a = [25, 38, 25, 38, 11, 51, 11, 51][i], b = [27, 27, 44, 44, 45, 27, 37, 34][i],
            k = i % 2 ? "#3b2a20" : "#6b3a24";
      q(a, b + 3, 8, 4, k);
      q(a + 7, b + 1, 3, 3, k);
      q(a + 9, b, 1, 1, k);
      for (const x of [1, 3, 6])
        q(a + x, b + 7, 1, 3, k)
    }
  },  // one running animal for each note, up to eight
  signalrock(c, X, Y) {
    const q = pen(c, X - 4, Y - 16);
    q(36, 61, 32, 3, "rgba(20,30,25,.3)");
    q(38, 20, 26, 44, "#8b909c");
    q(42, 14, 16, 8, "#9aa0ab");
    q(38, 20, 4, 44, "#aab0bb");
    for (const [a, b] of [[46, 28], [52, 36], [46, 44]]) {
      q(a, b, 8, 2, "#8e3b2a");
      q(a + 3, b - 3, 2, 8, "#8e3b2a")
    }
    q(8, 48, 20, 16, "#8a5a2e");
    q(7, 45, 22, 4, "#e6cba0");
    for (let i = 0; i < 4; i++)
      q(9 + i * 5, 50, 1, 13, "#e6cba0")
  },
  stonecircle(c, X, Y, w, h, v) {
    const n = v && v.stones != null ? v.stones : 12;
    disc2(c, X + 64, Y + 46, 58, 33, "rgba(120,96,60,.35)");
    Array.from({length: n}, (_, i) => [...stoneAt(i), i])
        .sort((a, b) => a[1] - b[1])
        .forEach(([x, y, i]) => monolith(c, X + x, Y + y, 24 + i * 7 % 9, i));
    if (n >= 12) {
      R(c, X + 54, Y + 42, 20, 7, "#77717a");
      R(c, X + 54, Y + 40, 20, 4, "#aab0bb")
    }
  },
  hearth(c, X, Y) {
    for (const [a, b] of [[0, 11], [3, 14], [8, 15], [12, 13], [14, 9], [1, 7], [11, 6]])
      R(c, X + a, Y + b - 2, 4, 3, "#8b909c"), R(c, X + a, Y + b - 2, 4, 1, "#aab0bb");
    R(c, X + 4, Y + 9, 8, 4, "#3b2614")
  },
  gatestone(c, X, Y) {
    R(c, X + 2, Y + 13, 13, 2, "rgba(20,30,25,.35)");
    R(c, X + 3, Y - 9, 10, 23, "#8b909c");
    R(c, X + 5, Y - 11, 6, 2, "#9aa0ab");
    R(c, X + 3, Y - 9, 2, 23, "#aeb4bf");
    R(c, X + 6, Y - 5, 5, 1, "#8e3b2a");
    R(c, X + 10, Y - 5, 1, 5, "#8e3b2a");
    R(c, X + 6, Y, 5, 1, "#8e3b2a");
    R(c, X + 6, Y - 3, 1, 4, "#8e3b2a");
    R(c, X + 8, Y - 3, 2, 2, "#8e3b2a")
  },
  torch(c, X, Y) {
    R(c, X + 7, Y + 2, 2, 13, "#6d4524");
    R(c, X + 5, Y, 6, 4, "#4a3524")
  },
  /* earth worn bare around the fire and on the ways to what stands there: v = tiles */
  worn(c, X, Y, w, h, v) {
    v.forEach(([x, y]) => {
      const n = rnd(x, y, 11);
      R(c, x * T, y * T, T, T, n > .5 ? "rgba(122,92,56,.62)" : "rgba(134,102,62,.58)");
      for (let i = 0; i < 4; i++)
        R(c, x * T + (rnd(x, y, i + 3) * 13 | 0), y * T + (rnd(y, x, i + 5) * 14 | 0), 3, 1,
          i % 2 ? "rgba(82,60,34,.5)" : "rgba(190,156,104,.45)")
    })
  }
});
const disc2 = (c, x, y, a, b, k) => {
  for (let j = -b; j < b; j++) {
    const w = a * Math.sqrt(1 - (j + .5) * (j + .5) / (b * b)) | 0;
    R(c, x - w, y + j, w * 2, 1, k)
  }
};
const flame = (c, X, Y, t, big) => {
  const f = (t * 8 | 0) % 3;
  if (big) {
    R(c, X + 5 - f % 2, Y + 2 + f, 7, 9 - f, "#e8642c");
    R(c, X + 6, Y + 6 + f % 2, 4, 5, "#f9c74f")
  } else {
    R(c, X + 6 - f % 2, Y - 4 + f, 4, 5 - f, "#e8642c");
    R(c, X + 7, Y - 2 + f % 2, 2, 3, "#f9c74f")
  }
};
/* stone number i on its way up: a pit, the stone lying, tipping, upright */
function upright(c, X, Y, i, p) {
  const [x, y] = stoneAt(i), h = 24 + i * 7 % 9, a = X + x, b = Y + y;
  R(c, a - 8, b - 3, 17, 5, "#5b4630");
  if (p < .2)
    return;
  if (p >= .8)
    return monolith(c, a, b, h, i);
  const k = p < .4 ? 0 : (p - .4) / .4, s = i % 2 ? 1 : -1;
  c.save();
  c.translate(a, b);
  c.rotate(s * (1 - k) * 1.45);
  if (p < .4)
    c.translate(0, s * 0 - (1 - (p - .2) / .2) * 26);
  monolith(c, 0, 0, h, i);
  c.restore();
  for (let n = 0; n < 9; n++)
    R(c, a - s * (3 + n * 2.4), b - h * Math.max(.2, k) + n * h * .09, 2, 1, "#e6cba0")
}
/* what belongs on the ground of an area of the era: e = one settlement of the state, built = what stands there */
function settled(e, ox, oy, built) {
  const L = [], fires = [], [hx, hy] = [e.hearth[0] - ox, e.hearth[1] - oy], W = new Map(),
        mark = (x, y) => x > 0 && y > 0 && x < SW - 1 && y < SH - 1 && W.set(x + "," + y, [x, y]);
  if (e.begun) {
    for (let i = -2; i < 3; i++)
      for (let j = -1; j < 3; j++)
        Math.abs(i) + Math.abs(j) < 4 && mark(hx + i, hy + j);
    built.forEach(b => {
      let x = b.plot[0] - ox + 1 + (b.plot[2] > 4 ? 2 : 0), y = b.plot[1] - oy + b.plot[3];
      const [w, v] = [hx, hy + 1];
      for (let i = 0; i < 60 && (x !== w || y !== v); i++) {
        mark(x, y);
        if (x !== w)
          x += x < w ? 1 : -1;
        else
          y += y < v ? 1 : -1
      }
    });
    L.push(["worn", 0, -1, 0, 0, [...W.values()]]);
    L.push(["hearth", hx, hy, 1, 1, 0])
  }
  L.push(["gatestone", e.gate[0] - ox, e.gate[1] - oy, 1, 1, 0]);
  e.torches.forEach(([x, y]) => L.push(["torch", x - ox, y - oy, 1, 1, 0]));
  if (e.stones && !built.some(b => b.kind === "stone circle"))
    L.push(["stonecircle", e.circle[0] - ox, e.circle[1] - oy, 8, 5, {stones: e.stones}]);
  return L
}
/* hides over the clothes; drawn after the hero */
function hides(c, X, Y, dir) {
  X |= 0;
  Y |= 0;
  const q = pen(c, X, Y);
  q(4, 8, 8, 5, "#9a6a3c");
  for (const [a, b] of [[5, 9], [9, 10], [7, 12]])
    q(a, b, 1, 1, "#5b3a22");
  q(3, 8, 10, 1, "#d8c29a");
  if (dir === "up")
    q(5, 9, 6, 3, "#855a32")
}
Object.assign(SIGN, {
  practising(c, X, Y, f) {
    R(c, X + 4, Y + 4, 8, 2, "#8f6536");
    R(c, X + 7 + f, Y - 2, 1, 7, "#c08a58");
    R(c, X + 6 + f, Y + 2 - f, 3, 2, f ? "#f9c74f" : "#e8642c")
  },
  painting(c, X, Y, f) {
    R(c, X + 3, Y + 3, 6, 4, "#8e3b2a");
    for (let i = 0; i < 4; i++)
      R(c, X + 3 + i * 2 - (i > 2 ? 1 : 0), Y, 1, 3, "#8e3b2a");
    R(c, X + 10 + f, Y + 1, 1, 6, "#c08a58");
    R(c, X + 10 + f, Y, 1, 2, "#fdf3cf")
  },
  drumming(c, X, Y, f) {
    R(c, X + 4, Y + 2, 8, 6, "#8a5a2e");
    R(c, X + 3, Y + 1, 10, 2, "#e6cba0");
    R(c, X + 4 + f * 5, Y - 3 + f, 1, 4, "#fdf3cf");
    R(c, X + 11 - f * 5, Y - 2 - f, 1, 4, "#fdf3cf")
  },
  feasting(c, X, Y, f) {
    R(c, X + 4, Y + 1, 7, 5, "#a8523c");
    R(c, X + 11, Y + 3, 4, 1, "#f7f1e1");
    R(c, X + 14, Y + 2, 1, 3, "#f7f1e1");
    R(c, X + 5 + f * 3, Y - 2, 1, 2, "rgba(255,255,255,.7)")
  },
  "at the painted cave"(c, X, Y, f) { SIGN.painting(c, X, Y, f) }
});

/* signs for work that is known by what is made, not by the word for it; signOf() asks here first */
const CRAFT_SIGN = {
  flint(c, X, Y, f) {
    R(c, X + 3, Y + 4, 7, 5, "#6c717d");
    R(c, X + 4, Y + 3, 5, 2, "#aab0bb");
    const y = f ? 1 : -3;
    R(c, X + 9, Y + y, 4, 4, "#8b909c");
    R(c, X + 9, Y + y, 4, 1, "#c9cdd6");
    if (f) {
      R(c, X + 11, Y + 6, 2, 1, "#fdf3cf");
      R(c, X + 13, Y + 4, 1, 1, "#fdf3cf");
      R(c, X + 1, Y + 2, 2, 1, "#fdf3cf")
    }
  },
  hides(c, X, Y, f) {
    R(c, X + 2, Y - 3, 1, 12, "#6d4524");
    R(c, X + 13, Y - 3, 1, 12, "#6d4524");
    R(c, X + 2, Y - 3, 12, 1, "#6d4524");
    R(c, X + 4, Y - 1, 8, 8, "#c2955f");
    R(c, X + 5, Y + 7, 6, 1, "#a87a45");
    R(c, X + 3, Y, 1, 1, "#fdf3cf");
    R(c, X + 12, Y, 1, 1, "#fdf3cf");
    R(c, X + 5, Y + 1 + f * 3, 6, 1, "#8a6238");
    R(c, X + 10, Y + f * 3, 3, 2, "#c9cdd6")
  },
  "painting on stone"(c, X, Y, f) { SIGN.painting(c, X, Y, f) }
};
CRAFT_SIGN["knapping flint"] = CRAFT_SIGN.flint;
CRAFT_SIGN["working hides"] = CRAFT_SIGN.hides;
Object.assign(SIGN, {
  thinking(c, X, Y, f) {
    for (let i = 0; i < 3; i++)
      R(c, X + 3 + i * 4, Y + 6 - (i === 1 ? 1 - f : f), 2, 2, "rgba(253,243,207,.9)")
  },
  waiting(c, X, Y, f) { SIGN.thinking(c, X, Y, f) },
  "at home"(c, X, Y, f) {
    R(c, X + 4, Y + 3, 7, 6, "#fdf3cf");
    R(c, X + 5, Y + 3, 5, 1, "#8f5a2b");
    R(c, X + 11, Y + 4, 2, 3, "#fdf3cf");
    R(c, X + 3, Y + 9, 9, 1, "#d9c48c");
    R(c, X + 5 + f, Y - 1, 1, 3, "rgba(255,255,255,.8)");
    R(c, X + 8 - f, Y - 2, 1, 3, "rgba(255,255,255,.8)")
  },
  visiting(c, X, Y, f) { SIGN["at home"](c, X, Y, f) },
  working(c, X, Y, f) {
    R(c, X + 3, Y, 9, 9, "#fdf3cf");
    R(c, X + 3, Y, 9, 1, "#d9c48c");
    R(c, X + 5, Y + 3, 5, 1, "#9c8a68");
    R(c, X + 5, Y + 5, f ? 5 : 2, 1, "#9c8a68");
    for (let i = 0; i < 5; i++)
      R(c, X + 8 + i + f * 2, Y + 4 - i, 2, 1, "#f7f1e1")
  },
  unlocking(c, X, Y, f) {
    R(c, X + 3, Y + 1, 5, 5, "#f2c14e");
    R(c, X + 5, Y + 3, 1, 1, "#6d4524");
    R(c, X + 8, Y + 3, 6, 1, "#f2c14e");
    R(c, X + 11, Y + 4, 1, 2 - f, "#f2c14e");
    R(c, X + 13, Y + 4, 1, 1 + f, "#f2c14e")
  },
  decorating(c, X, Y, f) {
    R(c, X + 4, Y - 1, 8, 7, "#6d4524");
    R(c, X + 5, Y, 6, 5, f ? "#8fd8e8" : "#f4a6c0");
    R(c, X + 7, Y + 2, 2, 2, "#f9d56e");
    R(c, X + 12 + f, Y + 3, 4, 2, "#b3b8c2");
    R(c, X + 13 + f, Y + 5, 1, 4, "#c08a58")
  }
});
/* somebody is inside: their face at the cottage's window, and over the roof what they are doing there. X, Y: the middle of the doorstep */
function within(c, n, i, X, Y, doing, f) {
  const fern = n === "Fern", x = X - 15 + i * 25, y = Y - 19;
  R(c, x, y + 1, 6, 7, "#f2c79c");
  R(c, x - (fern ? 1 : 0), y, fern ? 8 : 6, fern ? 3 : 2, fern ? "#b04a2a" : "#3f4a94");
  if (!fern)
    R(c, x + 1, y - 1, 4, 1, "#3f4a94");
  R(c, x + 1, y + 4, 1, 1, "#2b1d14");
  R(c, x + 4, y + 4, 1, 1, "#2b1d14");
  const s = SIGN[doing];
  if (s)
    s(c, X - 18 + i * 20, Y - 72, f)
}
/* the sign over a busy hero's head, or nothing */
SIGN["checking the gauges"] = (c, X, Y, f) => {
  R(c, X + 4, Y, 8, 1, "#b3b8c2");
  R(c, X + 3, Y + 1, 10, 1, "#b3b8c2");
  R(c, X + 2, Y + 2, 12, 5, "#e9edf2");
  R(c, X + 2, Y + 7, 12, 1, "#8b909c");
  R(c, X + 3, Y + 5, 2, 1, "#6fae5c");
  R(c, X + 7, Y + 2, 2, 1, "#f2c14e");
  R(c, X + 11, Y + 5, 2, 1, "#d9534f");
  R(c, X + 7, Y + 6, 2, 1, "#2b3440");
  for (let i = 1; i < 4; i++)
    R(c, X + 7 + (f ? i : -i), Y + 6 - i, 1, 1, "#2b3440")
};  // a dial whose needle swings; in the first age, a tally stick
const ERA_SIGN = {};  // each era's drawing file puts its own signs in
const signOf = (h, era) =>
    h.work && !h.work.site && CRAFT_SIGN[h.work.what] || (ERA_SIGN[era] || {})[h.doing] || SIGN[h.doing];
/* backend work the way of Prehistory. The seats and steps mean the same as in the news studio; the pictures and words are the reel's own */
const SIGN1 = {
  "checking the gauges"(c, X, Y, f) {
    R(c, X + 7, Y - 1, 2, 10, "#8f6536");
    for (let i = 0; i < 4; i++)
      R(c, X + 6, Y + 1 + i * 2, (f ? i % 2 : 1 - i % 2) ? 4 : 2, 1, "#fdf3cf");
    R(c, X + 11, Y + 7, 3, 2, "#b3b8c2")
  },
  sweeping(c, X, Y, f) {
    const x = X + (f ? 12 : 14);
    R(c, x, Y + 2, 1, 8, "#6d4a2a");
    R(c, x - 3, Y + 9, 7, 4, "#4f7a3c");
    R(c, x - 4, Y + 11, 3, 3, "#6b9a4a");
    R(c, x + 2, Y + 12, 3, 2, "#6b9a4a");
    R(c, x - 1, Y + 12, 2, 3, "#3d6130");
    R(c, X + (f ? 19 : 17), Y + 13, 1, 1, "rgba(230,225,210,.7)")
  }
};
ERA_SIGN[1] = SIGN1;
/* an outage is a mammoth here, in one of four furs. 48x52 like the others */
const MAMMOTH = [["#7a5238", "#553522"], ["#8c5a34", "#5f3a20"], ["#6a5a56", "#463a38"], ["#94704e", "#664a32"]].map(
    ([a0, b]) => (c, X, Y, f, hurt) => {
      const a = hurt ? "#f3e6d6" : a0, q = pen(c, X, Y);
      q(4, 46, 42, 5, "rgba(15,20,25,.4)");
      for (const x of [17, 26, 36])
        q(x, 36, 7, 12, b);
      q(16, 14 - f, 30, 24, a);
      q(20, 9 - f, 16, 6, a);
      q(45, 18 - f, 2, 12, b);
      for (let i = 0; i < 7; i++)
        q(16 + i * 4, 36 - f, 3, 4 + (i % 2) * 3, b);
      q(3, 8 - f, 19, 20, a);
      q(6, 4 - f, 12, 5, b);
      q(18, 12 - f, 6, 10, b);
      q(8, 15 - f, 3, 3, "#ffe08a");
      q(9, 16 - f, 1, 2, "#2b1d14");
      q(2, 26 - f, 5, 8, a);
      q(1, 33 - f, 5, 7, a);
      q(-1 + f * 2, 39 - f, 6, 4, b);
      q(9, 27 - f, 3, 8, "#fdf3cf");
      q(6, 34 - f, 5, 3, "#fdf3cf");
      q(2, 31 - f, 3, 5, "#fdf3cf");
      q(14, 27 - f, 3, 7, "#e9dcc0");
      q(11, 33 - f, 5, 3, "#e9dcc0")
    });
const DESKS1 = {
  script: [[196, 206], [438, 204]],
  wait: [[196, 206], [330, 206]],
  pictures: [[438, 206], [372, 118]],
  voice: [[196, 206], [340, 208]],
  captions: [[196, 206], [340, 206]],
  edit: [[508, 196], [566, 196]],
  done: [[196, 252], [330, 252]],
  static: [[196, 206], [330, 206]]
};
const FACE1 = {
  script: ["down", "left"],
  wait: ["right", "left"],
  pictures: ["up", "up"],
  voice: ["right", "left"],
  captions: ["right", "left"],
  edit: ["down", "down"],
  done: ["down", "down"],
  static: ["right", "left"]
};
function studio1(c, n, who, pics, t, now) {
  const k = n.step, q = (x, y, w, h, f) => R(c, x | 0, y | 0, w | 0, h | 0, f), beat = t * 3 | 0, lit = k !== "static",
        small = k === "wait";
  /* the cave: rock, a rough roof, trodden earth */
  q(0, 0, PW, PH, "#57453f");
  for (let i = 0; i < 46; i++)
    q(rnd(i, 1) * PW, rnd(i, 2) * 200, 20 + rnd(i, 3) * 46, 4 + rnd(i, 4) * 9, i % 2 ? "#604d46" : "#4d3c37");
  for (let i = 0; i < PW / 20; i++)
    q(i * 20, 0, 20, 5 + rnd(i, 7) * 11, "#33262a");
  q(0, 214, PW, 8, "#3c2c29");
  q(0, 222, PW, PH - 222, "#7a573a");
  for (let i = 0; i < 70; i++)
    q(rnd(i, 5) * PW, 226 + rnd(i, 6) * (PH - 230), 6 + rnd(i, 8) * 12, 2, i % 3 ? "#6b4a30" : "#896543");
  /* firelight on the wall */
  if (lit) {
    const g = c.createRadialGradient(290, 236, 10, 290, 200, small ? 120 : 300 + beat % 2 * 8);
    g.addColorStop(0, "rgba(255,176,84,.42)");
    g.addColorStop(1, "rgba(255,150,60,0)");
    c.fillStyle = g;
    c.fillRect(0, 0, PW, PH)
  }
  /* the paintings, one for each picture that is really there; the others are only chalked out */
  const of = Math.max(n.of, n.shots.length) || 5, step = Math.min(58, Math.floor(366 / of)), w = step - 10,
        h = Math.round(w * 1.75), x0 = 136 + (366 - step * of >> 1);
  for (let i = 0; i < of; i++) {
    const x = x0 + i * step + 3, p = pics[i];
    if (i < n.shots.length) {
      q(x - 3, 18, w + 6, h + 4, "#a98a68");
      q(x - 2, 17, w + 3, h + 7, "#a98a68");
      if (p && p.complete && p.naturalWidth) {
        c.drawImage(p, x, 20, w, h);
        c.fillStyle = "rgba(150,84,40,.22)";
        c.fillRect(x, 20, w, h)
      } else
        q(x, 20, w, h, "#8e5a3c");
      for (const [a, b] of [[0, 0], [w - 4, 0], [0, h - 4], [w - 4, h - 4]])
        q(x + a, 20 + b, 4, 4, "#a98a68")
    } else
      for (let j = 0; j < 6; j++) {
        q(x + j * w / 6, 20, w / 12, 2, "#8d7a6c");
        q(x + j * w / 6, 18 + h, w / 12, 2, "#8d7a6c");
        q(x, 20 + j * h / 6, 2, h / 12, "#8d7a6c");
        q(x + w - 2, 20 + j * h / 6, 2, h / 12, "#8d7a6c")
      }
  }
  /* handprints, and a ledge to reach the wall from */
  for (const [a, b, f] of [[40, 60, "#8e3b2a"], [78, 92, "#b8793a"], [560, 52, "#8e3b2a"], [594, 88, "#2f2524"]]) {
    q(a, b + 8, 16, 14, f);
    for (let i = 0; i < 4; i++)
      q(a + i * 4, b - (i % 3 ? 2 : 0), 3, 11, f);
    q(a - 5, b + 11, 6, 4, f)
  }
  q(352, 166, 92, 52, "#6d5b54");
  q(352, 166, 92, 5, "#85716a");
  q(360, 184, 30, 4, "#5b4a45");
  q(402, 198, 34, 4, "#5b4a45");
  for (const [a, f] of [[424, "#8e3b2a"], [434, "#d9a03c"]]) {
    q(a, 159, 8, 7, "#4a3a34");
    q(a + 1, 158, 6, 2, f)
  }
  const at = DESKS1[k],
        sprite =
            (name, r) => {
              const [X, Y] = at[r], hop = k === "done" && t ? -Math.abs(Math.sin(t * 5 + r)) * 7 : 0, d = FACE1[k][r];
              c.save();
              c.translate(X, Y + hop | 0);
              c.scale(3, 3);
              hero(c, name, 0, 0, d, k === "edit" && beat % 2, k === "done" ? "hold" : "", who[name]);
              hides(c, 0, 0, d);
              c.restore()
            },
        names = Object.keys(who), R0 = x => x === n.anchor ? 0 : 1, all = () => names.forEach(x => sprite(x, R0(x))),
        has = r => names.some(x => R0(x) === r);
  if (k !== "done")
    all();
  /* the story fire */
  for (let i = 0; i < 9; i++)
    q(258 + i * 8, 262 + (i % 2) * 4, 9, 7, i % 2 ? "#8a848c" : "#6f6972");
  q(266, 254, 48, 5, "#5b3a22");
  q(272, 249, 36, 5, "#7a4e2c");
  if (lit) {
    const H = small ? 14 : 30;
    for (let i = 0; i < 6; i++) {
      const u = H * (.55 + .45 * rnd(i, beat)) * (1 - Math.abs(i - 2.5) * .16);
      q(270 + i * 7, 252 - u, 8, u, "#e8642c");
      q(272 + i * 7, 252 - u * .6, 4, u * .6, "#f9c74f")
    }
    for (let i = 0; i < 4; i++)
      q(268 + rnd(i, beat) * 46, 214 - rnd(i, beat, 3) * 50, 2, 2, "#f9c74f")
  } else
    for (let i = 0; i < 5; i++)
      q(286 + Math.sin(i + t) * 6, 236 - i * 13, 8, 8, `rgba(190,185,190,${.4 - i * .07})`);
  /* what each of them holds */
  if (k === "script" && has(0)) {
    q(178, 268, 60, 12, "#9c938c");
    for (let i = 0; i < 6; i++)
      q(183 + i * 9, 271 + (i % 2) * 3, 5, 2, "#57453f");
    q(226 + beat % 2 * 4, 246, 2, 24, "#c08a58")
  }
  if (k === "script" && has(1))
    for (let i = 0; i < 3; i++)
      q(430, 240 + i * 6, 48, 5, i % 2 ? "#8f6536" : "#6d4a2a");
  if (k === "pictures" && has(0)) {
    q(480, 190, 5, 40, "#6d4a2a");
    q(476, 176 - beat % 2 * 2, 13, 16, "#e8642c");
    q(479, 180 - beat % 2 * 2, 7, 11, "#f9c74f")
  }
  if (k === "pictures" && has(1)) {
    q(388 + beat % 2 * 5, 92, 3, 34, "#c08a58");
    q(387 + beat % 2 * 5, 88, 5, 6, "#8e3b2a")
  }
  if (k === "voice" && has(1)) {
    q(334, 244, 42, 26, "#8a5a2e");
    q(330, 240, 50, 7, "#e6cba0");
    q(340 + beat % 2 * 14, 228, 4, 13, "#fdf3cf")
  }
  if (k === "captions" && has(1)) {
    q(318, 222, 58, 44, "#c79a68");
    q(322, 218, 50, 52, "#c79a68");
    q(322, 222, 50, 2, "#e2bd8c");
    for (let i = 0; i < 3; i++)
      for (let j = 0; j < 4 - (i === 2); j++) {
        const x = 327 + j * 11, y = 229 + i * 13;
        q(x, y, 7, 2, "#7a2f20");
        q(x + (i + j) % 3 * 2, y, 2, 8, "#7a2f20")
      }
  }
  /* the flat stone where the pieces are laid in order */
  q(494, 238, 136, 12, "#8a848c");
  q(494, 238, 136, 3, "#a39da5");
  q(504, 250, 116, 24, "#625c66");
  for (let i = 0; i < 7; i++) {
    const on = k === "edit" && i === beat % 7;
    q(504 + i * 17, 231 - (on ? 4 : 0), 11, 8, ["#b8793a", "#e9dcc0", "#8e3b2a"][i % 3]);
    q(506 + i * 17, 233 - (on ? 4 : 0), 4, 2, "rgba(255,255,255,.4)")
  }
  if (k === "done")
    all();
  /* the reel's own words */
  const s = !n.split && page(n, now);
  if (s) {
    q(104, 330, 432, 42, "#2a1d18");
    q(104, 330, 432, 2, "#a98a68");
    c.fillStyle = "#ffd9a0";
    c.font = "bold 13px ui-monospace,Menlo,monospace";
    c.textAlign = "center";
    s[0].forEach((x, i) => c.fillText(x.slice(0, 53), 320, (s[0].length > 1 ? 347 : 356) + i * 17))
  }
  if (n.flash) {
    c.fillStyle = `rgba(255,196,110,${n.flash * .6})`;
    c.fillRect(110, 0, 390, 214)
  }
}
