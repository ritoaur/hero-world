"use strict";
/* Everything that is drawn: ground, plants, landmarks, people. One screen is 40x24 tiles of 16 pixels. */
const T = 16, SW = 40, SH = 24, PW = SW * T, PH = SH * T;
const rnd = (x, y, n = 0) => {
  let h = (x * 374761393 + y * 668265263 + n * 2147483647) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296
};
const R = (c, x, y, w, h, k) => {
  c.fillStyle = k;
  c.fillRect(x, y, w, h)
};
const FLOOR = {
  meadow: ".",
  forest: "f",
  autumn: "u",
  marsh: "w",
  snow: "n",
  coast: ".",
  desert: "a"
};
const COLOR = {
  ".": ["#5b9a4a", "#5f9f4d", "#4c8840", "#74b45c"],
  f: ["#3d7a45", "#417f49", "#326a3b", "#549558"],
  u: ["#a87a3d", "#ae8042", "#c9562c", "#d99a35"],
  w: ["#566a42", "#5a6e46", "#465837", "#73865a"],
  n: ["#e3ebf1", "#dde6ed", "#cbd8e2", "#f7fafc"],
  a: ["#e2cc92", "#dfc88c", "#cdb378", "#eddba9"]
};
function floor(c, X, Y, x, y, k) {
  const q = COLOR[k], n = rnd(x, y);
  R(c, X, Y, T, T, n > .5 ? q[0] : q[1]);
  for (let i = 0; i < 3; i++) {
    const a = rnd(x, y, i + 1), px = X + (a * 14 | 0), py = Y + (rnd(y, x, i + 4) * 13 | 0), col = a > .5 ? q[2] : q[3];
    if (k === "u")
      R(c, px, py, 2, 2, col);
    else if (k === "a" || k === "n")
      i < 2 && R(c, px, py, i ? 1 : 4, 1, col);
    else
      R(c, px, py, 1, 3, col)
  }
  if (k === "w" && n > .86) {
    R(c, X + 3, Y + 6, 10, 5, "#3f5f5c");
    R(c, X + 4, Y + 7, 6, 1, "#6d918a")
  }
}
const PLANT = {
  T(c, X, Y, d) {
    R(c, X + 2, Y + 13, 12, 3, "rgba(20,40,25,.35)");
    R(c, X + 6, Y + 9, 4, 6, "#6b4527");
    const k = d ? "#2f6b3d" : "#35743f";
    R(c, X + 1, Y, 14, 10, k);
    R(c, X + 3, Y - 3, 10, 4, k);
    R(c, X + 3, Y - 1, 5, 3, d ? "#4b8f4d" : "#57a053");
    R(c, X + 9, Y + 4, 4, 2, "#24552f");
    R(c, X + 2, Y + 8, 12, 2, "#24552f")
  },
  O(c, X, Y, d) {
    R(c, X + 2, Y + 13, 12, 3, "rgba(50,30,15,.35)");
    R(c, X + 6, Y + 9, 4, 6, "#5b3a22");
    const k = d ? "#b9441f" : "#cf7a22";
    R(c, X + 1, Y, 14, 10, k);
    R(c, X + 3, Y - 3, 10, 4, k);
    R(c, X + 3, Y - 1, 5, 3, d ? "#dd6a35" : "#eaa43a");
    R(c, X + 2, Y + 8, 12, 2, d ? "#8f3118" : "#a65b17")
  },
  P(c, X, Y, d, snow) {
    R(c, X + 3, Y + 14, 10, 2, "rgba(15,35,25,.35)");
    R(c, X + 7, Y + 11, 2, 4, "#5b3a22");
    const a = d ? "#1f5a3a" : "#246443", b = d ? "#174a2f" : "#1b5236";
    for (let i = 0; i < 3; i++) {
      const w = 6 + i * 4, y = Y - 6 + i * 6;
      R(c, X + 8 - w / 2, y, w, 3, snow ? "#f7fafc" : a);
      R(c, X + 7 - w / 2, y + 3, w + 2, 3, snow ? a : b)
    }
    R(c, X + 7, Y - 8, 2, 2, snow ? "#f7fafc" : a)
  },
  N(c, X, Y, d) { PLANT.P(c, X, Y, d, 1) },
  Y(c, X, Y, d) {
    R(c, X + 4, Y + 14, 9, 2, "rgba(60,45,20,.3)");
    for (let i = 0; i < 6; i++)
      R(c, X + 7 + (i > 3 ? 0 : i % 2), Y + 3 + i * 2, 3, 2, i % 2 ? "#a87a45" : "#8f6536");
    [[0, -2, 7, 2], [9, -2, 7, 2], [-1, 0, 3, 4], [14, 0, 3, 4], [4, -5, 8, 3], [6, -3, 5, 5]].forEach(
        q => R(c, X + q[0], Y + q[1], q[2], q[3], d ? "#3f8f4d" : "#4a9c55"));
    R(c, X + 6, Y + 2, 2, 2, "#6b4527")
  },
  K(c, X, Y, d) {
    R(c, X + 4, Y + 14, 9, 2, "rgba(60,45,20,.3)");
    R(c, X + 6, Y - 1, 5, 15, "#4c8a4f");
    R(c, X + 7, Y - 1, 1, 15, "#6fae6b");
    R(c, X + 2, Y + 4, 3, 5, "#4c8a4f");
    R(c, X + 3, Y + 8, 4, 2, "#4c8a4f");
    R(c, X + 12, Y + 2, 3, 5, "#4c8a4f");
    R(c, X + 10, Y + 6, 4, 2, "#4c8a4f");
    if (d)
      R(c, X + 7, Y - 3, 3, 2, "#e77a9b")
  },
  M(c, X, Y, d, snow) {
    R(c, X, Y, T, T, "#6d7482");
    R(c, X, Y + 10, T, 6, "#565c69");
    R(c, X + 2, Y - 4, 11, 7, "#7d8593");
    R(c, X + 4, Y - 6, 6, 4, "#f7fafc");
    R(c, X + 3, Y - 3, 4, 3, "#f7fafc");
    R(c, X + (d ? 3 : 9), Y + 5, 4, 1, "#8f97a5");
    R(c, X + (d ? 9 : 2), Y + 11, 4, 1, "#474c58")
  }
};
const roof = (c, x, y, w, h, a, b) => {
  for (let i = 0; i < h; i++)
    R(c, x - 3 + Math.max(0, (h - i) * .6 | 0), y + i, w + 6 - 2 * Math.max(0, (h - i) * .6 | 0), 1,
      i % 4 === 3 ? b : a)
};
const door = (c, x, y) => {
  R(c, x, y, 9, 14, "#4a2f1b");
  R(c, x + 1, y + 1, 7, 13, "#7a4e2a");
  R(c, x + 6, y + 7, 1, 2, "#f2c14e")
};
const pane = (c, x, y) => {
  R(c, x, y, 9, 8, "#5e3b1e");
  R(c, x + 1, y + 1, 7, 6, "#ffe39a");
  R(c, x + 4, y + 1, 1, 6, "#5e3b1e")
};
const THING = {
  house(c, X, Y, w, h, v) {
    R(c, X + 2, Y + 20, w - 4, h - 20, "#e9dcc0");
    R(c, X + 2, Y + h - 3, w - 4, 3, "#a8957a");
    roof(c, X, Y - 6, w, 28, v ? "#3f6f9c" : "#b5482a", v ? "#2f567c" : "#8f3620");
    door(c, X + (w >> 1) - 4, Y + h - 14);
    pane(c, X + 8, Y + 28);
    pane(c, X + w - 17, Y + 28)
  },
  bakery(c, X, Y, w, h) {
    THING.house(c, X, Y, w, h, 0);
    for (let i = 0; i < 8; i++)
      R(c, X + i * 8, Y + 22, 8, 6, i % 2 ? "#f7f1e1" : "#d8483a");
    R(c, X + w - 14, Y - 14, 8, 12, "#8f7a68");
    R(c, X + w - 13, Y - 19, 4, 3, "rgba(255,255,255,.6)");
    R(c, X + w - 9, Y - 24, 5, 3, "rgba(255,255,255,.4)")
  },
  lighthouse(c, X, Y, w, h) {
    R(c, X, Y + h - 4, w, 4, "#8f8a80");
    for (let i = 0; i < 6; i++)
      R(c, X + 5 + (i < 3 ? 1 : 0), Y + i * 10 - 2, w - 10 - (i < 3 ? 2 : 0), 10, i % 2 ? "#d8483a" : "#f7f1e1");
    R(c, X + 4, Y - 6, w - 8, 4, "#3a3f4a");
    R(c, X + 8, Y - 16, w - 16, 10, "#ffe39a");
    R(c, X + 6, Y - 20, w - 12, 4, "#d8483a");
    R(c, X + 13, Y + h - 14, 6, 10, "#4a2f1b")
  },
  sandcastle(c, X, Y) {
    R(c, X + 1, Y + 6, 14, 9, "#d1b06a");
    R(c, X + 1, Y + 2, 4, 5, "#dcbd79");
    R(c, X + 11, Y + 2, 4, 5, "#dcbd79");
    R(c, X + 6, Y, 4, 7, "#dcbd79");
    R(c, X + 7, Y + 10, 2, 5, "#9a7a40");
    R(c, X + 8, Y - 4, 1, 4, "#6d4524");
    R(c, X + 9, Y - 4, 3, 2, "#d8483a")
  },
  stall(c, X, Y, w) {
    R(c, X + 1, Y + 7, w - 2, 8, "#8f5a2b");
    for (let i = 0; i < 5; i++)
      R(c, X + 3 + i * 6, Y + 5, 4, 3, ["#d8483a", "#f2c14e", "#7bab4f"][i % 3]);
    for (let i = 0; i < 4; i++)
      R(c, X + i * 8, Y - 6, 8, 5, i % 2 ? "#f7f1e1" : "#3f8a86");
    R(c, X + 1, Y - 1, 2, 9, "#6d4524");
    R(c, X + w - 3, Y - 1, 2, 9, "#6d4524")
  },
  boat(c, X, Y, w, h) {
    R(c, X, Y + 14, w, 10, "#8f5a2b");
    R(c, X + 4, Y + 24, w - 8, 4, "#6d4524");
    R(c, X, Y + 14, w, 2, "#c08a58");
    R(c, X + 22, Y - 10, 2, 24, "#6d4524");
    R(c, X + 25, Y - 8, 12, 16, "#f7f1e1");
    R(c, X + 25, Y + 2, 16, 6, "#f7f1e1")
  },
  telescope(c, X, Y) {
    R(c, X + 7, Y + 6, 2, 9, "#6d4524");
    R(c, X + 4, Y + 13, 2, 3, "#6d4524");
    R(c, X + 10, Y + 13, 2, 3, "#6d4524");
    R(c, X + 2, Y + 2, 9, 4, "#d9a441");
    R(c, X + 10, Y, 4, 5, "#f2c14e")
  },
  hollowtree(c, X, Y, w, h) {
    R(c, X + 4, Y + h - 6, w - 8, 8, "rgba(15,35,25,.35)");
    R(c, X + 16, Y + 14, w - 32, h - 14, "#6b4527");
    R(c, X + 12, Y + h - 6, w - 24, 6, "#5b3a22");
    R(c, X + 25, Y + 22, 14, h - 22, "#2b1c12");
    R(c, X + 27, Y + 19, 10, 3, "#2b1c12");
    R(c, X - 2, Y - 10, w + 4, 24, "#2a6a42");
    R(c, X + 6, Y - 18, w - 12, 10, "#2a6a42");
    R(c, X + 4, Y - 12, 24, 8, "#4a915a");
    R(c, X + 4, Y + 12, w - 8, 5, "#1c4e30")
  },
  bigtree(c, X, Y, w, h, v) {
    const a = v ? ["#c4521f", "#e37a35", "#8f3118"] : ["#2a6a42", "#4a915a", "#1c4e30"];
    R(c, X + 4, Y + h - 5, w - 8, 7, "rgba(15,35,25,.35)");
    R(c, X + 22, Y + 24, 20, h - 24, "#6b4527");
    R(c, X + 16, Y + h - 5, 32, 5, "#5b3a22");
    R(c, X + 28, Y + 44, 6, 5, "#d9a066");
    R(c, X - 4, Y - 6, w + 8, 36, a[0]);
    R(c, X + 6, Y - 16, w - 12, 12, a[0]);
    R(c, X + 4, Y - 10, 28, 10, a[1]);
    R(c, X + 38, Y + 4, 16, 6, a[1]);
    R(c, X, Y + 28, w, 6, a[2])
  },
  shrine(c, X, Y, w, h) {
    R(c, X + 4, Y + 20, w - 8, h - 20, "#8d958f");
    R(c, X + 1, Y + h - 6, w - 2, 6, "#6f7871");
    roof(c, X + 2, Y - 2, w - 4, 22, "#5f8f5a", "#47714a");
    R(c, X + 17, Y + 26, 14, h - 32, "#2d3a3a");
    R(c, X + 21, Y + 32, 6, 8, "#6fd0e8");
    R(c, X + 22, Y + 29, 4, 4, "#c9f3fb")
  },
  log(c, X, Y, w) {
    R(c, X, Y + 3, w, 11, "#7a5230");
    R(c, X, Y + 3, w, 3, "#96693f");
    R(c, X + w - 4, Y + 3, 5, 11, "#d9b27c");
    R(c, X + w - 2, Y + 7, 2, 3, "#8f6536");
    for (let i = 0; i < 5; i++)
      R(c, X + 4 + i * 11, Y, 6, 4, "#4f9a55")
  },
  windmill(c, X, Y, w, h) {
    for (let i = 0; i < h - 8; i++)
      R(c, X + 10 - (i / 9 | 0), Y + 8 + i, w - 20 + 2 * (i / 9 | 0), 1, i % 8 === 7 ? "#cbbd9d" : "#e9dcc0");
    roof(c, X + 9, Y - 4, w - 18, 13, "#b5482a", "#8f3620");
    door(c, X + (w >> 1) - 4, Y + h - 14);
    const x = X + (w >> 1), y = Y + 14;
    for (let i = -24; i < 25; i++) {
      R(c, x + i, y + i * .6 | 0, 3, 2, "#6d4524");
      R(c, x - (i * .6 | 0), y + i, 2, 3, "#6d4524");
      if (Math.abs(i) > 7) {
        R(c, x + i, (y + i * .6 | 0) + 2, 3, 5, "#f7f1e1");
        R(c, x - (i * .6 | 0) + 2, y + i, 5, 3, "#f7f1e1")
      }
    }
    R(c, x - 2, y - 2, 5, 5, "#4a2f1b")
  },
  hut(c, X, Y, w, h) {
    R(c, X + 4, Y + 18, w - 8, h - 18, "#9a6a3c");
    for (let i = 0; i < 4; i++)
      R(c, X + 4, Y + 22 + i * 7, w - 8, 1, "#744c28");
    roof(c, X + 1, Y - 4, w - 2, 24, "#c9a254", "#a5803b");
    door(c, X + (w >> 1) - 4, Y + h - 14);
    pane(c, X + w - 15, Y + 25)
  },
  tower(c, X, Y, w, h) {
    R(c, X + 3, Y + 4, w - 6, h - 4, "#8d8a95");
    for (let i = 0; i < 7; i++)
      R(c, X + 3 + (i % 2) * 9, Y + 12 + i * 8, 8, 1, "#6d6a78");
    R(c, X, Y - 6, w, 11, "#9c99a6");
    for (let i = 0; i < 4; i++)
      R(c, X + i * 9, Y - 11, 5, 5, "#9c99a6");
    R(c, X + 12, Y + 16, 7, 10, "#2b2a36");
    R(c, X + 4, Y + 20, 4, h - 20, "#4f8f4f");
    R(c, X + 20, Y + 6, 5, 22, "#4f8f4f");
    door(c, X + 12, Y + h - 14)
  },
  totem(c, X, Y, w, h) {
    ["#d9763a", "#e9dcc0", "#3f8a86"].forEach((k, i) => {
      const y = Y - 4 + i * 17;
      R(c, X + 2, y, 12, 17, k);
      R(c, X + 1, y - 1, 3, 4, k);
      R(c, X + 12, y - 1, 3, 4, k);
      R(c, X + 4, y + 5, 2, 3, "#2b1c12");
      R(c, X + 10, y + 5, 2, 3, "#2b1c12");
      R(c, X + 6, y + 10, 4, 2, "#2b1c12")
    })
  },
  stones(c, X, Y, w, h) {
    [[2, 8, 18], [18, 0, 20], [36, 2, 18], [50, 12, 20], [8, 30, 14], [30, 34, 12], [48, 32, 14]].forEach(
        ([a, b, k]) => {
          R(c, X + a, Y + b, 10, k, "#8f94a0");
          R(c, X + a, Y + b, 3, k, "#aab0bb");
          R(c, X + a, Y + b + k - 4, 10, 4, "#5f7a4f")
        })
  },
  igloo(c, X, Y, w, h) {
    R(c, X + 3, Y + h - 1, w - 6, 3, "rgba(40,60,90,.3)");
    R(c, X, Y + 9, w, h - 9, "#7f9cb3");
    R(c, X + 5, Y, w - 10, 10, "#7f9cb3");
    R(c, X + 2, Y + 10, w - 4, h - 10, "#eaf3f9");
    R(c, X + 7, Y + 2, w - 14, 9, "#f7fbfd");
    for (let i = 0; i < 3; i++)
      R(c, X + 4, Y + 11 + i * 7, w - 8, 1, "#b9cfde");
    R(c, X + 16, Y + 15, 16, h - 15, "#c6dbe8");
    R(c, X + 19, Y + 18, 10, h - 18, "#7a5230")
  },
  vein(c, X, Y, w, h) {
    R(c, X, Y + 2, 64, 14, "#6b7180");
    R(c, X + 4, Y - 4, 56, 8, "#7a7f8b");
    R(c, X + 12, Y - 9, 34, 6, "#8b909c");
    R(c, X, Y + 14, 64, 2, "#4d525e");
    for (const [a, b, k] of [[8, -2, 9], [18, -10, 15], [27, -3, 11], [36, -13, 18], [46, -4, 12], [54, 2, 8]]) {
      R(c, X + a, Y + b, 5, k, "#8fd8e8");
      R(c, X + a, Y + b, 2, k, "#e2fbff");
      R(c, X + a + 1, Y + b - 2, 3, 2, "#c5f1f8");
      R(c, X + a + 4, Y + b + 2, 1, k - 2, "#4f9fb8")
    }
  },
  claybank(c, X, Y, w, h) {
    R(c, X, Y + 4, 64, 12, "#8d7f78");
    R(c, X + 3, Y - 2, 58, 8, "#a89890");
    R(c, X + 9, Y - 6, 40, 5, "#bdaea5");
    R(c, X, Y + 14, 64, 2, "#6a5e59");
    for (const [a, b, k] of [[8, 2, 12], [26, 6, 16], [46, 3, 10], [14, 10, 9], [40, 11, 14]])
      R(c, X + a, Y + b, k, 1, "#7a6d67");
    R(c, X + 30, Y - 1, 9, 6, "#6f625c");
    R(c, X + 31, Y - 1, 7, 2, "#5b504b")
  },
  dune(c, X, Y, w, h) {
    R(c, X, Y + 6, 64, 10, "#d9bd78");
    R(c, X + 4, Y, 50, 7, "#e8d196");
    R(c, X + 12, Y - 5, 30, 6, "#f3e3b4");
    R(c, X + 20, Y - 8, 14, 4, "#f8ecc8");
    for (const [a, b, k] of [[10, 3, 14], [30, 1, 16], [6, 9, 20], [34, 10, 22]])
      R(c, X + a, Y + b, k, 1, "#c7a862");
    R(c, X, Y + 14, 64, 2, "#bf9f5b")
  },
  cairn(c, X, Y, w, h) {
    [[2, 34, 28, 12], [4, 24, 23, 11], [7, 15, 18, 10], [9, 7, 13, 9], [12, 1, 8, 7]].forEach(([a, b, k, l], i) => {
      R(c, X + a, Y + b, k, l, i % 2 ? "#8b909c" : "#7a7f8b");
      R(c, X + a, Y + b, k, 2, "#aab0bb")
    });
    R(c, X + 20, Y - 4, 1, 10, "#6d4524");
    R(c, X + 21, Y - 4, 7, 3, "#d8483a");
    R(c, X + 21, Y, 5, 2, "#f2c14e")
  },
  wreck(c, X, Y, w, h) {
    R(c, X + 2, Y + 20, w - 8, 9, "#6d4a2e");
    R(c, X + 6, Y + 28, w - 18, 3, "#523520");
    for (let i = 0; i < 6; i++)
      R(c, X + 8 + i * 11, Y + 4 - (i % 2) * 4, 4, 18 + (i % 2) * 4, "#85603c");
    R(c, X + w - 10, Y + 12, 10, 9, "#6d4a2e");
    R(c, X + 36, Y - 14, 3, 30, "#85603c");
    R(c, X + 39, Y - 10, 12, 9, "#cfc6ae")
  },
  statue(c, X, Y, w, h) {
    R(c, X + 2, Y + h - 8, w - 2, 8, "#cdb378");
    R(c, X + 7, Y + 14, 18, h - 20, "#b8a578");
    R(c, X + 7, Y + 14, 5, h - 20, "#d0bf93");
    R(c, X + 6, Y, 20, 16, "#c4b185");
    R(c, X + 6, Y - 5, 5, 6, "#c4b185");
    R(c, X + 21, Y - 5, 5, 6, "#c4b185");
    R(c, X + 10, Y + 6, 3, 3, "#4a3f28");
    R(c, X + 19, Y + 6, 3, 3, "#4a3f28");
    R(c, X + 15, Y + 10, 2, 2, "#7a6a45")
  },
  computer(c, X, Y, on) {
    R(c, X - 1, Y + 14, 18, 3, "rgba(15,35,25,.35)");
    R(c, X - 1, Y + 8, 18, 3, "#8f5a2b");
    R(c, X - 1, Y + 10, 18, 1, "#6d4524");
    R(c, X, Y + 11, 2, 5, "#6d4524");
    R(c, X + 14, Y + 11, 2, 5, "#6d4524");
    R(c, X + 1, Y - 6, 14, 13, "#d8cfb8");
    R(c, X + 1, Y + 5, 14, 2, "#a89c80");
    R(c, X + 3, Y - 4, 10, 8, "#17231f");
    R(c, X + 4, Y + 7, 8, 1, "#a89c80");
    if (on === 1 || on === 2) {
      R(c, X + 4, Y - 3, on === 1 ? 7 : 4, 1, "#7bd389");
      R(c, X + 4, Y - 1, on === 1 ? 5 : 8, 1, "#7bd389");
      R(c, X + 4, Y + 1, on === 1 ? 8 : 6, 1, "#7bd389")
    } else
      R(c, X + 4, Y + 1, on ? 6 : 2, 1, on ? "#f2c14e" : "#4c8a5f");
    if (on === 3) {
      R(c, X + 7, Y - 3, 2, 3, "#f2c14e")
    }
  },
  workbench(c, X, Y, w) {
    R(c, X + 1, Y + 15, w - 1, 2, "rgba(15,35,25,.35)");
    R(c, X, Y + 4, w, 4, "#b9824a");
    R(c, X, Y + 4, w, 1, "#d9a86a");
    R(c, X + 2, Y + 8, 3, 8, "#7a5230");
    R(c, X + w - 5, Y + 8, 3, 8, "#7a5230");
    R(c, X + 2, Y + 11, w - 4, 2, "#8f6536");
    R(c, X + 5, Y + 1, 6, 2, "#8f6536");
    R(c, X + 10, Y, 3, 4, "#9aa0ab");
    R(c, X + 17, Y + 1, 9, 1, "#c9c6d6");
    R(c, X + 17, Y + 2, 9, 1, "#8b909c");
    R(c, X + 25, Y, 3, 3, "#7a5230")
  },
  storehouse(c, X, Y, w, h) {
    R(c, X + 2, Y + h - 2, w - 2, 4, "rgba(15,35,25,.35)");
    R(c, X + 2, Y + 16, w - 4, h - 16, "#a0703f");
    for (let i = 0; i < 5; i++)
      R(c, X + 2, Y + 20 + i * 6, w - 4, 1, "#7a5230");
    roof(c, X, Y - 5, w, 24, "#6f7f4a", "#55633a");
    R(c, X + 15, Y + 26, 18, h - 26, "#5e3b1e");
    R(c, X + 23, Y + 26, 2, h - 26, "#3b2614");
    R(c, X + 16, Y + 27, 7, 1, "#8f5a2b");
    R(c, X + 25, Y + 27, 7, 1, "#8f5a2b");
    R(c, X + w - 9, Y + h - 9, 9, 9, "#b98a4a");
    R(c, X + w - 9, Y + h - 6, 9, 1, "#744c28");
    R(c, X + 1, Y + h - 7, 8, 7, "#c9a86a");
    R(c, X + 3, Y + h - 9, 4, 2, "#c9a86a")
  },
  kiln(c, X, Y, w, h) {
    R(c, X + 2, Y + h - 2, w - 3, 4, "rgba(15,35,25,.35)");
    R(c, X + 20, Y - 8, 7, 16, "#8a4b34");
    R(c, X + 19, Y - 9, 9, 3, "#a55f43");
    R(c, X + 4, Y + 4, w - 8, 6, "#b0694a");
    R(c, X + 2, Y + 8, w - 4, h - 9, "#a55f43");
    for (let i = 0; i < 4; i++)
      for (let j = 0; j < 4; j++)
        R(c, X + 3 + j * 7 + (i % 2) * 3, Y + 10 + i * 5, 6, 1, "#8a4b34");
    R(c, X + 9, Y + 17, 13, 13, "#3b2018");
    R(c, X + 11, Y + 22, 9, 8, "#e8642c");
    R(c, X + 13, Y + 25, 5, 5, "#f9c74f")
  },
  forge(c, X, Y, w, h) {
    R(c, X + 2, Y + h - 2, w - 3, 4, "rgba(15,35,25,.35)");
    R(c, X + 2, Y + 8, w - 4, h - 9, "#77748c");
    R(c, X + 2, Y + 8, w - 4, 3, "#9a97ad");
    for (let i = 0; i < 3; i++)
      R(c, X + 3 + i * 9, Y + 15, 7, 1, "#5d5a70");
    roof(c, X, Y - 6, w, 14, "#474459", "#33304a");
    R(c, X + 22, Y - 10, 6, 9, "#5d5a70");
    R(c, X + 5, Y + 18, 12, 12, "#2b1d1a");
    R(c, X + 7, Y + 23, 8, 7, "#e8642c");
    R(c, X + 9, Y + 26, 4, 4, "#f9c74f");
    R(c, X + 20, Y + 23, 9, 3, "#c9c6d6");
    R(c, X + 22, Y + 26, 5, 4, "#6d6a78")
  },
  garden(c, X, Y, w, h) {
    R(c, X, Y + 2, w, h - 3, "#6d4a2e");
    for (let r = 0; r < 3; r++) {
      R(c, X + 2, Y + 6 + r * 9, w - 4, 2, "#523520");
      for (let i = 0; i < 5; i++) {
        const a = X + 4 + i * 9, b = Y + 3 + r * 9;
        R(c, a, b, 5, 3, "#4a9450");
        R(c, a + 1, b - 2, 3, 3, "#6fbf63");
        R(c, a + 1, b + 3, 3, 2, ["#e8812c", "#d8334a", "#d9c24a"][r])
      }
    }
    for (let i = 0; i <= 6; i++)
      R(c, X + i * (w - 3) / 6, Y + h - 7, 3, 8, "#c9a86a");
    R(c, X, Y + h - 5, w, 2, "#a5803b");
    R(c, X, Y, 2, h, "#a5803b");
    R(c, X + w - 2, Y, 2, h, "#a5803b")
  },
  cottage(c, X, Y, w, h, v) {
    R(c, X + 3, Y + h - 2, w - 3, 4, "rgba(15,35,25,.35)");
    R(c, X + 3, Y + 18, w - 6, h - 18, "#b0694a");
    for (let i = 0; i < 5; i++)
      for (let j = 0; j < 6; j++)
        R(c, X + 4 + j * 7 + (i % 2) * 3, Y + 21 + i * 5, Math.min(5, w - 7 - j * 7 - (i % 2) * 3), 1, "#8f4f37");
    R(c, X + w - 13, Y - 9, 7, 13, "#8f4f37");
    roof(c, X, Y - 5, w, 26, v ? "#5b63b7" : "#e0693f", v ? "#3f4588" : "#a8452a");
    R(c, X + 19, Y + 30, 10, h - 30, "#5e3b1e");
    R(c, X + 26, Y + 38, 2, 2, "#f2c14e");
    for (const a of [7, 33]) {
      R(c, X + a, Y + 28, 9, 9, "#f7e3b5");
      R(c, X + a + 1, Y + 29, 7, 7, "#ffe08a");
      R(c, X + a + 4, Y + 29, 1, 7, "#8f5a2b");
      R(c, X + a + 1, Y + 32, 7, 1, "#8f5a2b")
    }
  },
  lighttower(c, X, Y, w, h) {
    R(c, X + 2, Y + h - 2, w - 2, 4, "rgba(15,35,25,.35)");
    for (let i = 0; i < h - 6; i++)
      R(c, X + 6 - (i / 14 | 0), Y + 6 + i, w - 12 + 2 * (i / 14 | 0), 1, i % 6 === 5 ? "#8f4f37" : "#b0694a");
    R(c, X + 2, Y + 4, w - 4, 3, "#d9a441");
    R(c, X + 7, Y - 10, w - 14, 14, "#c9ecfa");
    R(c, X + 12, Y - 9, 8, 12, "#fff2b3");
    R(c, X + 14, Y - 7, 4, 8, "#ffffff");
    R(c, X + 5, Y - 13, w - 10, 3, "#8b909c");
    R(c, X + 12, Y - 17, 8, 4, "#6d7482");
    R(c, X + 12, Y + h - 14, 8, 13, "#5e3b1e")
  },
  shelter(c, X, Y) {
    R(c, X + 1, Y + 14, 30, 3, "rgba(15,35,25,.35)");
    R(c, X + 3, Y + 3, 26, 12, "#8f6536");
    for (let i = 0; i < 3; i++)
      R(c, X + 3, Y + 6 + i * 3, 26, 1, "#6d4524");
    for (let i = 0; i < 7; i++)
      R(c, X + 7 - i, Y - 7 + i * 2, 18 + i * 2, 2, i % 2 ? "#7ba05a" : "#6a8d4c");
    R(c, X + 12, Y + 7, 8, 8, "#3b2614")
  },
  tent(c, X, Y) {
    for (let i = 0; i < 8; i++) {
      R(c, X + 14 - i * 2, Y - 2 + i * 2, 4 + i * 4, 2, i % 2 ? "#c9b073" : "#d9c48c")
    }
    R(c, X + 12, Y + 5, 8, 9, "#4a3524")
  }
};

/* ---- a house in every area: 48 x 48, by biome ---- */
Object.assign(THING, (() => {
                const wood = (c, X, Y, a, b) => {
                  R(c, X + 4, Y + 18, 40, 28, a);
                  for (let i = 0; i < 6; i++)
                    R(c, X + 4, Y + 22 + i * 4, 40, 1, b)
                }, base = (c, X, Y) => {
                  R(c, X + 3, Y + 45, 44, 4, "rgba(15,35,25,.35)")
                }, stone = (c, X, Y, h) => {
                  R(c, X + 4, Y + 46 - h, 40, h, "#8b909c");
                  for (let i = 0; i < 8; i++)
                    R(c, X + 5 + i * 5, Y + 48 - h + (i % 2) * 3, 3, 1, "#6c717d")
                };
                return {
                  barn(c, X, Y) {
                    base(c, X, Y);
                    wood(c, X, Y, "#b5482a", "#8f3620");
                    for (let i = 0; i < 9; i++)
                      R(c, X + 6 + i * 2 - (i > 5 ? 0 : 4) + 4, Y - 6 + (8 - i) * 2.4,
                        36 - (i * 2 - (i > 5 ? 0 : 4) + 4) * 2 + 8, 3, i % 2 ? "#7d8593" : "#6d7482");
                    roof(c, X + 4, Y - 4, 40, 22, "#7d8593", "#5f6673");
                    R(c, X + 15, Y + 27, 18, 19, "#f7f1e1");
                    R(c, X + 17, Y + 29, 14, 17, "#8f3620");
                    for (let i = 0; i < 14; i++) {
                      R(c, X + 17 + i, Y + 30 + i, 1, 2, "#f7f1e1");
                      R(c, X + 30 - i, Y + 30 + i, 1, 2, "#f7f1e1")
                    }
                    R(c, X + 20, Y + 5, 8, 8, "#f7f1e1");
                    R(c, X + 21, Y + 6, 6, 6, "#3b2614");
                    R(c, X + 37, Y + 38, 9, 8, "#d9b84f");
                    R(c, X + 37, Y + 41, 9, 1, "#b5923a")
                  }
                  , forestlodge(c, X, Y) {
                    base(c, X, Y);
                    wood(c, X, Y, "#8f6536", "#6d4524");
                    for (const a of [2, 42])
                      for (let i = 0; i < 7; i++)
                        R(c, X + a, Y + 18 + i * 4, 4, 3, "#c9a26a");
                    roof(c, X + 3, Y - 6, 42, 26, "#3f6b3f", "#2f5230");
                    R(c, X + 34, Y - 12, 6, 12, "#8b909c");
                    door(c, X + 20, Y + 32);
                    pane(c, X + 8, Y + 28);
                    pane(c, X + 32, Y + 28);
                    R(c, X + 20, Y + 22, 9, 2, "#e9dcc0");
                    R(c, X + 19, Y + 19, 2, 4, "#e9dcc0");
                    R(c, X + 28, Y + 19, 2, 4, "#e9dcc0")
                  }
                  , ciderhouse(c, X, Y) {
                    base(c, X, Y);
                    R(c, X + 4, Y + 18, 40, 28, "#b0694a");
                    for (let j = 0; j < 6; j++)
                      for (let i = 0; i < 6; i++)
                        R(c, X + 5 + i * 7 + (j % 2) * 2, Y + 21 + j * 4, 4, 1, "#8f4f37");
                    roof(c, X + 3, Y - 5, 42, 25, "#c98a2e", "#a06a1f");
                    R(c, X + 8, Y - 11, 7, 12, "#8f4f37");
                    door(c, X + 12, Y + 32);
                    pane(c, X + 26, Y + 26);
                    for (const [a, b] of [[33, 38], [40, 38], [36, 31]]) {
                      R(c, X + a, Y + b, 7, 8, "#8f5a2b");
                      R(c, X + a, Y + b + 2, 7, 1, "#3a3f4a");
                      R(c, X + a, Y + b + 5, 7, 1, "#3a3f4a")
                    }
                  }
                  , reedhouse(c, X, Y) {
                    R(c, X + 3, Y + 45, 44, 3, "rgba(15,35,40,.35)");
                    for (const a of [6, 18, 29, 40])
                      R(c, X + a, Y + 38, 3, 10, "#6d4524");
                    R(c, X + 3, Y + 38, 42, 3, "#8f6536");
                    R(c, X + 6, Y + 18, 36, 20, "#d2bd84");
                    for (let i = 0; i < 12; i++)
                      R(c, X + 7 + i * 3, Y + 18, 1, 20, "#b09a5f");
                    for (let i = 0; i < 22; i++)
                      R(c, X + 1 + Math.abs(i - 21) * .9, Y - 3 + i, 46 - Math.abs(i - 21) * 1.8, 1,
                        i % 4 === 3 ? "#8f7a3f" : "#b89d56");
                    R(c, X + 20, Y + 24, 9, 14, "#4a2f1b");
                    pane(c, X + 31, Y + 25)
                  }
                  , snowcabin(c, X, Y) {
                    base(c, X, Y);
                    wood(c, X, Y, "#7a5230", "#5b3a22");
                    stone(c, X, Y, 8);
                    roof(c, X + 3, Y - 6, 42, 26, "#eaf3f9", "#c6dbe8");
                    R(c, X + 3, Y + 18, 42, 3, "#f7fbfd");
                    R(c, X + 33, Y - 13, 7, 13, "#8b909c");
                    R(c, X + 32, Y - 15, 9, 3, "#f7fbfd");
                    door(c, X + 20, Y + 32);
                    pane(c, X + 8, Y + 27);
                    pane(c, X + 32, Y + 27)
                  }
                  , boathouse(c, X, Y) {
                    base(c, X, Y);
                    R(c, X + 4, Y + 18, 40, 28, "#e9e4d6");
                    for (let i = 0; i < 6; i++)
                      R(c, X + 4, Y + 22 + i * 4, 40, 1, "#c9c2ae");
                    roof(c, X + 3, Y - 5, 42, 25, "#3f7a9c", "#2f5f7c");
                    R(c, X + 9, Y + 26, 22, 20, "#24404f");
                    R(c, X + 11, Y + 37, 18, 6, "#d8483a");
                    R(c, X + 11, Y + 37, 18, 1, "#f7f1e1");
                    R(c, X + 13, Y + 43, 14, 2, "#8f3620");
                    pane(c, X + 33, Y + 27);
                    disc4(c, X + 24, Y + 12, "#f7f1e1", "#d8483a")
                  }
                  , wellhouse(c, X, Y) {
                    base(c, X, Y);
                    R(c, X + 4, Y + 16, 40, 30, "#d9b27c");
                    R(c, X + 4, Y + 16, 40, 3, "#edd0a0");
                    for (let i = 0; i < 5; i++)
                      R(c, X + 7 + i * 8, Y + 20, 3, 2, "#8f6536");
                    for (let i = 0; i < 9; i++)
                      R(c, X + 16 + i * .9, Y + 8 - i, 16 - i * 1.8, 1, "#5fa3cc");
                    R(c, X + 15, Y + 8, 18, 8, "#c99f68");
                    R(c, X + 17, Y + 30, 14, 16, "#7a5230");
                    R(c, X + 19, Y + 28, 10, 3, "#7a5230");
                    R(c, X + 7, Y + 30, 6, 7, "#3f6fa8");
                    R(c, X + 35, Y + 30, 6, 7, "#3f6fa8");
                    for (let i = 0; i < 4; i++)
                      R(c, X + 34 + i * 3, Y + 42, 3, 4, i % 2 ? "#4a9450" : "#6fbf63")
                  }
                }
              })());
const disc4 = (c, x, y, a, b) => {
  R(c, x - 3, y - 4, 6, 8, a);
  R(c, x - 4, y - 3, 8, 6, a);
  R(c, x - 2, y - 2, 4, 4, b)
};

/* ---- a building site: q = what the state tells, X Y the corner of its plot, f its drawing when it is finished, p from 0 to 1.
   f.tall: how many dots it stands above its plot, where that is more than 20 (a tower) ---- */
function rising(c, q, X, Y, p, f, t) {
  const w = q.plot[2] * T, h = q.plot[3] * T, s = Math.min(4, p * 5 | 0), k = p >= 1 ? 1 : p * 5 - s, A = "#c9a86a",
        B = "#9a7a45", post = (x, y, n) => {
          R(c, X + x, Y + y, 2, n, A);
          R(c, X + x + 1, Y + y, 1, n, B)
        }, beam = (y, n) => {
          R(c, X - 3, Y + y, n, 2, A);
          R(c, X - 3, Y + y + 1, n, 1, B)
        };
  if (q.sort === "bridge") {
    const n = q.cells.length * p;
    q.cells.forEach(([x, y], i) => {
      const a = X + (x - q.plot[0]) * T, b = Y + (y - q.plot[1]) * T;
      if (i < n) {
        R(c, a, b + 2, T, 12, "#9a6a3c");
        for (let j = 0; j < 4; j++)
          R(c, a + j * 4, b + 2, 1, 12, "#744c28")
      }
      R(c, a + 1, b, 2, T, A);
      R(c, a + 13, b, 2, T, A)
    });
    return
  }
  R(c, X - 1, Y, w + 2, h + 1, "#7d6140");
  for (let i = 0; i < w * h / 90; i++)
    R(c, X + rnd(i, 1, 40) * (w - 3) | 0, Y + rnd(i, 2, 40) * (h - 2) | 0, 3, 1, i % 2 ? "#6a5034" : "#94764f");
  if (!s) {
    const y = h * k | 0;
    R(c, X - 1, Y + y, w + 2, h - y + 1, "rgba(90,140,70,.85)");
    for (const [a, b] of [[-2, -2], [w, -2], [-2, h - 2], [w, h - 2]])
      R(c, X + a, Y + b, 2, 5, "#e9dcc0");
    R(c, X, Y - 1, w, 1, "#f7f1e1");
    R(c, X, Y + h - 1, w, 1, "#f7f1e1");
    R(c, X - 1, Y, 1, h, "#f7f1e1");
    R(c, X + w, Y, 1, h, "#f7f1e1");
    return
  }
  const H = h + (f.tall || 20), n = Math.max(2, w / T);
  if (s === 1) {
    const y = (h + 4) * k | 0;
    for (let i = 0; i <= n; i++)
      R(c, X + 3 + i * (w - 9) / n | 0, Y + h - y, 3, y, "#a87a45");
    if (k > .45)
      R(c, X + 3, Y + h * .55 | 0, (w - 6) * Math.min(1, (k - .45) * 3), 2, "#8f6536");
    if (k > .75)
      R(c, X + 3, Y - 3, (w - 6) * Math.min(1, (k - .75) * 4), 3, "#8f6536");
    return
  }
  for (let i = 0; i <= n; i++)
    R(c, X + 3 + i * (w - 9) / n | 0, Y - 4, 3, h + 4, "#a87a45");
  R(c, X + 3, Y + h * .55 | 0, w - 6, 2, "#8f6536");
  R(c, X + 3, Y - 3, w - 6, 3, "#8f6536");
  const up = s === 2 ? H * .55 * k : s === 3 ? H * (.55 + .45 * k) : H + 20;
  c.save();
  c.beginPath();
  c.rect(X - 12, Y + h + 4 - up, w + 24, up);
  c.clip();
  f(c, X, Y);
  c.restore();
  const gone = s === 4 ? k : 0, m = Math.ceil(4 * (1 - gone));
  for (let i = 0; i <= n; i++)
    post(-4 + i * (w + 6) / n | 0, h - m * (H / 4) | 0, m * (H / 4) | 0);
  for (let i = 0; i < m; i++)
    beam(h - (i + 1) * (H / 4) + 3 | 0, w + 8)
}
const pile = (c, X, Y, k, left) => {
  for (let i = 0; i < left; i++) {
    const a = X + (i % 3) * 4 - (i > 2 ? -2 : 0), b = Y - (i / 3 | 0) * 4;
    R(c, a, b, k ? 5 : 9, 3, k ? "#c25a38" : "#c08a58");
    R(c, a, b + 2, k ? 5 : 9, 1, k ? "#8f3620" : "#8f6536")
  }
};

/* ---- one screen's ground, drawn once ---- */
/* what the heroes changed: s.cut = {"x,y": letter} in the screen's own tiles, s.made = buildings, drawn like the other things */
const CUT = {
  1(c, X, Y) {
    R(c, X + 3, Y + 13, 11, 2, "rgba(20,30,25,.3)");
    R(c, X + 5, Y + 8, 7, 6, "#6b4527");
    R(c, X + 5, Y + 7, 7, 3, "#d9b27c");
    R(c, X + 7, Y + 8, 3, 1, "#a87a45")
  },  // stump
  2(c, X, Y) {
    CUT[1](c, X, Y);
    R(c, X + 12, Y + 5, 1, 8, "#5b3a22");
    R(c, X + 10, Y + 3, 5, 4, "#5fae62");
    R(c, X + 11, Y + 1, 3, 3, "#7cc474")
  },  // a sapling beside it
  3(c, X, Y) {
    [[2, 10, 4, 3], [8, 11, 5, 3], [5, 7, 3, 2], [11, 7, 2, 2]].forEach(([a, b, w, h]) => {
      R(c, X + a, Y + b + 1, w, h, "#6c717d");
      R(c, X + a, Y + b, w, h - 1, "#9aa0ab")
    })
  },  // rubble
  4(c, X, Y) {
    R(c, X + 4, Y + 11, 8, 2, "#6d5a3a");
    R(c, X + 5, Y + 8, 1, 4, "#4c8840");
    R(c, X + 8, Y + 9, 1, 3, "#4c8840");
    R(c, X + 10, Y + 7, 1, 5, "#4c8840")
  }
};  // picked bare
function ground(s) {
  const cv = document.createElement("canvas");
  cv.width = PW;
  cv.height = PH;
  const c = cv.getContext("2d"), home = s.at[0] === 0 && s.at[1] === 0, ox = s.at[0] * SW, oy = s.at[1] * SH,
        G = rowsNow(s), base = FLOOR[s.biome];
  G.forEach((row, y) => [...row].forEach((t, x) => {
    const X = x * T, Y = y * T, wx = x + ox, wy = y + oy, n = rnd(wx, wy), sandy = s.biome === "coast" && y >= 13;
    const stone = () => {
      R(c, X, Y, T, T, "#8d8a95");
      R(c, X, Y, T, 1, "#a09da8");
      R(c, X, Y, 1, T, "#a09da8");
      R(c, X, Y + 15, T, 1, "#747180");
      if (n > .7)
        R(c, X + 4, Y + 7, 5, 1, "#747180")
    };
    const inside = x > 24 && x < 38 && y > 4 && y < 20;
    if (home && "Csc#GDkdLhr".includes(t) && !(t === "r" || t === "s" && !inside))
      stone();
    else
      floor(c, X, Y, wx, wy, "fuwna".includes(t) ? t : sandy ? "a" : base);
    if (home && (t === "r" || t === "s" && !inside) && n > .25) {
      R(c, X + 1, Y + 1, 14, 14, "#a5a08c");
      R(c, X + 1, Y + 14, 14, 1, "#857f6b");
      n > .7 && R(c, X + 5, Y + 3, 1, 7, "#857f6b")
    }
    if (CUT[t])
      CUT[t](c, X, Y);
    if (t === ",") {
      const k = ["#f6e27a", "#f4a6c0", "#ffffff", "#b9a5f2"][n * 4 | 0];
      [[3, 4], [10, 8], [6, 12]].forEach(([a, b]) => {
        R(c, X + a, Y + b - 1, 3, 3, k);
        R(c, X + a + 1, Y + b, 1, 1, "#d98a2b")
      })
    }
    if (t === "p") {
      R(c, X, Y, T, T, "#d6b679");
      for (let i = 0; i < 4; i++)
        R(c, X + (rnd(x, y, i) * 13 | 0), Y + (rnd(y, x, i) * 14 | 0), 2, 1, "#bf9d61")
    }
    if (t === "j") {
      R(c, X, Y, T, T, "#c2ccd6");
      for (let i = 0; i < 4; i++)
        R(c, X + (rnd(x, y, i) * 12 | 0), Y + (rnd(y, x, i) * 14 | 0), 3, 1, "#a9b6c3")
    }
    if (t === "m") {
      [[3, 6, "#d8483a"], [9, 3, "#c98a4a"], [9, 10, "#d8483a"]].slice(0, n > .5 ? 3 : 2).forEach(([a, b, k]) => {
        R(c, X + a + 1, Y + b + 2, 2, 4, "#f1e6cf");
        R(c, X + a - 1, Y + b, 6, 3, k);
        R(c, X + a, Y + b, 1, 1, "#fff")
      })
    }
    if (t === "+") {
      [[2, 8], [7, 4], [11, 9]].forEach(([a, b]) => {
        R(c, X + a + 1, Y + b, 1, 6, "#3f7f48");
        R(c, X + a - 1, Y + b + 2, 5, 1, "#5fae62");
        R(c, X + a, Y + b - 2, 3, 2, "#a98be0")
      })
    }
    if (t === "g") {
      R(c, X + 4, Y + 8, 5, 3, n > .5 ? "#f7e6d8" : "#f2a7a0");
      R(c, X + 5, Y + 7, 3, 1, "#fff");
      if (n > .6)
        R(c, X + 11, Y + 4, 2, 2, "#9aa0a6")
    }
    if (t === "q") {
      R(c, X, Y, T, T, "#9a6a3c");
      for (let i = 0; i < 4; i++)
        R(c, X, Y + i * 4, T, 1, "#744c28");
      R(c, X + (n * 12 | 0), Y + 2, 1, 1, "#4a2f1b")
    }
    if (t === "i") {
      R(c, X, Y, T, T, n > .5 ? "#a6d3e6" : "#acd8ea");
      if (n > .6) {
        R(c, X + 3, Y + 4, 6, 1, "#e6f6fc");
        R(c, X + 7, Y + 6, 4, 1, "#e6f6fc")
      }
      if (n < .12)
        R(c, X + 5, Y + 3, 1, 8, "#7fb4cc")
    }
    if (t === "e") {
      R(c, X, Y, T, T, n > .5 ? "#6fa3c4" : "#6a9dbe");
      if (n > .7) {
        R(c, X + 5, Y + 3, 2, 7, "#c9ecfa");
        R(c, X + 7, Y + 6, 2, 4, "#a3d6ec")
      }
    }
    if (t === "R") {
      R(c, X + 2, Y + 13, 13, 2, "rgba(20,30,25,.3)");
      R(c, X + 1, Y + 5, 14, 9, "#8b909c");
      R(c, X + 3, Y + 2, 9, 4, "#a3a9b5");
      R(c, X + 2, Y + 11, 12, 3, "#6c717d")
    }
    if (t === "y") {
      R(c, X + 1, Y + 3, 14, 11, "#357a40");
      R(c, X + 3, Y + 1, 10, 3, "#4a9450");
      for (let i = 0; i < 5; i++)
        R(c, X + 2 + (rnd(x, y, i + 3) * 11 | 0), Y + 3 + (rnd(y, x, i + 7) * 8 | 0), 2, 2,
          n > .5 ? "#d8334a" : "#5a55c9")
    }
    if (t === "Q") {
      R(c, X, Y + 5, T, 4, "#7a5230");
      R(c, X, Y + 5, T, 1, "#96693f");
      R(c, X + 4, Y + 10, 10, 3, "#6a4526");
      R(c, X + 9, Y + 1, 2, 5, "#7a5230")
    }
    if (t === "c")
      R(c, X, Y, T, T, "#4a3b3a"), R(c, X + (n * 12 | 0), Y + 9, 3, 2, "#5d4b48");
    if (t === "b") {
      R(c, X, Y, T, T, "#2f6f9e");
      R(c, X, Y + 1, T, 14, "#9a6a3c");
      for (let i = 0; i < 4; i++)
        R(c, X + i * 4, Y + 1, 1, 14, "#744c28");
      R(c, X, Y, T, 2, "#5e3b1e");
      R(c, X, Y + 14, T, 2, "#5e3b1e")
    }
    if (t === "C") {
      R(c, X, Y, T, T, "#5a5350");
      const o = y % 2 * 8;
      for (const a of [-8, 0, 8, 16]) {
        const q = rnd(x * 2 + a / 8 + o / 8, y);
        R(c, Math.max(X, X + a + o - 8 + 1), Y + 1, Math.min(14, X + 16 - Math.max(X, X + a + o - 7)), 13,
          q > .5 ? "#867b74" : "#79706a")
      }
      R(c, X + (n * 8 | 0) + 1, Y + 2, 6, 2, "#a0958c");
      R(c, X + (n * 10 | 0), Y + 10, 4, 2, "#5f5753");
      if (n > .6)
        R(c, X + 3, Y + 1, 5, 2, "#6c9a4f")
    }
    if (t === "#") {
      R(c, X, Y, T, T, "#5d5a70");
      R(c, X, Y, T, 4, "#77748c");
      const o = y % 2 * 8;
      R(c, X, Y + 9, T, 1, "#474459");
      R(c, X + (4 + o) % 16, Y + 4, 1, 5, "#474459");
      R(c, X + (12 + o) % 16, Y + 10, 1, 6, "#474459")
    }
    if (t === "k") {
      R(c, X, Y, T, T, "#5c3a20");
      for (let r = 0; r < 2; r++)
        for (let i = 0; i < 6; i++)
          R(c, X + 2 + i * 2, Y + 2 + r * 7, 2, 5,
            ["#b5482a", "#3f7a8c", "#d9a441", "#5d7d3a", "#7d5a94"][rnd(x * 7 + i, y * 3 + r) * 5 | 0]);
      R(c, X, Y + 7, T, 2, "#7d5230");
      R(c, X, Y + 14, T, 2, "#7d5230")
    }
    if (t === "d") {
      R(c, X, Y + 4, T, 8, "#a87142");
      R(c, X, Y + 4, T, 2, "#c08a58");
      R(c, X + 1, Y + 12, 2, 4, "#6d4524");
      R(c, X + 13, Y + 12, 2, 4, "#6d4524");
      R(c, X + 4, Y + 5, 6, 5, "#f0e4c4");
      R(c, X + 5, Y + 6, 4, 1, "#9c8a68");
      R(c, X + 5, Y + 8, 3, 1, "#9c8a68")
    }
    if (t === "r") {
      R(c, X + 3, Y + 1, 10, 13, "#c4bea6");
      R(c, X + 2, Y, 12, 3, "#d8d3bd");
      R(c, X + 2, Y + 13, 12, 3, "#9b957f");
      R(c, X + 6, Y + 4, 1, 8, "#a9a38b");
      n > .5 && R(c, X + 3, Y + 1, 3, 3, "#6c9a4f")
    }
    if (t === "W") {
      R(c, X + 1, Y + 6, 14, 9, "#8d8a95");
      R(c, X + 1, Y + 6, 14, 2, "#b5b1c4");
      R(c, X + 3, Y + 8, 10, 3, "#1f3f5c");
      R(c, X + 2, Y - 3, 2, 10, "#6d4524");
      R(c, X + 12, Y - 3, 2, 10, "#6d4524");
      R(c, X, Y - 6, 16, 4, "#a8452a");
      R(c, X + 2, Y - 8, 12, 2, "#c25a38");
      R(c, X + 7, Y - 2, 2, 7, "#d6b679")
    }
    if (t === "S") {
      R(c, X + 3, Y + 13, 11, 2, "rgba(20,40,25,.35)");
      R(c, X + 4, Y - 7, 8, 21, "#8f94a0");
      R(c, X + 5, Y - 9, 6, 2, "#a5aab5");
      R(c, X + 4, Y - 7, 2, 21, "#b3b8c2");
      R(c, X + 7, Y - 4, 3, 1, "#4fb3a5");
      R(c, X + 8, Y - 3, 1, 4, "#4fb3a5");
      R(c, X + 7, Y + 3, 1, 4, "#4fb3a5");
      R(c, X + 9, Y + 3, 1, 4, "#4fb3a5")
    }
    if (t === "B") {
      R(c, X + 6, Y + 11, 4, 5, "#6d4524");
      R(c, X + 3, Y + 1, 10, 11, "#e0a63a");
      R(c, X + 4, Y - 1, 8, 2, "#f2c14e");
      for (let i = 0; i < 3; i++)
        R(c, X + 3, Y + 3 + i * 3, 10, 1, "#b57a22");
      R(c, X + 7, Y + 7, 3, 2, "#3b2614")
    }
    if (t === "U") {
      [[1, 3], [6, -2], [11, 2]].forEach(([a, b]) => {
        R(c, X + a + 1, Y + b + 4, 2, 12 - b, "#4c8840");
        R(c, X + a - 1, Y + b, 6, 5, "#f2c14e");
        R(c, X + a, Y + b - 1, 4, 7, "#f2c14e");
        R(c, X + a + 1, Y + b + 1, 2, 3, "#6d4524")
      })
    }
    if (t === "t") {
      for (let i = 0; i < 8; i++)
        R(c, X + 7 - i, Y + i * 2, 2 + i * 2, 2, i % 2 ? "#d9c48c" : "#c9b073");
      R(c, X + 6, Y + 9, 4, 7, "#4a3524")
    }
  }));
  if (home) {
    R(c, 25 * T, 12 * T + 2, 6 * T, 12, "#8e3b46");
    R(c, 25 * T, 12 * T + 3, 6 * T, 1, "#d9a441");
    R(c, 25 * T, 12 * T + 12, 6 * T, 1, "#d9a441");
    [[26, 4], [29, 4], [34, 4]].forEach(([x, y]) => {
      R(c, x * T + 3, y * T + 3, 10, 11, "#8e3b46");
      R(c, x * T + 3, y * T + 3, 10, 2, "#d9a441");
      R(c, x * T + 7, y * T + 7, 2, 5, "#d9a441");
      R(c, x * T + 5, y * T + 9, 6, 1, "#d9a441")
    });
    [[25, 8], [30, 8], [25, 16], [30, 16]].forEach(([x, y]) => {
      const X = x * T, Y = y * T;
      R(c, X + 3, Y - 8, 10, 20, "#b5b1c4");
      R(c, X + 4, Y - 6, 2, 16, "#d0cddb");
      R(c, X + 2, Y - 10, 12, 3, "#cbc7d8");
      R(c, X + 2, Y + 11, 12, 3, "#8f8ca0")
    });
    R(c, 33 * T, 14 * T + 4, 2 * T, 3 * T, "#3f6f6b");
    R(c, 33 * T + 2, 14 * T + 6, 2 * T - 4, 3 * T - 4, "#4f8a80");
  }
  // tall things overlap what is behind them, so they come last, from back to front
  const tall = [];
  G.forEach(
      (row, y) => [...row].forEach(
          (t, x) => PLANT[t] && tall.push([y + 1, () => PLANT[t](c, x * T, y * T, rnd(x + ox, y + oy) > .5)])));
  s.objects.concat(s.made || []).forEach(([k, x, y, w, h,
                                           v]) => tall.push([y + h, () => THING[k](c, x * T, y * T, w * T, h * T, v)]));
  tall.sort((a, b) => a[0] - b[0]).forEach(q => q[1]());
  return cv
}

/* one pixel per tile, for the map of the world */
const MINI = {
  "~": "#3a7fae",
  T: "#2f6b3d",
  P: "#1f5a3a",
  N: "#7fa396",
  O: "#b9541f",
  Y: "#4a9c55",
  K: "#4c8a4f",
  M: "#6d7482",
  C: "#79706a",
  "#": "#5d5a70",
  X: "#8f4a30",
  p: "#d6b679",
  j: "#aebbc7",
  b: "#9a6a3c",
  q: "#9a6a3c",
  i: "#a6d3e6",
  e: "#6fa3c4",
  v: "#5fc4c9",
  s: "#8d8a95",
  r: "#c4bea6",
  c: "#4a3b3a",
  k: "#5c3a20",
  R: "#8b909c",
  y: "#a03a55"
};
const rowsNow = s => s.cut ? s.rows.map((r, y) => [...r].map((t, x) => s.cut[x + "," + y] || t).join("")) : s.rows;
function mini(s) {
  const cv = document.createElement("canvas");
  cv.width = SW;
  cv.height = SH;
  const c = cv.getContext("2d");
  rowsNow(s).forEach(
      (row, y) => [...row].forEach(
          (t, x) => R(
              c, x, y, 1, 1, MINI[t] || (COLOR[t] || COLOR[s.biome === "coast" && y > 12 ? "a" : FLOOR[s.biome]])[0])));
  return cv
}

/* ---- inventions: 32 pixels wide, built from parts by form and material; accent colour and small details come from the record ---- */
const Q = (c, x, y, w, h, k) => R(c, x | 0, y | 0, w | 0, h | 0, k);
const MAT = {
  wood: ["#a0703f", "#c08a58", "#6d4524"],
  stone: ["#8b909c", "#b3b8c2", "#5f6570"],
  brick: ["#b0694a", "#cf8763", "#7f4630"],
  metal: ["#8fa6b8", "#d4e3ee", "#566a7a"],
  crystal: ["#8fd8e8", "#e2fbff", "#4f9fb8"],
  glass: ["#a9dccb", "#effff8", "#5f9f8c"],
  reeds: ["#c9a254", "#e3c57c", "#96762f"]
};
const ACCENT = ["#e0693f", "#5b63b7", "#f2c14e", "#d8334a", "#7bd389", "#a98be0", "#f4a6c0", "#fdf3cf"];
const plinth = (c, a, l, d) => {
  Q(c, 6, 27, 20, 3, d);
  Q(c, 6, 27, 20, 1, a)
};
const FORM = {
  signpost(c, a, l, d, k) {
    Q(c, 15, 8, 3, 20, d);
    Q(c, 7, 9, 15, 5, a);
    Q(c, 22, 10, 2, 3, a);
    Q(c, 10, 17, 15, 5, l);
    Q(c, 8, 18, 2, 3, l);
    Q(c, 9, 11, 9, 1, d)
  },
  "way-stone"(c, a, l, d, k) {
    Q(c, 10, 10, 12, 18, a);
    Q(c, 12, 7, 8, 3, a);
    Q(c, 11, 10, 3, 16, l);
    Q(c, 15, 13, 3, 9, k);
    Q(c, 13, 15, 7, 2, k)
  },
  footbridge(c, a, l, d) {
    Q(c, 2, 18, 28, 6, a);
    for (let i = 2; i < 30; i += 4)
      Q(c, i, 18, 1, 6, d);
    Q(c, 3, 12, 2, 8, d);
    Q(c, 27, 12, 2, 8, d);
    Q(c, 3, 12, 26, 2, l)
  },
  "lantern post"(c, a, l, d, k) {
    Q(c, 14, 10, 3, 18, d);
    Q(c, 10, 4, 11, 8, a);
    Q(c, 12, 5, 7, 6, "#ffe08a");
    Q(c, 9, 3, 13, 2, d);
    Q(c, 15, 1, 1, 2, k);
    plinth(c, a, l, d)
  },
  bench(c, a, l, d) {
    Q(c, 5, 18, 22, 4, a);
    Q(c, 5, 18, 22, 1, l);
    Q(c, 6, 10, 20, 4, a);
    Q(c, 7, 14, 2, 4, d);
    Q(c, 23, 14, 2, 4, d);
    Q(c, 7, 22, 3, 7, d);
    Q(c, 22, 22, 3, 7, d)
  },
  swing(c, a, l, d, k) {
    Q(c, 5, 6, 3, 23, d);
    Q(c, 24, 6, 3, 23, d);
    Q(c, 4, 5, 24, 3, a);
    Q(c, 11, 8, 1, 13, l);
    Q(c, 20, 8, 1, 13, l);
    Q(c, 9, 21, 14, 3, k)
  },
  gazebo(c, a, l, d, k) {
    for (let i = 0; i < 7; i++)
      Q(c, 15 - i * 2, 2 + i * 2, 3 + i * 4, 2, i % 2 ? a : l);
    Q(c, 6, 16, 3, 12, d);
    Q(c, 23, 16, 3, 12, d);
    Q(c, 14, 16, 3, 10, d);
    plinth(c, a, l, d);
    Q(c, 15, 0, 1, 2, k)
  },
  hammock(c, a, l, d, k) {
    Q(c, 3, 8, 3, 21, d);
    Q(c, 26, 8, 3, 21, d);
    for (let i = 0; i < 20; i++) {
      const y = 14 + Math.round(Math.sin(i / 19 * 3.14) * 7);
      Q(c, 6 + i, y, 1, 3, i % 3 ? k : l)
    }
  },
  birdhouse(c, a, l, d, k) {
    Q(c, 15, 18, 3, 11, d);
    for (let i = 0; i < 5; i++)
      Q(c, 15 - i * 2, 4 + i * 2, 3 + i * 4, 2, k);
    Q(c, 9, 13, 15, 9, a);
    Q(c, 14, 15, 5, 4, "#2b1d14");
    Q(c, 15, 20, 3, 1, l)
  },
  "water trough"(c, a, l, d) {
    Q(c, 5, 18, 22, 8, a);
    Q(c, 7, 19, 18, 4, "#2f6f9e");
    Q(c, 9, 20, 5, 1, "#a5d8ee");
    Q(c, 6, 26, 3, 3, d);
    Q(c, 23, 26, 3, 3, d);
    Q(c, 5, 18, 22, 1, l)
  },
  "burrow mound"(c, a, l, d, k) {
    Q(c, 6, 20, 20, 9, "#8a6d45");
    Q(c, 9, 15, 14, 6, "#8a6d45");
    Q(c, 9, 15, 14, 2, "#5fae62");
    Q(c, 6, 20, 4, 2, "#5fae62");
    Q(c, 13, 21, 7, 8, "#2b1d14");
    Q(c, 12, 20, 9, 2, a);
    Q(c, 11, 22, 2, 7, a);
    Q(c, 20, 22, 2, 7, a)
  },
  "feeding table"(c, a, l, d, k) {
    Q(c, 15, 17, 3, 12, d);
    Q(c, 6, 15, 21, 3, a);
    Q(c, 6, 15, 21, 1, l);
    for (const [x, y] of [[9, 13], [13, 12], [18, 13], [22, 12]])
      Q(c, x, y, 2, 2, k);
    plinth(c, a, l, d)
  },
  lamp(c, a, l, d) {
    Q(c, 13, 20, 6, 8, d);
    Q(c, 10, 9, 12, 12, a);
    Q(c, 12, 11, 8, 8, "#ffe08a");
    Q(c, 14, 13, 4, 4, "#fff");
    Q(c, 12, 6, 8, 3, d);
    plinth(c, a, l, d)
  },
  beacon(c, a, l, d, k) {
    for (let i = 0; i < 16; i++)
      Q(c, 11 - (i / 5 | 0), 13 + i, 10 + 2 * (i / 5 | 0), 1, i % 5 ? a : d);
    Q(c, 9, 10, 14, 3, l);
    Q(c, 12, 3, 8, 7, "#f9a03f");
    Q(c, 14, 1, 4, 6, "#ffe08a")
  },
  "fire bowl"(c, a, l, d) {
    Q(c, 15, 20, 3, 8, d);
    Q(c, 8, 16, 17, 5, a);
    Q(c, 10, 21, 13, 2, d);
    Q(c, 11, 9, 11, 7, "#e8642c");
    Q(c, 14, 6, 5, 9, "#f9c74f");
    plinth(c, a, l, d)
  },
  "glow arch"(c, a, l, d, k) {
    Q(c, 5, 10, 5, 19, a);
    Q(c, 22, 10, 5, 19, a);
    Q(c, 8, 6, 16, 5, a);
    Q(c, 11, 4, 10, 3, a);
    for (const [x, y] of [[7, 14], [7, 22], [24, 14], [24, 22], [15, 6]])
      Q(c, x, y, 2, 3, "#ffe08a")
  },
  "standing stone"(c, a, l, d, k) {
    Q(c, 11, 6, 10, 22, a);
    Q(c, 13, 3, 6, 3, a);
    Q(c, 11, 6, 3, 20, l);
    Q(c, 19, 12, 2, 16, d);
    Q(c, 15, 10, 1, 12, k);
    Q(c, 16, 12, 3, 1, k);
    Q(c, 16, 17, 3, 1, k);
    plinth(c, a, l, d)
  },
  statue(c, a, l, d, k) {
    Q(c, 8, 23, 16, 6, d);
    Q(c, 12, 13, 9, 10, a);
    Q(c, 13, 6, 7, 7, a);
    Q(c, 14, 8, 2, 2, d);
    Q(c, 18, 8, 2, 2, d);
    Q(c, 9, 14, 3, 7, l);
    Q(c, 21, 14, 3, 7, l);
    Q(c, 13, 5, 7, 2, k)
  },
  "story pole"(c, a, l, d, k) {
    [a, l, k, a].forEach((q, i) => {
      Q(c, 11, 4 + i * 6, 11, 6, q);
      Q(c, 13, 6 + i * 6, 2, 2, "#2b1d14");
      Q(c, 18, 6 + i * 6, 2, 2, "#2b1d14");
      Q(c, 14, 8 + i * 6, 5, 1, d)
    });
    plinth(c, a, l, d)
  },
  mosaic(c, a, l, d, k, bits) {
    Q(c, 5, 9, 22, 20, d);
    for (let j = 0; j < 5; j++)
      for (let i = 0; i < 6; i++) {
        const b = bits[((i < 3 ? i : 5 - i) + j * 3) % 14];
        Q(c, 7 + i * 3, 11 + j * 3.4, 3, 3, [a, l, k, "#fdf3cf"][b & 3])
      }
  },
  bell(c, a, l, d, k) {
    Q(c, 6, 6, 3, 23, d);
    Q(c, 24, 6, 3, 23, d);
    Q(c, 5, 4, 23, 3, k);
    Q(c, 15, 7, 2, 3, d);
    Q(c, 12, 10, 8, 8, a);
    Q(c, 10, 18, 12, 3, a);
    Q(c, 13, 11, 2, 8, l);
    Q(c, 15, 21, 2, 3, d)
  },
  "wind chime"(c, a, l, d, k) {
    Q(c, 15, 2, 2, 5, d);
    Q(c, 6, 7, 20, 2, d);
    [8, 13, 18, 23].forEach((x, i) => {
      Q(c, x, 9, 1, 3, l);
      Q(c, x - 1, 12, 3, 8 + ((i * 5) % 9), a)
    });
    Q(c, 13, 9, 1, 19, l);
    Q(c, 11, 26, 5, 3, k)
  },
  drum(c, a, l, d, k) {
    Q(c, 7, 14, 18, 13, a);
    Q(c, 7, 13, 18, 3, "#f0e4c4");
    for (let i = 0; i < 5; i++)
      Q(c, 9 + i * 4, 17, 1, 9, k);
    Q(c, 7, 25, 18, 2, d);
    Q(c, 20, 6, 2, 8, d);
    Q(c, 19, 4, 4, 3, l)
  },
  fountain(c, a, l, d) {
    Q(c, 4, 22, 24, 7, a);
    Q(c, 6, 22, 20, 3, "#2f6f9e");
    Q(c, 14, 12, 4, 11, a);
    Q(c, 10, 11, 12, 3, l);
    Q(c, 15, 3, 2, 8, "#a5d8ee");
    Q(c, 11, 7, 2, 4, "#a5d8ee");
    Q(c, 19, 7, 2, 4, "#a5d8ee")
  }
};
const IW = 32, IH = 44, copy = c => {
  const t = Object.assign(document.createElement("canvas"), {width: IW, height: IH});
  t.getContext("2d").drawImage(c.canvas, 0, 0);
  c.clearRect(0, -12, IW, IH);
  return t
};
const ADDED = {
  second(c) {
    const t = copy(c);
    c.drawImage(t, -2, -3, 23, 32);
    c.drawImage(t, 13, 4, 19, 26)
  },
  taller(c) {
    const t = copy(c);
    c.drawImage(t, 0, 8, IW, 20, 0, -12, IW, 28);
    c.drawImage(t, 0, 28, IW, 16, 0, 16, IW, 16)
  },
  gilded(c) {
    const d = c.getImageData(0, 0, IW, IH).data;
    for (let x = 0; x < IW; x++)
      for (let y = 0; y < IH; y++)
        if (d[(y * IW + x) * 4 + 3] > 200) {
          if (y < 30)
            R(c, x, y - 12, 1, 2, "#f2c14e");
          break
        }
  },
  banner(c, k) {
    R(c, 29, 2, 1, 27, "#6d4524");
    R(c, 22, 3, 7, 7, k);
    R(c, 22, 10, 2, 2, k);
    R(c, 27, 10, 2, 2, k)
  },
  lamp(c) {
    R(c, 3, 10, 1, 4, "#6d4524");
    R(c, 1, 14, 5, 6, "#6d4524");
    R(c, 2, 15, 3, 4, "#ffe08a")
  },
  flowers(c, k) {
    [1, 6, 11, 18, 23, 28].forEach((x, i) => {
      R(c, x + 1, 30, 1, 2, "#3f7f48");
      R(c, x, 28, 3, 2, [k, "#f6e27a", "#fff"][i % 3])
    })
  }
};
function invention(v) {
  const cv = Object.assign(document.createElement("canvas"), {width: IW, height: IH}), c = cv.getContext("2d"),
        b = v.bytes, [a, l, d] = MAT[v.of], k = ACCENT[b[0] % 8];
  c.imageSmoothingEnabled = false;
  c.translate(0, 12);
  FORM[v.form](c, a, l, d, k, b);
  for (let i = 0; i < 1 + b[1] % 4; i++)
    R(c, 9 + b[2 + i] % 14, 13 + b[6 + i] % 13, 1, 1, ACCENT[b[10 + i] % 8]);
  for (const n in ADDED)
    if (v.adds.includes(n))
      ADDED[n](c, ACCENT[b[12] % 8]);  // always in this order, so the record alone is enough to draw it
  if (b[13] % 3 === 0 && !v.adds.includes("flowers")) {
    R(c, 28, 26, 3, 3, k);
    R(c, 29, 29, 1, 3, "#3f7f48")
  }
  if (b[11] % 3 === 0) {
    R(c, 1, 27, 4, 4, "#5f6570");
    R(c, 2, 26, 2, 1, "#8b909c")
  }
  return cv
}
THING.invention = (c, X, Y, w, h, v) => {
  R(c, X + 3, Y + 28, 27, 3, "rgba(15,30,25,.3)");
  c.drawImage(invention(v), X, Y - 12)
};

/* ---- people ---- */
const LOOK = {
  Fern: {hair: "#b34a26", skin: "#f3c7a0", cloak: "#e0693f", dark: "#a8452a", trim: "#f7e3b5"},
  Moss: {hair: "#4a4e96", skin: "#c98f66", cloak: "#5b63b7", dark: "#3f4588", trim: "#c9cff7"}
};
const DYE = {
  crimson: ["#b8323f", "#7f1f2b"],
  "forest green": ["#3f7a48", "#285232"],
  "midnight blue": ["#2f3f78", "#1d2850"],
  golden: ["#d9a032", "#a3741c"],
  plum: ["#84478f", "#5a2d63"],
  "snow white": ["#e6ebf0", "#b3bdc9"],
  "sea green": ["#3f9a86", "#28685a"],
  amber: ["#c97f2a", "#8a5316"],
  "storm grey": ["#7b8696", "#525c6b"],
  aurora: ["#5fd6a8", "#7a5fc8"]
};
const TRIM = {
  silver: "#d3dbe4",
  golden: "#f2c14e",
  rose: "#f4a6c0",
  teal: "#4fc3b5",
  copper: "#d08a5a",
  ivory: "#fff6e2",
  starlight: "#fff7a8"
};
const HAT = {
  "straw hat": (c, X, Y) => {
    R(c, X + 1, Y + 1, 14, 2, "#c79a3f");
    R(c, X + 4, Y - 2, 8, 3, "#e3bd62");
    R(c, X + 4, Y, 8, 1, "#b5482a")
  },
  "feather cap": (c, X, Y) => {
    R(c, X + 3, Y, 10, 3, "#3f7a48");
    R(c, X + 4, Y - 2, 7, 2, "#4f9459");
    R(c, X + 11, Y - 6, 2, 6, "#e8505b");
    R(c, X + 12, Y - 7, 1, 3, "#f7a1a8")
  },
  "flower crown": (c, X, Y) => {
    R(c, X + 3, Y + 1, 10, 2, "#4a9450");
    ["#f4a6c0", "#fff", "#f9d56e", "#b18cf0"].forEach((k, i) => R(c, X + 3 + i * 3, Y, 2, 2, k))
  },
  "miner's helmet": (c, X, Y) => {
    R(c, X + 3, Y - 1, 10, 4, "#d9a032");
    R(c, X + 2, Y + 2, 12, 1, "#a3741c");
    R(c, X + 7, Y - 1, 3, 3, "#fff6cf")
  },
  "top hat": (c, X, Y) => {
    R(c, X + 2, Y + 1, 12, 2, "#23202e");
    R(c, X + 4, Y - 7, 8, 8, "#312d40");
    R(c, X + 4, Y - 1, 8, 1, "#b8323f")
  },
  "woolly hat": (c, X, Y) => {
    R(c, X + 4, Y - 2, 8, 3, "#3f7fd0");
    R(c, X + 5, Y - 3, 6, 1, "#3f7fd0");
    R(c, X + 3, Y + 1, 10, 2, "#f7f1e1");
    R(c, X + 4, Y - 1, 8, 1, "#f7f1e1");
    R(c, X + 7, Y - 6, 3, 3, "#f7f1e1")
  },
  "blossom hat": (c, X, Y) => {
    R(c, X + 1, Y + 1, 14, 2, "#8fc27a");
    R(c, X + 4, Y - 2, 8, 3, "#a9d793");
    for (const a of [2, 6, 10])
      R(c, X + a, Y, 3, 2, "#f7a8c4"), R(c, X + a + 1, Y, 1, 1, "#f9d56e")
  },
  "sailor hat": (c, X, Y) => {
    R(c, X + 3, Y, 10, 3, "#fff");
    R(c, X + 4, Y - 2, 8, 2, "#e6ebf0");
    R(c, X + 3, Y + 2, 10, 1, "#2f3f78");
    R(c, X + 12, Y + 2, 2, 4, "#2f3f78")
  },
  "acorn cap": (c, X, Y) => {
    R(c, X + 2, Y, 12, 3, "#8a5a2e");
    R(c, X + 4, Y - 2, 8, 2, "#a3713c");
    for (let i = 0; i < 4; i++)
      R(c, X + 3 + i * 3, Y + (i % 2), 1, 1, "#6d4524");
    R(c, X + 7, Y - 5, 2, 3, "#6d4524")
  },
  "star hat": (c, X, Y) => {
    R(c, X + 1, Y + 1, 14, 2, "#2f2a66");
    R(c, X + 4, Y - 3, 8, 4, "#3f3888");
    R(c, X + 6, Y - 7, 5, 4, "#3f3888");
    R(c, X + 9, Y - 9, 3, 2, "#3f3888");
    R(c, X + 6, Y - 2, 2, 2, "#f9e27a");
    R(c, X + 9, Y - 5, 1, 1, "#f9e27a");
    R(c, X + 12, Y - 9, 2, 2, "#f9e27a")
  },
  "painter's beret": (c, X, Y) => {
    R(c, X + 3, Y - 1, 11, 3, "#b8323f");
    R(c, X + 5, Y - 3, 8, 2, "#d1495a");
    R(c, X + 9, Y - 4, 1, 1, "#7f1f2b")
  }
};
const PET = {
  frog: (c, X, Y, f) => {
    const y = Y - (f ? 3 : 0);
    R(c, X + 1, y + 10, 7, 4, "#4f9a4a");
    R(c, X + 1, y + 8, 2, 2, "#6cbb62");
    R(c, X + 6, y + 8, 2, 2, "#6cbb62");
    R(c, X + 2, y + 8, 1, 1, "#1d2a1c");
    R(c, X + 7, y + 8, 1, 1, "#1d2a1c");
    R(c, X, y + 13, 3, 1, "#3c7a39");
    R(c, X + 6, y + 13, 3, 1, "#3c7a39")
  },
  cat: (c, X, Y, f) => {
    R(c, X + 1, Y + 9, 7, 4, "#e39a4a");
    R(c, X, Y + 6, 4, 4, "#e39a4a");
    R(c, X, Y + 5, 1, 1, "#b8702c");
    R(c, X + 3, Y + 5, 1, 1, "#b8702c");
    R(c, X + 1, Y + 8, 1, 1, "#2b1d14");
    R(c, X + 1 + f, Y + 13, 1, 2, "#b8702c");
    R(c, X + 6 - f, Y + 13, 1, 2, "#b8702c");
    R(c, X + 8, Y + 6 + f, 1, 4, "#b8702c")
  },
  owl: (c, X, Y, f) => {
    const y = Y - 6 - f;
    R(c, X + 1, y, 6, 7, "#8a6a4a");
    R(c, X + 2, y + 3, 4, 4, "#d8c29a");
    R(c, X + 2, y + 1, 2, 2, "#fbe7a0");
    R(c, X + 5, y + 1, 1, 2, "#fbe7a0");
    R(c, X + 3, y + 3, 1, 1, "#e08a2c");
    R(c, X - 1, y + 2 + f, 2, 4, "#6b4f35");
    R(c, X + 7, y + 2 + f, 2, 4, "#6b4f35")
  },
  firefly: (c, X, Y, f) => {
    const y = Y - 3 + f * 2;
    R(c, X, y - 2, 6, 6, "rgba(240,255,150,.28)");
    R(c, X + 2, y, 2, 2, "#f6ff9e");
    R(c, X + 1, y - 1, 1, 1, "#fff");
    R(c, X + 4, y - 1, 1, 1, "#fff")
  },
  hedgehog: (c, X, Y, f) => {
    R(c, X + 2, Y + 8, 7, 6, "#6d4f35");
    for (let i = 0; i < 4; i++)
      R(c, X + 2 + i * 2, Y + 7 + (i % 2), 1, 2, "#a3825c");
    R(c, X, Y + 10, 3, 3, "#d8b48a");
    R(c, X - 1, Y + 11, 1, 1, "#23180f");
    R(c, X + 1, Y + 10, 1, 1, "#23180f");
    R(c, X + 2 + f, Y + 14, 2, 1, "#d8b48a");
    R(c, X + 6 - f, Y + 14, 2, 1, "#d8b48a")
  },
  "little dragon": (c, X, Y, f) => {
    const y = Y - 4 + f;
    R(c, X + 1, y + 3, 7, 5, "#3f9a6a");
    R(c, X - 1, y, 5, 4, "#4fb87f");
    R(c, X, y + 1, 1, 1, "#1d2a1c");
    R(c, X + 3, y - 1, 1, 1, "#f2c14e");
    R(c, X + 2, y + 7, 5, 1, "#f2e29a");
    R(c, X + 8, y + 5, 3, 2, "#3f9a6a");
    R(c, X + 10, y + 3, 1, 2, "#f2c14e");
    R(c, X + 4, y + (f ? 4 : -2), 5, 3, "#e8895a");
    R(c, X - 3, y + 2, 2, 1, f ? "#f9c74f" : "rgba(0,0,0,0)")
  },
  "white fox": (c, X, Y, f) => {
    R(c, X + 1, Y + 9, 7, 4, "#f2f4f8");
    R(c, X - 1, Y + 6, 5, 4, "#f2f4f8");
    R(c, X - 1, Y + 4, 1, 2, "#c4cddb");
    R(c, X + 3, Y + 4, 1, 2, "#c4cddb");
    R(c, X, Y + 8, 1, 1, "#2b1d14");
    R(c, X + 8, Y + 6 + f, 3, 5, "#dfe6f0");
    R(c, X + 9, Y + 5 + f, 2, 2, "#8fd0ea");
    R(c, X + 1 + f, Y + 13, 1, 2, "#c4cddb");
    R(c, X + 6 - f, Y + 13, 1, 2, "#c4cddb")
  }
};
const FIT = {
  "flower boxes": (c, X, Y) => {
    for (const a of [6, 32]) {
      R(c, X + a, Y + 37, 11, 3, "#6d4524");
      for (let i = 0; i < 4; i++)
        R(c, X + a + i * 3, Y + 35, 2, 2, ["#e8505b", "#f9d56e", "#fff", "#f59cb8"][i])
    }
  },
  "round rug": (c, X, Y, w, h) => {
    R(c, X + 16, Y + h - 1, 16, 5, "#84478f");
    R(c, X + 18, Y + h, 12, 3, "#f2c14e");
    R(c, X + 20, Y + h + 1, 8, 1, "#84478f")
  },
  "door lamp": (c, X, Y) => {
    R(c, X + 15, Y + 28, 3, 5, "#3b2614");
    R(c, X + 15, Y + 29, 3, 3, "#ffe08a")
  },
  weathervane: (c, X) => {},
  bunting: (c, X, Y, w) => {
    for (let i = 0; i < 9; i++)
      R(c, X + 3 + i * 5, Y + 20 + (i % 2), 3, 4, ["#e8505b", "#f9d56e", "#4fc3b5", "#fff"][i % 4])
  },
  sundial: (c, X, Y, w, h) => {
    R(c, X + w - 1, Y + h - 7, 7, 6, "#a3a9b5");
    R(c, X + w - 2, Y + h - 9, 9, 3, "#c9ced8");
    R(c, X + w + 2, Y + h - 12, 1, 4, "#d9a032")
  }
};
FIT.weathervane = (c, X, Y) => {
  R(c, X + 13, Y - 15, 1, 12, "#3a3f4a");
  R(c, X + 9, Y - 13, 9, 1, "#d9a032");
  R(c, X + 17, Y - 14, 2, 3, "#d9a032")
};
Object.assign(FIT, {
  "wind chimes": (c, X, Y) => {
    R(c, X + 34, Y + 22, 9, 1, "#6d4524");
    for (let i = 0; i < 4; i++)
      R(c, X + 35 + i * 2, Y + 23, 1, 3 + (i * 2) % 5, "#d4e3ee")
  },
  "fir tree": (c, X, Y, w, h) => {
    const x = X - 13, y = Y + h - 24;
    R(c, x + 5, y + 19, 3, 4, "#6d4524");
    [[5, 0, 3], [4, 3, 5], [3, 6, 7], [2, 10, 9], [1, 14, 11]].forEach(([a, b, k], i) => {
      R(c, x + a, y + b, k, i < 2 ? 3 : 4, i % 2 ? "#2f6b45" : "#3a7f52");
      R(c, x + a + (i * 3) % k, y + b + 2, 1, 1, ["#f9d56e", "#e8505b", "#8fd8e8"][i % 3])
    });
    R(c, x + 6, y - 2, 1, 2, "#f9e27a")
  },
  "paper stars": (c, X, Y) => {
    for (let i = 0; i < 5; i++) {
      const x = X + 5 + i * 9, y = Y + 22 + (i % 2) * 2;
      R(c, x + 1, Y + 19, 1, y - Y - 19, "#d8c29a");
      R(c, x, y + 1, 3, 1, "#fff6cf");
      R(c, x + 1, y, 1, 3, "#f9e27a")
    }
  },
  "tulip pots": (c, X, Y, w, h) => {
    for (const a of [1, 38]) {
      R(c, X + a, Y + h - 3, 9, 5, "#b0694a");
      for (let i = 0; i < 3; i++) {
        R(c, X + a + 1 + i * 3, Y + h - 7, 1, 4, "#4a9450");
        R(c, X + a + i * 3, Y + h - 10, 3, 3, ["#e8505b", "#f9d56e", "#f59cb8"][i])
      }
    }
  },
  "paper lanterns": (c, X, Y) => {
    R(c, X + 2, Y + 19, 44, 1, "#4a3524");
    ["#e8505b", "#f9a94e", "#4fc3b5", "#f59cb8"].forEach((k, i) => {
      R(c, X + 5 + i * 11, Y + 20, 6, 6, k);
      R(c, X + 6 + i * 11, Y + 22, 4, 2, "#fff2b3")
    })
  },
  "pumpkin lamp": (c, X, Y, w, h) => {
    const x = X + 7, y = Y + h - 5;
    R(c, x, y, 10, 7, "#e0762a");
    R(c, x + 4, y - 2, 2, 2, "#3f7f48");
    R(c, x + 2, y + 2, 2, 2, "#ffe08a");
    R(c, x + 6, y + 2, 2, 2, "#ffe08a");
    R(c, x + 2, y + 5, 6, 1, "#ffe08a")
  },
  "star globe": (c, X, Y, w, h) => {
    const x = X + 34, y = Y + h - 10;
    R(c, x + 3, y + 8, 2, 4, "#6d4524");
    R(c, x + 1, y + 11, 6, 1, "#6d4524");
    R(c, x, y + 1, 8, 6, "#2f2a66");
    R(c, x + 1, y, 6, 8, "#2f2a66");
    R(c, x + 2, y + 2, 1, 1, "#f9e27a");
    R(c, x + 5, y + 3, 1, 1, "#fff");
    R(c, x + 3, y + 5, 1, 1, "#8fd8e8");
    R(c, x - 1, y + 4, 10, 1, "#d9a032")
  },
  "welcome sign": (c, X, Y, w, h) => {
    const x = X + w + 1, y = Y + h - 24;
    R(c, x + 4, y + 6, 2, 9, "#6d4524");
    R(c, x, y, 11, 7, "#c08a58");
    R(c, x + 1, y + 1, 9, 5, "#e3c08a");
    R(c, x + 2, y + 3, 3, 1, "#6d4524");
    R(c, x + 6, y + 3, 2, 1, "#6d4524")
  }
});
/* the market: a stall that grows with its regulars, and the merchant's cart */
{
  const plain = THING.stall;
  THING.stall = (c, X, Y, w, h, v) => {
    const n = v || 0;
    plain(c, X, Y, w);
    if (n > 0)
      for (let i = 0; i < 6; i++)
        R(c, X + 2 + i * 5, Y - 1 + (i % 2), 2, 2, ["#f9d56e", "#e8505b", "#4fc3b5"][i % 3]);
    if (n > 1) {
      R(c, X + w - 9, Y + 10, 8, 6, "#a3713c");
      R(c, X + w - 8, Y + 9, 2, 2, "#b18cf0");
      R(c, X + w - 5, Y + 8, 2, 3, "#f59cb8")
    }
    if (n > 2) {
      R(c, X + 3, Y - 13, 1, 8, "#6d4524");
      R(c, X + 4, Y - 13, 7, 4, "#e8505b")
    }
    if (n > 3) {
      R(c, X + w - 5, Y - 12, 5, 6, "rgba(255,230,140,.35)");
      R(c, X + w - 4, Y - 11, 3, 4, "#ffe08a")
    }
  }
}
THING.cart = (c, X, Y, w) => {
  R(c, X + 2, Y + 13, w - 2, 3, "rgba(15,30,25,.3)");
  R(c, X + 2, Y + 3, w - 6, 8, "#5a2d63");
  R(c, X + 2, Y + 3, w - 6, 2, "#84478f");
  for (let i = 0; i < 4; i++)
    R(c, X + 4 + i * 6, Y, 4, 3, ["#8fd8e8", "#f9e27a", "#5fd6a8", "#f59cb8"][i]);
  R(c, X + 2, Y - 6, 1, 9, "#6d4524");
  R(c, X + w - 6, Y - 6, 1, 9, "#6d4524");
  for (let i = 0; i < 4; i++)
    R(c, X + 1 + i * 7, Y - 11, 7, 6, i % 2 ? "#d9a032" : "#3f3888");
  R(c, X + 5, Y - 9, 1, 1, "#fff");
  R(c, X + 19, Y - 9, 1, 1, "#fff");
  for (const a of [4, w - 11]) {
    R(c, X + a, Y + 9, 7, 7, "#3b2614");
    R(c, X + a + 2, Y + 11, 3, 3, "#c08a58")
  }
  R(c, X + w - 4, Y + 8, 5, 2, "#8f5a2b")
};
/* ---- inside the cottages: every piece is drawn in a box of 24 x 24 ---- */
const PIECE = {
  bed(c, x, y) {
    R(c, x + 2, y + 6, 20, 16, "#6d4524");
    R(c, x + 4, y + 8, 16, 13, "#d8483a");
    R(c, x + 5, y + 8, 14, 5, "#f7f1e1")
  },
  bookshelf(c, x, y) {
    R(c, x + 2, y, 20, 22, "#6d4524");
    for (let r = 0; r < 3; r++) {
      R(c, x + 4, y + 2 + r * 7, 16, 5, "#2b1d14");
      for (let i = 0; i < 5; i++)
        R(c, x + 5 + i * 3, y + 2 + r * 7 + (i % 2), 2, 5 - (i % 2),
          ["#d8483a", "#7bab4f", "#5fa3cc", "#f2c14e", "#a98be0"][(i + r) % 5])
    }
  },
  armchair(c, x, y) {
    R(c, x + 4, y + 4, 16, 10, "#2f8f7f");
    R(c, x + 2, y + 11, 20, 9, "#3aa592");
    R(c, x + 6, y + 11, 12, 5, "#f4a6c0");
    R(c, x + 3, y + 20, 3, 3, "#6d4524");
    R(c, x + 18, y + 20, 3, 3, "#6d4524")
  },
  hearth(c, x, y) {
    R(c, x + 2, y + 2, 20, 21, "#8b909c");
    R(c, x, y + 1, 24, 3, "#b3b8c2");
    R(c, x + 6, y + 10, 12, 13, "#2b1d14");
    R(c, x + 8, y + 15, 8, 7, "#e8642c");
    R(c, x + 10, y + 13, 4, 8, "#f9c74f")
  },
  "hanging lantern"(c, x, y) {
    R(c, x + 11, y, 2, 6, "#4a4038");
    R(c, x + 7, y + 6, 10, 3, "#4a4038");
    R(c, x + 8, y + 9, 8, 9, "#ffe08a");
    R(c, x + 10, y + 11, 4, 4, "#fff");
    R(c, x + 7, y + 18, 10, 2, "#4a4038")
  },
  "potted fern"(c, x, y) {
    R(c, x + 8, y + 15, 8, 8, "#b5482a");
    for (const [a, b, w] of [[4, 8, 6], [14, 8, 6], [9, 3, 6], [6, 11, 5], [13, 11, 5]])
      R(c, x + a, y + b, w, 4, "#5fae62");
    R(c, x + 11, y + 7, 2, 8, "#3f7f48")
  },
  "map table"(c, x, y) {
    R(c, x + 1, y + 10, 22, 4, "#8f6536");
    R(c, x + 4, y + 4, 16, 8, "#eae4d4");
    R(c, x + 7, y + 6, 4, 3, "#7bab4f");
    R(c, x + 13, y + 7, 5, 2, "#5fa3cc");
    R(c, x + 3, y + 14, 3, 9, "#6d4524");
    R(c, x + 18, y + 14, 3, 9, "#6d4524")
  },
  telescope(c, x, y) {
    R(c, x + 5, y + 7, 14, 5, "#c9a13c");
    R(c, x + 17, y + 5, 5, 6, "#f2c14e");
    R(c, x + 11, y + 12, 2, 11, "#6d4524");
    R(c, x + 7, y + 18, 2, 5, "#6d4524");
    R(c, x + 15, y + 18, 2, 5, "#6d4524")
  },
  "fish tank"(c, x, y) {
    R(c, x + 2, y + 6, 20, 13, "#5fa3cc");
    R(c, x + 2, y + 5, 20, 2, "#566a7a");
    R(c, x + 6, y + 10, 5, 3, "#f9a03f");
    R(c, x + 13, y + 14, 4, 2, "#f4a6c0");
    R(c, x + 17, y + 12, 2, 6, "#5fae62");
    R(c, x + 3, y + 19, 18, 4, "#6d4524")
  },
  "herb rack"(c, x, y) {
    R(c, x + 2, y + 4, 20, 2, "#6d4524");
    [4, 9, 14, 19].forEach((a, i) => {
      R(c, x + a, y + 6, 1, 3, "#c9a254");
      R(c, x + a - 1, y + 9, 3, 8, ["#5fae62", "#a98be0", "#7bab4f", "#d9a441"][i])
    })
  },
  "music box"(c, x, y) {
    R(c, x + 6, y + 14, 12, 8, "#a0703f");
    R(c, x + 6, y + 12, 12, 3, "#c08a58");
    R(c, x + 11, y + 6, 2, 6, "#f2c14e");
    R(c, x + 13, y + 6, 4, 2, "#f2c14e");
    R(c, x + 9, y + 11, 3, 2, "#f2c14e")
  },
  painting(c, x, y) {
    R(c, x + 3, y + 4, 18, 15, "#c9a13c");
    R(c, x + 5, y + 6, 14, 11, "#8fd8e8");
    R(c, x + 5, y + 13, 14, 4, "#5fae62");
    R(c, x + 13, y + 8, 4, 4, "#f9c74f")
  },
  workbench(c, x, y) {
    R(c, x + 1, y + 10, 22, 5, "#c08a58");
    R(c, x + 3, y + 15, 3, 8, "#6d4524");
    R(c, x + 18, y + 15, 3, 8, "#6d4524");
    R(c, x + 5, y + 6, 2, 4, "#6d4524");
    R(c, x + 3, y + 4, 6, 3, "#8b909c");
    R(c, x + 13, y + 8, 8, 2, "#b3b8c2")
  },
  hammock(c, x, y) {
    R(c, x, y + 4, 2, 19, "#6d4524");
    R(c, x + 22, y + 4, 2, 19, "#6d4524");
    for (let i = 0; i < 20; i++)
      R(c, x + 2 + i, y + 9 + Math.round(Math.sin(i / 19 * 3.14) * 8), 1, 4, i % 3 ? "#d8483a" : "#f7f1e1")
  },
  "tea table"(c, x, y) {
    R(c, x + 4, y + 12, 16, 3, "#c08a58");
    R(c, x + 11, y + 15, 2, 8, "#6d4524");
    R(c, x + 8, y + 7, 6, 5, "#f7f1e1");
    R(c, x + 14, y + 8, 3, 2, "#f7f1e1");
    R(c, x + 16, y + 9, 3, 3, "#5fa3cc")
  },
  "patchwork quilt"(c, x, y) {
    for (let i = 0; i < 4; i++)
      for (let k = 0; k < 3; k++)
        R(c, x + 4 + i * 4, y + 13 + k * 3, 4, 3, ["#f4a6c0", "#f2c14e", "#7bd389", "#a98be0"][(i + k) % 4])
  },
  "starry quilt"(c, x, y) {
    R(c, x + 4, y + 13, 16, 9, "#2f2a66");
    for (const [a, b] of [[6, 15], [11, 14], [16, 16], [8, 19], [14, 19]])
      R(c, x + a, y + b, 1, 1, "#f9e27a");
    R(c, x + 4, y + 13, 16, 1, "#6a62b8")
  },
  "woven rug"(c, x, y) {
    R(c, x - 6, y + 6, 36, 14, "#a8452a");
    R(c, x - 4, y + 8, 32, 10, "#f2c14e");
    R(c, x, y + 10, 24, 6, "#5b63b7");
    for (let i = 0; i < 7; i++)
      R(c, x - 7, y + 7 + i * 2, 1, 1, "#f7f1e1"), R(c, x + 30, y + 7 + i * 2, 1, 1, "#f7f1e1")
  },
  "leaf rug"(c, x, y) {
    R(c, x - 2, y + 8, 28, 10, "#3f7f48");
    R(c, x + 2, y + 6, 20, 14, "#3f7f48");
    R(c, x - 4, y + 11, 32, 4, "#5fae62");
    for (let i = 0; i < 5; i++)
      R(c, x + 2 + i * 5, y + 9 + (i % 2) * 6, 2, 2, "#7bd389")
  },
  "rocking chair"(c, x, y) {
    R(c, x + 5, y + 3, 3, 13, "#8f5a2b");
    R(c, x + 5, y + 13, 13, 3, "#a0703f");
    R(c, x + 16, y + 9, 2, 5, "#8f5a2b");
    R(c, x + 8, y + 5, 2, 7, "#d8483a");
    R(c, x + 7, y + 16, 2, 4, "#6d4524");
    R(c, x + 15, y + 16, 2, 4, "#6d4524");
    R(c, x + 4, y + 20, 16, 2, "#6d4524");
    R(c, x + 3, y + 19, 2, 2, "#6d4524");
    R(c, x + 19, y + 19, 2, 2, "#6d4524")
  },
  "writing desk"(c, x, y) {
    R(c, x + 1, y + 10, 22, 3, "#a0703f");
    R(c, x + 2, y + 13, 3, 10, "#6d4524");
    R(c, x + 15, y + 13, 7, 10, "#8f5a2b");
    R(c, x + 17, y + 16, 3, 1, "#f2c14e");
    R(c, x + 17, y + 20, 3, 1, "#f2c14e");
    R(c, x + 5, y + 8, 8, 2, "#f7f1e1");
    R(c, x + 16, y + 5, 3, 5, "#2f3f78");
    R(c, x + 18, y + 1, 1, 5, "#f7f1e1")
  },
  "grandfather clock"(c, x, y) {
    R(c, x + 6, y - 6, 12, 29, "#6d4524");
    R(c, x + 5, y - 8, 14, 3, "#8f5a2b");
    R(c, x + 8, y - 3, 8, 8, "#f7f1e1");
    R(c, x + 12, y - 2, 1, 4, "#23180f");
    R(c, x + 12, y + 1, 3, 1, "#23180f");
    R(c, x + 9, y + 8, 6, 11, "#2b1d14");
    R(c, x + 12, y + 8, 1, 7, "#d9a441");
    R(c, x + 11, y + 14, 3, 3, "#f2c14e")
  },
  "mushroom stool"(c, x, y) {
    R(c, x + 5, y + 11, 14, 4, "#d8483a");
    R(c, x + 7, y + 9, 10, 2, "#d8483a");
    R(c, x + 8, y + 11, 2, 2, "#fff");
    R(c, x + 14, y + 10, 2, 2, "#fff");
    R(c, x + 9, y + 15, 6, 7, "#f3e6cf")
  },
  "cushion pile"(c, x, y) {
    R(c, x + 2, y + 17, 18, 5, "#5b63b7");
    R(c, x + 4, y + 12, 15, 5, "#f2c14e");
    R(c, x + 6, y + 8, 12, 4, "#d1495a");
    R(c, x + 3, y + 18, 16, 1, "#7a82d0");
    R(c, x + 5, y + 13, 13, 1, "#ffe08a")
  },
  cactus(c, x, y) {
    R(c, x + 8, y + 17, 8, 6, "#c96f45");
    R(c, x + 10, y + 4, 4, 13, "#4a9450");
    R(c, x + 5, y + 8, 3, 2, "#4a9450");
    R(c, x + 5, y + 5, 2, 4, "#4a9450");
    R(c, x + 7, y + 9, 3, 2, "#4a9450");
    R(c, x + 14, y + 11, 4, 2, "#4a9450");
    R(c, x + 17, y + 7, 2, 5, "#4a9450");
    R(c, x + 11, y + 2, 2, 2, "#f59cb8")
  },
  "moon mirror"(c, x, y) {
    R(c, x + 7, y + 2, 10, 18, "#d9a441");
    R(c, x + 5, y + 5, 14, 12, "#d9a441");
    R(c, x + 8, y + 4, 8, 14, "#bfe4f4");
    R(c, x + 7, y + 7, 10, 8, "#bfe4f4");
    R(c, x + 9, y + 6, 2, 6, "#fff")
  },
  "model ship"(c, x, y) {
    R(c, x + 2, y + 19, 20, 2, "#6d4524");
    R(c, x + 5, y + 15, 14, 3, "#8f5a2b");
    R(c, x + 7, y + 18, 10, 1, "#6d4524");
    R(c, x + 11, y + 3, 1, 12, "#6d4524");
    R(c, x + 6, y + 5, 5, 8, "#f7f1e1");
    R(c, x + 13, y + 7, 5, 6, "#f7f1e1");
    R(c, x + 12, y + 2, 4, 2, "#d8483a")
  },
  "herb pot"(c, x, y) {
    R(c, x + 9, y + 17, 7, 5, "#c96f45");
    R(c, x + 8, y + 13, 3, 4, "#5fae62");
    R(c, x + 12, y + 11, 2, 6, "#7bab4f");
    R(c, x + 14, y + 13, 3, 3, "#5fae62")
  },
  "glass bird"(c, x, y) {
    R(c, x + 9, y + 15, 7, 4, "#8fd8e8");
    R(c, x + 14, y + 12, 4, 4, "#a5e3f0");
    R(c, x + 18, y + 13, 2, 1, "#f2c14e");
    R(c, x + 6, y + 14, 3, 2, "#c9f2fa");
    R(c, x + 11, y + 15, 3, 1, "#fff");
    R(c, x + 11, y + 19, 1, 3, "#8b909c");
    R(c, x + 9, y + 21, 6, 1, "#8b909c")
  },
  "crystal lamp"(c, x, y, t) {
    for (const [a, b, k, l] of [[5, 2, 14, 18], [2, 6, 20, 11]])
      R(c, x + a, y + b, k, l, `rgba(180,140,240,${.11 + .04 * Math.sin((t || 0) * 2)})`);
    R(c, x + 8, y + 19, 8, 4, "#6d4524");
    R(c, x + 9, y + 8, 6, 11, "#b18cf0");
    R(c, x + 10, y + 5, 4, 3, "#b18cf0");
    R(c, x + 10, y + 8, 2, 9, "#e6d8ff");
    R(c, x + 6, y + 13, 3, 6, "#8f6bd8");
    R(c, x + 15, y + 12, 3, 7, "#8f6bd8")
  },
  "star map"(c, x, y) {
    R(c, x + 1, y + 3, 22, 16, "#d9a441");
    R(c, x + 2, y + 4, 20, 14, "#1f2350");
    for (const [a, b] of [[5, 7], [9, 6], [13, 9], [17, 7], [8, 13], [14, 14], [18, 13]])
      R(c, x + a, y + b, 1, 1, "#fff6cf");
    R(c, x + 9, y + 7, 4, 1, "#5b63b7");
    R(c, x + 14, y + 9, 3, 1, "#5b63b7")
  },
  "glowing mushrooms"(c, x, y, t) {
    for (const [a, b, k, l] of [[4, 5, 16, 15], [1, 8, 22, 9]])
      R(c, x + a, y + b, k, l, `rgba(110,230,200,${.1 + .04 * Math.sin((t || 0) * 1.5)})`);
    R(c, x + 4, y + 19, 16, 4, "#5e3b1e");
    for (const [a, b, k] of [[5, 12, 7], [12, 8, 8], [10, 15, 5]]) {
      R(c, x + a, y + b, k, 3, "#6fe3c8");
      R(c, x + a + 2, y + b + 3, 2, 19 - b - 3, "#dff8ef")
    }
  },
  "news poster"(c, x, y) {
    R(c, x + 4, y + 2, 16, 18, "#f3ead2");
    R(c, x + 6, y + 4, 12, 2, "#3a2a1c");
    R(c, x + 6, y + 8, 12, 6, "#5fa3cc");
    R(c, x + 10, y + 10, 3, 3, "#fff");
    for (let i = 0; i < 2; i++)
      R(c, x + 6, y + 16 + i * 2, 11 - i * 4, 1, "#8a7a60")
  },
  "picture screen"(c, x, y, t, on) {
    R(c, x + 1, y + 2, 22, 16, "#4a4038");
    R(c, x + 2, y + 4, 20, 13, on ? "#fff6cf" : "#e6e1d2");
    if (on) {
      const i = (t * 2 | 0) % 3;
      R(c, x + 4, y + 7, 6 + i * 3, 7, "#5fa3cc");
      R(c, x + 14 - i, y + 9, 4, 5, "#d8483a")
    }
    R(c, x + 11, y + 18, 2, 3, "#4a4038")
  },
  "boss trophy"(c, x, y) {
    R(c, x + 6, y + 17, 12, 6, "#6d4524");
    R(c, x + 8, y + 4, 8, 8, "#f2c14e");
    R(c, x + 5, y + 5, 3, 4, "#f2c14e");
    R(c, x + 16, y + 5, 3, 4, "#f2c14e");
    R(c, x + 11, y + 12, 2, 5, "#d9a441");
    R(c, x + 9, y + 19, 6, 1, "#f2c14e")
  },
  "shelf of finds"(c, x, y) {
    R(c, x + 1, y + 9, 22, 2, "#6d4524");
    R(c, x + 1, y + 19, 22, 2, "#6d4524");
    ["#8fd8e8", "#d8483a", "#f2c14e", "#a98be0"].forEach(
        (q, i) => R(c, x + 3 + i * 5, y + 5 + (i % 2), 3, 4 - (i % 2), q));
    ["#5fae62", "#f4a6c0", "#c9a254", "#f7f1e1"].forEach(
        (q, i) => R(c, x + 3 + i * 5, y + 14 + (i % 3), 4, 5 - (i % 3), q))
  },
  "small model"(c, x, y, t, on, last) {
    R(c, x + 3, y + 18, 18, 5, "#8f5a2b");
    R(c, x + 3, y + 18, 18, 1, "#c08a58");
    if (last)
      c.drawImage(last, x + 4, y - 3, 16, 22);
    else {
      R(c, x + 7, y + 9, 10, 9, "#8b909c");
      R(c, x + 10, y + 5, 4, 4, "#f2c14e")
    }
  },
  "rune stone"(c, x, y, t) {
    R(c, x + 6, y + 5, 12, 18, "#6f7684");
    R(c, x + 8, y + 3, 8, 3, "#6f7684");
    R(c, x + 7, y + 5, 3, 17, "#8b909c");
    const q = `rgba(143,216,232,${.7 + .3 * Math.sin((t || 0) * 1.3)})`;
    R(c, x + 11, y + 8, 2, 10, q);
    R(c, x + 13, y + 9, 3, 1, q);
    R(c, x + 9, y + 14, 2, 1, q);
    R(c, x + 13, y + 15, 2, 2, q)
  }
};
const WALLS = {
  "warm wood": ["#8f6536", "#a0703f"],
  "white plaster": ["#d9d2c0", "#eae4d4"],
  "mossy stone": ["#6f7f6a", "#86967d"],
  "red brick": ["#9a5038", "#b0694a"],
  "midnight blue": ["#2c3566", "#3a457f"],
  "sunflower yellow": ["#d9a93a", "#eec255"],
  "rose pink": ["#c98a98", "#dfa6b2"],
  "sea green": ["#3f8a78", "#52a08d"]
},
      FLOORS = {
        pine: ["#b98a55", "#a97c4a"],
        "dark oak": ["#6b4a30", "#5d3f28"],
        "checkered tile": ["#e4dccb", "#8d9aa3"],
        "meadow green": ["#6f9a5c", "#668f54"],
        slate: ["#69727f", "#5e6673"]
      },
      FRONTS = {
        "white plaster": ["#e6dfcd", "#cfc6b0"],
        "mossy stone": ["#7b8b74", "#66755f"],
        "sky blue": ["#7fb4d6", "#6a9dbf"],
        "honey yellow": ["#e3b651", "#cd9f3d"],
        "rose pink": ["#dc9dab", "#c78795"]
      };
const PLACE = {
  "next to the bed": [30, 80],
  "under the window": [56, 78],
  "in the front left corner": [4, 112],
  "by the front wall": [34, 113],
  "in the front right corner": [100, 112],
  "above the bed": [4, 48],
  "left of the window": [29, 48],
  "right of the window": [79, 48],
  "on the bed": [4, 78],
  "in the middle of the room": [64, 93],
  "on the window sill": [53, 47],
  "at the back of the second room": [140, 80],
  "at the front of the second room": [148, 112],
  "on the wall of the second room": [132, 48],
  "on the left of the loft": [30, 16],
  "in the middle of the loft": [56, 16],
  "on the right of the loft": [82, 16]
};
/* a home, 180 x 140: the loft on top, the room, the second room beside it. What is not built yet stays an outline. in: {hero: [doing, wear]} */
function homeRoom(c, h, H, o) {
  const t = o.t || 0, W = 128, Y0 = 44, B = 140, box = (x, y, w, h) => {
    for (let i = 0; i < w; i += 6) {
      R(c, x + i, y, 3, 1, "#4f6a5c");
      R(c, x + i, y + h - 1, 3, 1, "#4f6a5c")
    }
    for (let i = 0; i < h; i += 6) {
      R(c, x, y + i, 1, 3, "#4f6a5c");
      R(c, x + w - 1, y + i, 1, 3, "#4f6a5c")
    }
  };
  c.clearRect(0, 0, 180, B);
  const wall = (x, y, w, k) => {
    const [a, b] = WALLS[H.walls];
    R(c, x, y, w, k, a);
    if (H.walls === "red brick" || H.walls === "mossy stone")
      for (let j = 0; j < k; j += 6)
        for (let i = -(j / 6 % 2) * 5; i < w; i += 10) {
          const l = Math.max(0, i), r = Math.min(w, i + 9);
          if (r > l)
            R(c, x + l, y + j, r - l, 5, b)
        }
    else
      for (let i = 0; i < w; i += 16)
        R(c, x + i + 1, y + 1, Math.min(14, w - i - 1), k - 3, b);
    R(c, x, y + k - 2, w, 2, "rgba(40,25,15,.45)")
  }, floor = (x, y, w, k) => {
    const [a, b] = FLOORS[H.floor];
    for (let j = 0; j < k; j += 8)
      if (H.floor === "checkered tile")
        for (let i = 0; i < w; i += 8)
          R(c, x + i, y + j, Math.min(8, w - i), Math.min(8, k - j), (i + j) / 8 % 2 ? a : b);
      else
        R(c, x, y + j, w, Math.min(8, k - j), j / 8 % 2 ? a : b)
  };
  wall(0, Y0, W, 38);
  floor(0, Y0 + 38, W, B - Y0 - 38);
  R(c, 54, Y0 + 8, 22, 18, "#6d4524");
  const hr = new Date().getHours(), n = hr < 6 || hr >= 20;
  R(c, 56, Y0 + 10, 18, 14, n ? "#27315f" : "#bfe4f4");
  R(c, 64, Y0 + 10, 2, 14, "#6d4524");
  if (n) {
    R(c, 58, Y0 + 12, 1, 1, "#fff");
    R(c, 69, Y0 + 15, 1, 1, "#fff")
  } else
    R(c, 58, Y0 + 18, 5, 3, "#fff");
  R(c, 53, Y0 + 25, 24, 2, "#8f5a2b");
  if (H.level > 1) {
    PIECE.hearth(c, 103, Y0 + 16);
    const f = (t * 5 | 0) % 3;
    R(c, 111, Y0 + 31, 8, 6, "#e8642c");
    R(c, 112 + f, Y0 + 28, 3, 8, "#f9c74f");
    R(c, 103, Y0 + 38, 24, 3, "rgba(255,180,80,.2)");
    R(c, 107, Y0 + 41, 16, 2, "rgba(255,180,80,.12)")
  }
  PIECE.bed(c, 4, 78);
  if (H.level > 2) {
    wall(130, Y0, 48, 38);
    floor(130, Y0 + 38, 48, B - Y0 - 38);
    R(c, 128, Y0, 2, B - Y0, "#3a2718");
    R(c, 126, Y0 + 48, 6, 26, FLOORS[H.floor][0]);
    const s = H.second, x = 156, y = Y0 + 16;
    if (s === "study") {
      R(c, x - 1, Y0 + 4, 22, 34, "#5e3b1e");
      for (let r = 0; r < 4; r++)
        for (let i = 0; i < 5; i++)
          R(c, x + 1 + i * 4, Y0 + 6 + r * 8, 3, 6,
            ["#d8483a", "#7bab4f", "#5fa3cc", "#f2c14e", "#a98be0"][(i + r * 2) % 5])
    }
    if (s === "workshop") {
      R(c, x, Y0 + 5, 20, 12, "#5e3b1e");
      R(c, x + 2, Y0 + 7, 2, 8, "#b3b8c2");
      R(c, x + 7, Y0 + 7, 5, 3, "#8b909c");
      R(c, x + 9, Y0 + 10, 1, 5, "#c08a58");
      R(c, x + 15, Y0 + 7, 1, 8, "#c08a58");
      R(c, x - 2, Y0 + 30, 22, 4, "#c08a58");
      R(c, x, Y0 + 34, 3, 8, "#6d4524");
      R(c, x + 15, Y0 + 34, 3, 8, "#6d4524")
    }
    if (s === "trophy hall") {
      R(c, x + 2, Y0 + 4, 14, 16, "#8f1f2b");
      R(c, x + 4, Y0 + 20, 10, 4, "#8f1f2b");
      R(c, x + 7, Y0 + 8, 4, 8, "#f2c14e");
      R(c, x, Y0 + 30, 20, 8, "#6d4524");
      for (let i = 0; i < 3; i++)
        R(c, x + 2 + i * 6, Y0 + 26 - (i % 2) * 3, 4, 4 + (i % 2) * 3, "#f2c14e")
    }
    if (s === "greenhouse") {
      R(c, x - 4, Y0 + 3, 24, 26, "#6d4524");
      R(c, x - 3, Y0 + 4, 22, 24, n ? "#35407a" : "#c9ecfa");
      R(c, x + 7, Y0 + 4, 1, 24, "#6d4524");
      for (let i = 0; i < 4; i++) {
        R(c, x - 3 + i * 6, Y0 + 32, 5, 6, "#b5482a");
        R(c, x - 2 + i * 6, Y0 + 24 + (i % 2) * 3, 3, 8 - (i % 2) * 3, "#5fae62");
        R(c, x - 2 + i * 6, Y0 + 23 + (i % 2) * 3, 2, 2, ["#f59cb8", "#f9d56e"][i % 2])
      }
    }
    if (s === "kitchen") {
      R(c, x - 2, Y0 + 18, 22, 20, "#8b909c");
      R(c, x - 2, Y0 + 17, 22, 3, "#c9c6d6");
      R(c, x + 2, Y0 + 25, 9, 9, "#2b1d14");
      R(c, x + 4, Y0 + 29, 5, 4, "#e8642c");
      R(c, x + 3, Y0 + 11, 9, 6, "#4a4f5c");
      R(c, x + 5 + (t * 2 | 0) % 2, Y0 + 6, 2, 3, "rgba(255,255,255,.5)");
      R(c, x, Y0 + 4, 18, 1, "#6d4524");
      for (let i = 0; i < 3; i++)
        R(c, x + 3 + i * 5, Y0 + 5, 2, 4, "#d9a441")
    }
  } else
    box(130, Y0, 48, B - Y0);
  if (H.level > 3) {
    for (let j = 0; j < 42; j++) {
      const w = Math.min(64, 30 + j);
      R(c, 64 - w, j, 2 * w, 1, h === "Moss" ? "#4a5199" : "#b9552f")
    }
    for (let j = 4; j < 40; j++) {
      const w = Math.min(60, 24 + j);
      R(c, 64 - w, j, 2 * w, 1, WALLS[H.walls][j % 8 ? 1 : 0])
    }
    R(c, 4, 38, 120, 6, "#8f5a2b");
    R(c, 4, 38, 120, 1, "#c08a58");
    for (let i = 0; i < 3; i++)
      R(c, 108, 46 + i * 4, 10, 1, "#c08a58");
    R(c, 107, 42, 2, 15, "#8f5a2b");
    R(c, 117, 42, 2, 15, "#8f5a2b");
    R(c, 58, 5, 12, 8, "#6d4524");
    R(c, 59, 6, 10, 6, n ? "#27315f" : "#bfe4f4")
  } else
    box(8, 4, 112, 37);
  const put = Object.entries(H.put), draw = z => put.forEach(([s, w]) => {
    const q = PLACE[s];
    if (q && PIECE[w] &&
        (s.includes("wall") && !s.includes("front") || s.startsWith("above") ||
                 s.endsWith("window") && !s.startsWith("under") || s.includes("sill") || s.startsWith("on the bed") ||
                 s.startsWith("in the middle of the room") ?
             0 :
             q[1]) === z)
      PIECE[w](c, q[0], q[1], t, o.on, o.last)
  });
  draw(0);
  const P = Object.entries(o.in || {}).map(([n, [doing, wear]], i) => {
    const sleep = doing === "sleeping", own = n === h;
    return { n, x: sleep ? 7 : own ? 76 : o.in[h] ? 98 : 80, y: sleep ? 82 : own ? 100 : 96, sleep, wear }
  });
  const zs = [...new Set([...put.map(([s]) => PLACE[s] ? PLACE[s][1] : 0), ...P.map(p => p.y)])].filter(z => z).sort(
      (a, b) => a - b);
  zs.forEach(z => {
    draw(z);
    P.filter(p => p.y === z).forEach(p => {
      if (p.sleep) {
        hero(c, p.n, p.x, p.y - 2, "down", 0, "", {...p.wear, pet: null});
        if (H.put["on the bed"])
          PIECE[H.put["on the bed"]](c, 4, 78);
        else
          R(c, 8, 91, 16, 8, "#d8483a");
        R(c, 24 + (t % 2 | 0) * 2, 74 - (t % 2 | 0) * 3, 3, 1, "#fff")
      } else
        hero(c, p.n, p.x, p.y, "down", 0, "", p.wear)
    })
  })
}
/* outside: the new front, the loft's window and the little yard */
{
  const plain = THING.cottage;
  THING.cottage = (c, X, Y, w, h, v) => {
    const o = typeof v === "object" ? v : {moss: v}, f = FRONTS[o.outside];
    plain(c, X, Y, w, h, +o.moss);
    if (f) {
      for (let i = 0; i < h - 20; i++)
        R(c, X + 3, Y + 20 + i, w - 6, 1, i % 5 === 4 ? f[1] : f[0]);
      R(c, X + 19, Y + 30, 10, h - 30, "#5e3b1e");
      R(c, X + 26, Y + 38, 2, 2, "#f2c14e");
      for (const a of [7, 33]) {
        R(c, X + a, Y + 28, 9, 9, "#6d4524");
        R(c, X + a + 1, Y + 29, 7, 7, "#ffe08a");
        R(c, X + a + 4, Y + 29, 1, 7, "#8f5a2b");
        R(c, X + a + 1, Y + 32, 7, 1, "#8f5a2b")
      }
    }
    if (o.level > 1)
      for (let i = 0; i < 3; i++)
        R(c, X + w - 12 + i * 2, Y - 13 - i * 4, 4, 3, "rgba(230,235,240,.55)");
    if (o.level > 2) {
      R(c, X + w - 4, Y + 27, 8, h - 28, f ? f[1] : "#9a5a40");
      R(c, X + w - 5, Y + 24, 10, 4, o.moss ? "#4a5199" : "#c9582f");
      R(c, X + w - 2, Y + 32, 4, 5, "#ffe08a")
    }
    if (o.level > 3) {
      R(c, X + 17, Y + 4, 13, 11, o.moss ? "#3f4588" : "#a8452a");
      R(c, X + 19, Y + 6, 9, 8, "#f7e3b5");
      R(c, X + 20, Y + 7, 7, 6, "#ffe08a");
      R(c, X + 23, Y + 7, 1, 6, "#8f5a2b");
      for (let i = 0; i < 4; i++) {
        R(c, X + 1 + i * 5, Y + h - 1, 2, 5, "#e3c08a");
        R(c, X + 31 + i * 5, Y + h - 1, 2, 5, "#e3c08a")
      }
      R(c, X + 1, Y + h + 1, 17, 1, "#c9a86a");
      R(c, X + 31, Y + h + 1, 17, 1, "#c9a86a")
    }
  }
}
/* a small picture of one thing for sale, 24 x 24 */
function good(c, id) {
  const [k, ...r] = id.split(":"), w = r.join(":");
  c.clearRect(0, 0, 24, 24);
  c.save();
  c.translate(-2, -3);
  if (k === "piece" && PIECE[w]) {
    c.save();
    c.translate(3, w === "grandfather clock" ? 8 : 3);
    if (w.endsWith("rug"))
      c.scale(.68, .8), c.translate(7, 2);
    PIECE[w](c, 0, 0);
    c.restore()
  } else if (k === "walls" && WALLS[w])
    for (let i = 0; i < 3; i++)
      R(c, 5 + i * 7, 6, 6, 18, WALLS[w][i % 2]);
  else if (k === "floor" && FLOORS[w])
    for (let j = 0; j < 4; j++)
      for (let i = 0; i < 4; i++)
        R(c, 4 + i * 5, 5 + j * 5, 5, 5, FLOORS[w][w === "checkered tile" ? (i + j) % 2 : j % 2]);
  else if (k === "outside" && FRONTS[w]) {
    R(c, 6, 13, 16, 11, FRONTS[w][0]);
    R(c, 6, 22, 16, 1, FRONTS[w][1]);
    R(c, 12, 17, 4, 7, "#5e3b1e");
    for (let i = 0; i < 5; i++)
      R(c, 9 - i, 8 + i, 10 + i * 2, 1, "#a8452a")
  } else if (k === "hat" && HAT[w])
    HAT[w](c, 6, 14);
  else if (k === "pet" && PET[w])
    PET[w](c, 9, 10, 0);
  else if (k === "scarf" || k === "dye" || k === "trim")
    hero(c, "Fern", 6, 8, "down", 0, "", {[k]: w});
  else if (FIT[w]) {
    const at = {
      "wind chimes": [-25, -12],
      "fir tree": [20, -20],
      "paper stars": [-2, -9],
      "tulip pots": [8, -32],
      "paper lanterns": [-6, -10],
      "pumpkin lamp": [2, -32],
      "star globe": [-24, -30],
      "welcome sign": [-40, -18],
      weathervane: [1, 20],
      bunting: [-6, -10],
      sundial: [-36, -26],
      "door lamp": [-2, -17],
      "flower boxes": [2, -24],
      "round rug": [-10, -36]
    }[w] ||
        [0, 0];
    FIT[w](c, at[0], at[1], 48, 48)
  }
  c.restore()
}
THING.fittings = (c, X, Y, w, h, v) => v.forEach(k => FIT[k] && FIT[k](c, X, Y, w, h));
THING.seeds = (c, X, Y, w, h, v) => {
  if (v.includes("sunflower"))
    for (const a of [3, 42]) {
      R(c, X + a + 1, Y - 7, 1, 12, "#3f7f48");
      R(c, X + a - 1, Y - 11, 5, 5, "#f2c14e");
      R(c, X + a, Y - 10, 3, 3, "#6d4524")
    }
  if (v.includes("pumpkin"))
    for (const [a, b] of [[8, 20], [30, 20], [20, 11]]) {
      R(c, X + a, Y + b, 7, 5, "#e0762a");
      R(c, X + a + 2, Y + b, 1, 5, "#b5561a");
      R(c, X + a + 3, Y + b - 2, 1, 2, "#3f7f48")
    }
  if (v.includes("bean"))
    for (const a of [14, 26]) {
      R(c, X + a, Y - 8, 1, 14, "#8f6536");
      for (let i = 0; i < 4; i++)
        R(c, X + a - 1 + (i % 2) * 2, Y - 7 + i * 3, 2, 2, "#5fae62")
    }
};
/* wear: what they bought, {trim, dye, scarf, hat, pet} */
function hero(c, n, X, Y, dir, step, pose, wear) {
  const W = wear || {}, d = DYE[W.dye],
        k = d || W.trim ?
      {...LOOK[n], ...(d ? {cloak: d[0], dark: d[1]} : {}), ...(W.trim ? {trim: TRIM[W.trim]} : {})} :
      LOOK[n],
        s = step ? 1 : 0;
  X |= 0;
  Y |= 0;
  if (W.pet && PET[W.pet]) {
    const back = dir === "right" ? -11 : 13;
    PET[W.pet](c, X + back, Y, s)
  }
  body(c, n, X, Y, dir, s, pose, k, W.hat);
  if (pose === "rest")
    return;
  if (W.scarf === "short cape") {
    if (dir === "up")
      R(c, X + 4, Y + 8, 8, 5, "#b8323f");
    else {
      R(c, X + 3, Y + 8, 2, 5, "#b8323f");
      R(c, X + 11, Y + 8, 2, 5, "#b8323f")
    }
    R(c, X + 4, Y + 8, 8, 1, "#f2c14e")
  } else if (W.scarf) {
    const q = W.scarf === "blue scarf" ? "#3f7fd0" : "#d8334a", x = X + (dir === "left" ? 11 : 4);
    R(c, X + 3, Y + 8, 10, 2, q);
    R(c, x, Y + 9, 2, 4 + s, q);
    if (W.scarf === "striped scarf") {
      for (const a of [4, 8, 12])
        R(c, X + a, Y + 8, 1, 2, "#fff6e2");
      R(c, x, Y + 11, 2, 1, "#fff6e2")
    }
  }
  if (W.hat && HAT[W.hat])
    HAT[W.hat](c, X, Y)
}
function body(c, n, X, Y, dir, s, pose, k, hat) {
  R(c, X + 3, Y + 14, 10, 2, "rgba(15,25,20,.35)");
  if (pose === "rest") {
    R(c, X + 2, Y + 9, 12, 6, k.cloak);
    R(c, X + 2, Y + 13, 12, 2, k.dark);
    R(c, X + 4, Y + 4, 8, 6, k.skin);
    R(c, X + 4, Y + 3, 8, 3, k.hair);
    R(c, X + 5, Y + 7, 2, 1, "#3a2a1c");
    R(c, X + 9, Y + 7, 2, 1, "#3a2a1c");
    return
  }
  R(c, X + 5, Y + 13 - s, 2, 2 + s, "#4a3524");
  R(c, X + 9, Y + 12 + s, 2, 3 - s, "#4a3524");
  R(c, X + 4, Y + 8, 8, 6, k.cloak);
  R(c, X + 4, Y + 12, 8, 1, k.trim);
  R(c, X + 4, Y + 13, 8, 1, k.dark);
  if (pose === "hold") {
    R(c, X + 3, Y + 4, 2, 6, k.cloak);
    R(c, X + 11, Y + 4, 2, 6, k.cloak);
    R(c, X + 3, Y + 3, 2, 2, k.skin);
    R(c, X + 11, Y + 3, 2, 2, k.skin)
  } else {
    R(c, X + 3, Y + 9, 2, 4, k.dark);
    R(c, X + 11, Y + 9, 2, 4, k.dark)
  }
  R(c, X + 4, Y + 2, 8, 7, k.skin);
  if (dir === "up")
    R(c, X + 4, Y + 1, 8, 7, k.hair);
  else {
    R(c, X + 4, Y + 1, 8, 3, k.hair);
    if (dir === "left") {
      R(c, X + 10, Y + 2, 2, 5, k.hair);
      R(c, X + 5, Y + 5, 1, 2, "#2b1d14")
    } else if (dir === "right") {
      R(c, X + 4, Y + 2, 2, 5, k.hair);
      R(c, X + 10, Y + 5, 1, 2, "#2b1d14")
    } else {
      R(c, X + 6, Y + 5, 1, 2, "#2b1d14");
      R(c, X + 9, Y + 5, 1, 2, "#2b1d14")
    }
  }
  if (n === "Moss") {
    if (hat) {
      R(c, X + 4, Y + 7, 8, 1, "rgba(60,30,20,.25)");
      return
    }
    R(c, X + 2, Y + 1, 12, 2, k.dark);
    R(c, X + 5, Y - 3, 6, 4, k.dark);
    R(c, X + 7, Y - 5, 3, 2, k.dark);
    R(c, X + 5, Y, 6, 1, "#f2c14e")
  } else {
    R(c, X + 3, Y + 8, 10, 2, k.trim);
    if (dir !== "up")
      R(c, X + 9, Y + 9, 2, 4, k.trim);
    R(c, X + 2, Y + 2, 2, 4, k.hair)
  }
}
/* the news studio, a place of its own: n = S.news.set, who = {name:[x step wear]}, pics = loaded pictures. seat() says where each role stands */
const DESKS = {
  script: [[56, 204], [438, 198]],
  wait: [[226, 192], [438, 198]],
  pictures: [[226, 192], [438, 198]],
  voice: [[226, 192], [438, 198]],
  captions: [[226, 192], [340, 204]],
  edit: [[508, 200], [566, 200]],
  done: [[196, 252], [256, 252]],
  static: [[226, 192], [438, 198]]
};
const FACE = {
  script: ["down", "left"],
  pictures: ["down", "left"],
  voice: ["down", "left"],
  wait: ["down", "left"],
  captions: ["right", "left"],
  edit: ["down", "down"],
  done: ["down", "down"],
  static: ["right", "left"]
};
/* the reel's words, two short rows at a time; row 2 of each page is the sentence it belongs to */
let PAGES = ["", []];
function page(n, now) {
  const k = n.script.join(" ");
  if (PAGES[0] !== k)
    PAGES = [
      k, n.script.flatMap(s => {
        const fold =
                  w => {
                    const L = [""];
                    for (const x of s.split(" ")) {
                      const q = L[L.length - 1];
                      if (q && (q + " " + x).length > w)
                        L.push(x);
                      else
                        L[L.length - 1] = q ? q + " " + x : x
                    }
                    return L
                  },
              L = [50, 46, 42, 38].map(fold).sort(
                  (a, b) => (a[a.length - 1].length < 18) - (b[b.length - 1].length < 18))[0],
              P = [];
        for (let i = 0; i < L.length; i += 2)
          P.push([L.slice(i, i + 2), s]);
        return P
      })
    ];
  return PAGES[1][(now / 5 | 0) % (PAGES[1].length || 1)]
}
const line = (n, now) => (page(n, now) || [, ""])[1];
function studio(c, n, who, pics, t, now) {
  const k = n.step, q = (x, y, w, h, f) => R(c, x | 0, y | 0, w | 0, h | 0, f), say = (s, x, y, f, z, al) => {
    c.fillStyle = f;
    c.font = `bold ${z}px ui-monospace,Menlo,monospace`;
    c.textAlign = al || "center";
    c.fillText(s, x, y)
  }, beat = t * 3 | 0;
  q(0, 0, PW, PH, "#2b2440");
  for (let x = 0; x < PW; x += 32)
    q(x, 0, 16, 218, "#332b4d");
  q(0, 212, PW, 6, "#1f1930");
  q(0, 218, PW, PH - 218, "#8a6a45");
  for (let y = 218, i = 0; y < PH; y += 19, i++) {
    q(0, y, PW, 1, "#72553a");
    for (let x = (i % 2) * 60 + 30; x < PW; x += 120)
      q(x, y, 1, 19, "#72553a")
  }
  /* the backdrops, one for each picture that is really there */
  const of = Math.max(n.of, n.shots.length) || 5, step = Math.min(58, Math.floor(366 / of)), w = step - 10,
        h = Math.round(w * 1.75), x0 = 136 + (366 - step * of >> 1);
  for (let i = 0; i < of; i++) {
    const x = x0 + i * step + 3, p = pics[i];
    q(x - 3, 17, w + 6, h + 6, "#6d4524");
    q(x - 3, 17, w + 6, 1, "#96693f");
    if (i < n.shots.length) {
      if (p && p.complete && p.naturalWidth)
        c.drawImage(p, x, 20, w, h);
      else {
        q(x, 20, w, h, "#5b7f8f");
        q(x, 20 + h * .65, w, h * .35, "#4d6b4a")
      }
    } else {
      q(x, 20, w, h, "#1b1730");
      say("?", x + w / 2, 20 + h / 2 + 6, "#4a4170", 18)
    }
  }
  /* on air only while the voice is being recorded */
  const live = k === "voice";
  q(24, 30, 84, 26, "#17122a");
  q(26, 32, 80, 22, live && (!t || beat % 4) ? "#d8334a" : "#4a2230");
  say("ON AIR", 66, 48, live ? "#fff6e2" : "#8a6070", 13);
  /* the monitor */
  q(26, 72, 80, 58, "#17122a");
  q(30, 76, 72, 44, "#0e1b22");
  q(60, 130, 12, 6, "#17122a");
  if (k === "static")
    for (let i = 0; i < 60; i++)
      q(30 + rnd(i, beat) * 70, 76 + rnd(beat, i) * 42, 3, 2, rnd(i, beat, 2) > .5 ? "#d3dbe4" : "#5d6672");
  else if (k === "wait")
    ["#d8334a", "#f2c14e", "#7bab4f", "#5fa3cc", "#a98be0", "#fdf3cf"].forEach((f, i) => q(30 + i * 12, 76, 12, 44, f));
  else {
    const p = pics[n.shots.length - 1];
    if (p && p.complete && p.naturalWidth)
      c.drawImage(p, 0, p.naturalHeight * .2 | 0, p.naturalWidth, p.naturalWidth * .61 | 0, 30, 76, 72, 44);
    else
      say("NEWS", 66, 103, "#5fa3cc", 16)
  }
  /* the clock and the shelf of film cans */
  q(538, 24, 34, 34, "#6d4524");
  q(541, 27, 28, 28, "#fdf3cf");
  const m = new Date(now * 1000), a = m.getMinutes() / 60 * 6.283,
        b = (m.getHours() % 12 + m.getMinutes() / 60) / 12 * 6.283;
  for (let i = 0; i < 11; i++)
    q(554 + Math.sin(a) * i, 40 - Math.cos(a) * i, 2, 2, "#2b1d14");
  for (let i = 0; i < 7; i++)
    q(554 + Math.sin(b) * i, 40 - Math.cos(b) * i, 2, 2, "#8f3620");
  q(526, 104, 92, 5, "#8f5a2b");
  for (let i = 0; i < 4; i++) {
    q(530 + i * 22, 92, 18, 12, i % 2 ? "#8b909c" : "#6d7482");
    q(530 + i * 22, 92, 18, 2, "#b3b8c2");
    q(537 + i * 22, 96, 4, 4, "#3a3f4a")
  }
  /* a lamp, brighter while pictures are taken */
  const lit = k === "pictures" || k === "voice" || k === "captions" || k === "script";
  q(420, 150, 4, 64, "#4a4038");
  q(408, 136, 30, 18, "#3a3f4a");
  q(404, 138, 5, 14, lit ? "#fff2b3" : "#6d6a78");
  if (lit) {
    c.fillStyle = "rgba(255,242,179,.10)";
    c.beginPath();
    c.moveTo(404, 138);
    c.lineTo(404, 152);
    c.lineTo(k === "script" ? 330 : 308, 228);
    c.lineTo(k === "script" ? 230 : 182, 228);
    c.fill()
  }
  const at = DESKS[k], sprite = (name, r) => {
    const [X, Y] = at[r], W = who[name], hop = k === "done" && t ? -Math.abs(Math.sin(t * 5 + r)) * 7 : 0;
    c.save();
    c.translate(X, Y + hop | 0);
    c.scale(3, 3);
    hero(
        c, name, 0, 0, FACE[k][r], (k === "edit" || k === "script" && r === 0) && beat % 2, k === "done" ? "hold" : "",
        W);
    c.restore()
  }, names = Object.keys(who);
  const all = () => names.forEach(x => sprite(x, x === n.anchor ? 0 : 1));
  if (k !== "done")
    all();
  const has = r => names.some(x => (x === n.anchor ? 0 : 1) === r);
  /* the writing desk */
  q(28, 240, 108, 8, "#c08a58");
  q(28, 248, 108, 3, "#8f5a2b");
  q(34, 251, 6, 32, "#6d4524");
  q(124, 251, 6, 32, "#6d4524");
  q(48, 228, 34, 12, "#fdf3cf");
  q(51, 231, 22, 1, "#9c8a68");
  q(51, 234, 27, 1, "#9c8a68");
  q(51, 237, 16, 1, "#9c8a68");
  q(100, 230, 9, 10, "#3a3f4a");
  if (k === "script" && has(0)) {
    const f = beat % 2;
    for (let i = 0; i < 9; i++)
      q(78 + i + f * 3, 236 - i * 2, 2, 3, "#f7f1e1")
  } else
    q(103, 220, 2, 11, "#f7f1e1");
  /* the news desk with its microphone */
  q(170, 228, 160, 9, "#a0703f");
  q(170, 228, 160, 2, "#c08a58");
  q(176, 237, 148, 44, "#7a4a26");
  q(176, 276, 148, 5, "#5e3b1e");
  q(224, 246, 52, 20, "#f2c14e");
  say("NEWS", 250, 261, "#2b1d14", 15);
  if (k !== "edit" && k !== "script" && k !== "done") {
    q(287, 212, 3, 17, "#4a4038");
    q(283, 204, 11, 11, live && beat % 2 ? "#d3dbe4" : "#8b909c")
  }
  /* the camera, looking at the desk */
  if (k !== "captions") {
    q(396, 212, 44, 28, "#3a3f4a");
    q(396, 212, 44, 3, "#565c69");
    q(382, 218, 15, 15, "#23202e");
    q(384, 221, 6, 9, "#8fd8e8");
    q(402, 201, 14, 11, "#6d7482");
    q(420, 199, 14, 13, "#6d7482");
    if (live && (!t || beat % 2))
      q(435, 216, 3, 3, "#ff4a4a");
    q(416, 240, 4, 46, "#4a4038");
    q(400, 283, 36, 4, "#4a4038")
  }
  if (k === "captions" && has(1)) {
    q(334, 232, 52, 32, "#fdf3cf");
    q(334, 232, 52, 2, "#d9c48c");
    for (let i = 0; i < 3; i++)
      q(341, 239 + i * 8, i === 2 ? 22 : 36, 3, "#2b1d14")
  }
  /* the cutting table */
  q(500, 238, 124, 8, "#c08a58");
  q(500, 246, 124, 3, "#8f5a2b");
  q(506, 249, 6, 34, "#6d4524");
  q(612, 249, 6, 34, "#6d4524");
  const r = k === "edit" ? t * 4 : 0;
  for (const X of [515, 609]) {
    q(X - 9, 226, 18, 12, "#6d7482");
    q(X - 6, 224, 12, 16, "#6d7482");
    q(X - 2 + Math.cos(r) * 4, 231 + Math.sin(r) * 4, 3, 3, "#23202e")
  }
  for (let i = 0; i < 12; i++)
    q(528 + (i * 6 + (k === "edit" ? t * 14 : 0)) % 70, 232, 4, 5, i % 2 ? "#23202e" : "#b3b8c2");
  /* the prompter: the reel's own words */
  if (k === "done")
    all();
  const s = !n.split && page(n, now);
  if (s) {
    q(104, 330, 432, 42, "#0c1210");
    q(104, 330, 432, 1, "#3b5648");
    s[0].forEach((x, i) => say(x.slice(0, 53), 320, (s[0].length > 1 ? 347 : 356) + i * 17, "#9ff0a8", 13))
  }
  if (n.flash) {
    c.fillStyle = `rgba(255,255,255,${n.flash})`;
    c.fillRect(110, 0, 390, 218)
  }
}
/* bosses: 48x52 pixels, X,Y the top left corner, f moves between 0 and 1 */
const FOE = [
  (c, X, Y, f, hurt) => {
    const a = hurt ? "#e9e4f2" : "#6d6a78", b = "#4c495a";
    R(c, X + 4, Y + 46, 42, 5, "rgba(15,20,25,.4)");
    R(c, X + 12, Y + 8 - f, 24, 18, a);
    R(c, X + 6, Y + 22 - f, 36, 20, a);
    R(c, X + 6, Y + 36 - f, 36, 6, b);
    R(c, X, Y + 22 + f * 2, 8, 18, a);
    R(c, X + 40, Y + 22 + f * 2, 8, 18, a);
    R(c, X, Y + 36 + f * 2, 8, 6, b);
    R(c, X + 40, Y + 36 + f * 2, 8, 6, b);
    R(c, X + 10, Y + 40, 10, 10, b);
    R(c, X + 28, Y + 40, 10, 10, b);
    R(c, X + 16, Y + 14 - f, 6, 4, "#ff8a3c");
    R(c, X + 26, Y + 14 - f, 6, 4, "#ff8a3c");
    R(c, X + 18, Y + 28 - f, 12, 2, "#ff8a3c");
    R(c, X + 22, Y + 24 - f, 3, 10, "#ff8a3c");
    R(c, X + 12, Y + 8 - f, 10, 2, "#8f8c9c")
  },
  (c, X, Y, f, hurt) => {
    const a = hurt ? "#e4f5ea" : "#3f8a66", b = "#2a6349";
    R(c, X + 2, Y + 45, 44, 6, "rgba(15,20,25,.4)");
    R(c, X + 2, Y + 36, 44, 11, a);
    R(c, X + 2, Y + 43, 44, 4, b);
    R(c, X + 30, Y + 22, 12, 16, a);
    R(c, X + 12 + f * 2, Y + 16, 28, 10, a);
    R(c, X + 8 + f * 2, Y + 2, 14, 18, a);
    R(c, X + 2 + f * 2, Y + 8, 12, 9, a);
    R(c, X + 7 + f * 2, Y + 6, 4, 4, "#ffe08a");
    R(c, X + 8 + f * 2, Y + 7, 2, 3, "#2b1d14");
    R(c, X - 3 + f * 2, Y + 13, 6, 1, "#d8334a");
    for (let i = 0; i < 5; i++)
      R(c, X + 6 + i * 8, Y + 38, 4, 2, "#ffe08a");
    R(c, X + 18 + f * 2, Y - 2, 3, 5, b)
  },
  (c, X, Y, f, hurt) => {
    const a = hurt ? "#ffffff" : "#5a4f86", b = "#3b3360", y = Y - 2 - f * 2;
    R(c, X + 10, Y + 47, 28, 4, "rgba(15,20,25,.35)");
    R(c, X + 14, y + 2, 20, 6, a);
    R(c, X + 8, y + 6, 32, 26, a);
    R(c, X + 4, y + 18, 40, 14, a);
    for (let i = 0; i < 5; i++)
      R(c, X + 5 + i * 8, y + 32, 6, 6 + ((i + (f > .5)) % 2) * 6, b);
    R(c, X + 13, y + 10, 22, 14, "#17122e");
    R(c, X + 16, y + 14, 5, 4, "#7fe3f2");
    R(c, X + 27, y + 14, 5, 4, "#7fe3f2");
    R(c, X, y + 20, 5, 8, b);
    R(c, X + 43, y + 20, 5, 8, b)
  },
  (c, X, Y, f, hurt) => {
    const a = hurt ? "#ffe4e4" : "#a03a4e", b = "#702636";
    R(c, X + 4, Y + 45, 40, 6, "rgba(15,20,25,.4)");
    R(c, X + 8, Y + 12 - f, 32, 34 + f, a);
    R(c, X + 4, Y + 20 - f, 40, 24 + f, a);
    R(c, X + 4, Y + 40, 40, 6, b);
    R(c, X + 10, Y + 4 - f, 5, 9, "#e9dcc0");
    R(c, X + 33, Y + 4 - f, 5, 9, "#e9dcc0");
    R(c, X + 12, Y + 18 - f, 9, 8, "#fdf3cf");
    R(c, X + 27, Y + 18 - f, 9, 8, "#fdf3cf");
    R(c, X + 15, Y + 21 - f, 4, 4, "#2b1d14");
    R(c, X + 29, Y + 21 - f, 4, 4, "#2b1d14");
    R(c, X + 12, Y + 31, 24, 8, "#2b1016");
    for (let i = 0; i < 4; i++) {
      R(c, X + 13 + i * 6, Y + 31, 3, 3, "#fdf3cf");
      R(c, X + 15 + i * 6, Y + 36, 3, 3, "#fdf3cf")
    }
  }
];
/* a little sign over a busy hero's head */
const SIGN = {
  "making music"(c, X, Y, f) {
    R(c, X + 4, Y + 1 - f, 1, 6, "#fdf3cf");
    R(c, X + 4, Y + 1 - f, 4, 1, "#fdf3cf");
    R(c, X + 8, Y + 1 - f, 1, 5, "#fdf3cf");
    R(c, X + 2, Y + 6 - f, 3, 2, "#fdf3cf");
    R(c, X + 6, Y + 5 - f, 3, 2, "#fdf3cf");
    R(c, X + 12, Y - 2 + f * 2, 1, 5, "#f2c14e");
    R(c, X + 10, Y + 2 + f * 2, 3, 2, "#f2c14e")
  },
  gathering(c, X, Y, f) {
    R(c, X + 4, Y + 2 - f, 8, 6, "#b98a4a");
    R(c, X + 4, Y + 2 - f, 8, 1, "#8f6536");
    R(c, X + 5, Y - 1 - f, 6, 1, "#8f6536");
    R(c, X + 6, Y + 1 - f, 2, 2, "#d8334a");
    R(c, X + 9, Y + 1 - f, 2, 2, "#7bab4f")
  },
  hunting(c, X, Y, f) {
    for (let i = 0; i < 9; i++)
      R(c, X + 5 + (i < 5 ? i : 8 - i) * .8 | 0, Y - 1 + i, 1, 1, "#8f6536");
    R(c, X + 5, Y - 1, 1, 9, "#f7f1e1");
    R(c, X + 4 + f, Y + 3, 9, 1, "#d9a441");
    R(c, X + 12 + f, Y + 2, 2, 3, "#c9c6d6")
  },
  fishing(c, X, Y, f) {
    for (let i = 0; i < 8; i++)
      R(c, X + 8 + i, Y + 6 - i, 1, 1, "#8f6536");
    R(c, X + 16, Y - 1, 1, 10 + f * 2, "#f7f1e1");
    R(c, X + 15, Y + 9 + f * 2, 3, 2, "#d8483a")
  },
  "at the computer"(c, X, Y, f) {
    R(c, X + 3, Y, 7, 7, "#fdf3cf");
    R(c, X + 4, Y + 1, 5, 5, "#5fa3cc");
    R(c, X + 9, Y + 6, 2, 2, "#fdf3cf");
    R(c, X + 11, Y + 8, 2, 2, "#fdf3cf");
    R(c, X + 5 + f, Y + 2, 1, 2, "#fff")
  },
  cooking(c, X, Y, f) {
    R(c, X + 3, Y + 2, 10, 5, "#3a3f4a");
    R(c, X + 2, Y + 2, 12, 1, "#6d7482");
    R(c, X + 5 + f, Y - 2, 1, 3, "rgba(255,255,255,.7)");
    R(c, X + 9 - f, Y - 3, 1, 3, "rgba(255,255,255,.7)")
  },
  eating(c, X, Y, f) {
    R(c, X + 4, Y + 3, 8, 4, "#e9dcc0");
    R(c, X + 5, Y + 1 + f, 6, 2, "#b5482a")
  },
  reading(c, X, Y, f) {
    R(c, X + 1, Y + 1, 14, 7, "#8f3620");
    R(c, X + 2, Y, 6, 7, "#fdf3cf");
    R(c, X + 8, Y, 6, 7, "#f0e4c4");
    R(c, X + 3, Y + 2, 4, 1, "#9c8a68");
    R(c, X + 3, Y + 4, 3, 1, "#9c8a68");
    R(c, X + 9 + f, Y + 2, 3, 1, "#9c8a68");
    R(c, X + 9, Y + 4, 4, 1, "#9c8a68")
  },
  watching(c, X, Y, f) {
    R(c, X + 4, Y - 2, 8, 10, "#fdf3cf");
    R(c, X + 5, Y - 1, 6, 8, f ? "#5fa3cc" : "#3f7fa8");
    R(c, X + 7, Y + 1, 1, 5, "#fdf3cf");
    R(c, X + 8, Y + 2, 1, 3, "#fdf3cf");
    R(c, X + 9, Y + 3, 1, 1, "#fdf3cf")
  },
  sleeping(c, X, Y, f) {
    [[8, 3, 3], [11, -1, 4]].forEach(([a, b, k]) => {
      R(c, X + a, Y + b - f, k, 1, "#fdf3cf");
      R(c, X + a + k - 2, Y + b + 1 - f, 1, k - 2, "#fdf3cf");
      R(c, X + a, Y + b + k - 1 - f, k, 1, "#fdf3cf")
    })
  },
  fighting(c, X, Y, f) {
    for (let i = 0; i < 7; i++)
      R(c, X + 5 + i + f, Y + 6 - i, 2, 1, "#e6e9f0");
    R(c, X + 4 + f, Y + 5, 4, 1, "#d9a441");
    R(c, X + 3 + f, Y + 7, 2, 2, "#8f6536")
  },
  guarding(c, X, Y, f) {
    R(c, X + 4, Y - 1, 8, 6, "#8f6536");
    R(c, X + 5, Y + 5, 6, 2, "#8f6536");
    R(c, X + 7, Y + 7, 2, 1, "#8f6536");
    R(c, X + 7, Y - 1, 2, 8, f ? "#fff2b3" : "#d9a441");
    R(c, X + 4, Y + 2, 8, 1, "#d9a441")
  },
  sweeping(c, X, Y, f) {
    const x = X + (f ? 12 : 14);
    R(c, x, Y + 2, 1, 9, "#8f6536");
    R(c, x - 2, Y + 11, 5, 3, "#e3bd62");
    R(c, x - 2, Y + 13, 5, 1, "#c79a3f");
    R(c, X + (f ? 17 : 15), Y + 13, 1, 1, "rgba(230,225,210,.7)");
    R(c, X + 18, Y + (f ? 11 : 12), 1, 1, "rgba(230,225,210,.5)")
  },
  "at the market"(c, X, Y, f) {
    const w = f ? 6 : 4;
    R(c, X + 8 - w / 2, Y - 1, w, 7, "#d9a032");
    R(c, X + 8 - w / 2 + 1, Y, w - 2, 5, "#f9d56e");
    R(c, X + 7, Y + 1, 1, 3, "#a3741c")
  },
  inventing(c, X, Y, f) {
    R(c, X + 5, Y - 1, 6, 6, f ? "#fff2b3" : "#f2c14e");
    R(c, X + 4, Y, 8, 4, f ? "#fff2b3" : "#f2c14e");
    R(c, X + 6, Y + 5, 4, 1, "#c9a13c");
    R(c, X + 6, Y + 6, 4, 2, "#8b909c");
    if (f) {
      R(c, X + 1, Y + 1, 2, 1, "#fff2b3");
      R(c, X + 13, Y + 1, 2, 1, "#fff2b3");
      R(c, X + 7, Y - 4, 2, 2, "#fff2b3")
    }
  },
  mining(c, X, Y, f) {
    for (let i = 0; i < 7; i++)
      R(c, X + 5 + i, Y + 7 - i + f, 1, 1, "#8f6536");
    R(c, X + 6, Y - 1 + f, 8, 2, "#b3b8c2");
    R(c, X + 13, Y + 1 + f, 2, 4, "#b3b8c2");
    f && R(c, X + 3, Y + 3, 2, 2, "#fff2b3")
  },
  digging(c, X, Y, f) {
    R(c, X + 7, Y - 2 + f * 2, 2, 7, "#8f6536");
    R(c, X + 5, Y + 4 + f * 2, 6, 4, "#b3b8c2");
    R(c, X + 2, Y + 7, 3, 2, "#a87142");
    R(c, X + 12, Y + 7 - f, 3, 2, "#a87142")
  },
  crafting(c, X, Y, f) {
    R(c, X + 7, Y + 1 - f * 2, 2, 7, "#8f6536");
    R(c, X + 4, Y - 1 - f * 2, 8, 3, "#8b909c");
    R(c, X + 2, Y + 8, 12, 1, "#d9a86a")
  },
  building(c, X, Y, f) {
    SIGN["making camp"](c, X, Y, f);
    R(c, X + 1, Y + 8, 5, 2, "#c25a38");
    R(c, X + 7, Y + 8, 5, 2, "#c25a38");
    R(c, X + 13, Y + 8, 2, 2, "#c25a38")
  },
  "making camp"(c, X, Y, f) {
    R(c, X + 7, Y + 1 - f * 2, 2, 7, "#8f6536");
    R(c, X + 4, Y - 1 - f * 2, 8, 3, "#8b909c")
  }
};

/* ---- the farm in Barleydown: pens of 96 x 64 with a gate at the bottom, and who lives in them ---- */
LOOK.Odo = {
  hair: "#d9d4c8",
  skin: "#e2b48c",
  cloak: "#e9e2d0",
  dark: "#b9ae96",
  trim: "#7a5230"
};
const fence = (c, X, Y, a, d) => {
  const post = (x, y) => {
    R(c, X + x, Y + y - 9, 3, 11, a);
    R(c, X + x + 2, Y + y - 9, 1, 11, d)
  };
  for (const y of [8, 62]) {
    for (const k of [-6, -2])
      if (y < 9)
        R(c, X, Y + y + k, 96, 2, a);
      else {
        R(c, X, Y + y + k, 32, 2, a);
        R(c, X + 64, Y + y + k, 32, 2, a)
      }
  }
  for (const x of [0, 93]) {
    R(c, X + x + 1, Y + 2, 1, 60, d);
    for (let y = 8; y < 64; y += 18)
      post(x, y)
  }
  for (const x of [16, 32, 48, 64, 80])
    post(x, 8);
  for (const x of [14, 30, 63, 79])
    post(x, 62)
}, straw = (c, X, Y, x, y, w, h) => {
  R(c, X + x, Y + y, w, h, "#cdb36a");
  for (let i = 0; i < w * h / 14; i++)
    R(c, X + x + (rnd(i, x) * (w - 3) | 0), Y + y + (rnd(y, i) * (h - 1) | 0), 3, 1, i % 2 ? "#e6d08c" : "#a98f4c")
}, trough = (c, X, Y, x, y, w, k) => {
  R(c, X + x, Y + y, w, 7, "#6d4524");
  R(c, X + x + 1, Y + y + 1, w - 2, 3, k);
  R(c, X + x, Y + y + 5, w, 1, "#8f6536")
};
const PEN = {
  "hen coop"(c, X, Y) {
    R(c, X + 1, Y + 4, 94, 58, "#b7a262");
    straw(c, X, Y, 3, 10, 90, 50);
    fence(c, X, Y, "#c08a58", "#7a5230");
    R(c, X + 6, Y + 27, 34, 3, "rgba(20,30,25,.3)");
    R(c, X + 7, Y + 4, 32, 22, "#b5482a");
    for (let i = 0; i < 4; i++)
      R(c, X + 7, Y + 8 + i * 5, 32, 1, "#8f3620");
    for (let i = 0; i < 9; i++)
      R(c, X + 19 - i * 2, Y - 8 + i, 8 + i * 4, 1, i % 3 ? "#5d4a3c" : "#77604e");
    R(c, X + 7, Y + 24, 32, 2, "#fff6e2");
    R(c, X + 11, Y + 11, 8, 13, "#2b1d14");
    R(c, X + 10, Y + 10, 10, 1, "#fff6e2");
    for (let i = 0; i < 7; i++)
      R(c, X + 11 - i, Y + 24 + i, 8, 1, i % 2 ? "#c08a58" : "#8f6536");
    R(c, X + 24, Y + 9, 11, 7, "#ffe08a");
    R(c, X + 29, Y + 9, 1, 7, "#fff6e2");
    R(c, X + 24, Y + 12, 11, 1, "#fff6e2");
    for (let i = 0; i < 2; i++) {
      R(c, X + 44 + i * 13, Y + 11, 11, 9, "#8f6536");
      R(c, X + 45 + i * 13, Y + 13, 9, 6, "#2b1d14");
      R(c, X + 45 + i * 13, Y + 16, 9, 3, "#e6d08c");
      R(c, X + 44 + i * 13, Y + 10, 11, 1, "#c08a58")
    }
    trough(c, X, Y, 72, 14, 17, "#5fa3cc")
  },
  "bee hives"(c, X, Y) {
    R(c, X + 1, Y + 4, 94, 58, "#6fae58");
    for (let i = 0; i < 70; i++)
      R(c, X + 3 + (rnd(i, 9) * 89 | 0), Y + 10 + (rnd(9, i) * 48 | 0), 1, 3, i % 2 ? "#5a9a48" : "#86c46c");
    for (let i = 0; i < 26; i++) {
      const x = 4 + (rnd(i, 3) * 86 | 0), y = 36 + (rnd(3, i) * 22 | 0);
      if (x > 28 && x < 66 && y > 44)
        continue;
      R(c, X + x + 1, Y + y + 2, 1, 3, "#3f7f48");
      R(c, X + x, Y + y, 3, 3, ["#a98be0", "#f6e27a", "#f4a6c0", "#fff"][i % 4]);
      R(c, X + x + 1, Y + y + 1, 1, 1, "#d98a2b")
    }
    fence(c, X, Y, "#e9dcc0", "#b5a684");
    for (const x of [16, 56]) {
      R(c, X + x - 1, Y + 33, 26, 3, "rgba(20,30,25,.3)");
      R(c, X + x + 2, Y + 30, 3, 5, "#6d4524");
      R(c, X + x + 19, Y + 30, 3, 5, "#6d4524");
      R(c, X + x - 1, Y + 28, 26, 3, "#8f6536");
      [[4, 2, 16], [2, 6, 20], [0, 12, 24], [0, 20, 24]].forEach(([a, b, w], i) => {
        const h = i < 2 ? 6 : 8;
        R(c, X + x + a, Y + b, w, h, i % 2 ? "#d9a441" : "#e8bd5c");
        R(c, X + x + a, Y + b + h - 2, w, 1, "#b57a22")
      });
      R(c, X + x + 8, Y + 20, 8, 6, "#3b2614");
      R(c, X + x + 9, Y + 19, 6, 1, "#3b2614");
      R(c, X + x + 10, Y, 4, 2, "#b57a22")
    }
  },
  "goat shed"(c, X, Y) {
    R(c, X + 1, Y + 4, 94, 58, "#8f9f5c");
    for (let i = 0; i < 60; i++)
      R(c, X + 3 + (rnd(i, 5) * 88 | 0), Y + 10 + (rnd(5, i) * 48 | 0), 2, 1, i % 2 ? "#a2b26c" : "#7a8a4b");
    fence(c, X, Y, "#a87142", "#6d4524");
    R(c, X + 52, Y + 28, 40, 3, "rgba(20,30,25,.3)");
    R(c, X + 53, Y + 4, 38, 25, "#4a3524");
    straw(c, X, Y, 55, 20, 34, 9);
    R(c, X + 53, Y + 4, 3, 25, "#a0703f");
    R(c, X + 88, Y + 4, 3, 25, "#a0703f");
    R(c, X + 50, Y - 5, 44, 8, "#7d6a52");
    R(c, X + 50, Y + 3, 44, 2, "#5d4a3c");
    for (let i = 0; i < 6; i++)
      R(c, X + 53 + i * 7, Y - 5, 1, 8, "#5d4a3c");
    R(c, X + 59, Y + 7, 1, 12, "#6d4524");
    R(c, X + 82, Y + 7, 1, 12, "#6d4524");
    R(c, X + 59, Y + 12, 24, 1, "#6d4524");
    R(c, X + 8, Y + 25, 34, 3, "rgba(20,30,25,.3)");
    R(c, X + 8, Y + 16, 34, 10, "#8b909c");
    R(c, X + 8, Y + 16, 34, 2, "#b3b8c2");
    R(c, X + 14, Y + 8, 20, 9, "#9aa0ab");
    R(c, X + 14, Y + 8, 20, 2, "#c9ced6");
    R(c, X + 20, Y + 20, 1, 6, "#6c717d");
    R(c, X + 33, Y + 19, 1, 7, "#6c717d");
    trough(c, X, Y, 70, 40, 18, "#7bab4f")
  },
  "sheep fold"(c, X, Y) {
    R(c, X + 1, Y + 4, 94, 58, "#79b562");
    for (let i = 0; i < 80; i++)
      R(c, X + 4 + (rnd(i, 7) * 87 | 0), Y + 9 + (rnd(7, i) * 48 | 0), 1, 2, i % 2 ? "#5f9d4c" : "#93cc78");
    const wall = (x, y, w, h) => {
      R(c, X + x, Y + y, w, h, "#7d828e");
      for (let j = 0; j < h; j += 5)
        for (let i = (j / 5 % 2) * -4; i < w; i += 9) {
          const l = Math.max(0, i), r = Math.min(w, i + 8);
          if (r > l + 1)
            R(c, X + x + l, Y + y + j, r - l - 1, Math.min(4, h - j), rnd(x + i, y + j) > .5 ? "#a3a9b5" : "#8f95a1")
        }
      R(c, X + x, Y + y, w, 1, "#c4c9d2")
    };
    wall(0, -2, 96, 11);
    wall(0, 6, 5, 56);
    wall(91, 6, 5, 56);
    wall(0, 52, 33, 11);
    wall(63, 52, 33, 11);
    R(c, X + 60, Y + 22, 28, 3, "rgba(20,30,25,.3)");
    for (const x of [61, 85])
      R(c, X + x, Y + 9, 2, 15, "#6d4524");
    R(c, X + 61, Y + 18, 26, 2, "#8f6536");
    R(c, X + 63, Y + 8, 22, 10, "#d9b95a");
    for (let i = 0; i < 9; i++)
      R(c, X + 63 + (rnd(i, 2) * 19 | 0), Y + 8 + i, 4, 1, i % 2 ? "#f0d680" : "#b5953f");
    for (let i = 0; i < 6; i++)
      R(c, X + 63 + i * 4, Y + 9, 1, 10, "#8f6536");
    trough(c, X, Y, 12, 13, 20, "#5fa3cc")
  }
};
Object.entries(PEN).forEach(([k, f]) => THING[k] = f);
/* each animal is 16 wide and stands on Y+14; f: 0 or 1, the step or the bite; l: looks to the left */
const BEAST = {
  hens(c, X, Y, f, l, i, eat) {
    const [a, b] = [["#f7f1e1", "#d8cfb8"], ["#b5612f", "#8a4520"], ["#4a4552", "#2f2b38"]][i % 3],
              m = (x, w) => X + (l ? 15 - x - w : x), r = (x, y, w, h, k) => R(c, m(x, w), Y + y, w, h, k);
    r(4, 14, 8, 1, "rgba(20,30,25,.3)");
    r(6 + f, 12, 1, 2, "#e0a63a");
    r(9 - f, 12, 1, 2, "#e0a63a");
    r(4, 8, 7, 5, a);
    r(3, 6, 2, 4, b);
    r(5, 10, 4, 2, b);
    const y = eat && f ? 4 : 0;
    r(9 + (y ? 1 : 0), 4 + y, 3, 5, a);
    r(9 + (y ? 1 : 0), 3 + y, 3, 1, "#d8334a");
    r(12 + (y ? 1 : 0), 6 + y, 2, 1, "#f2a03d");
    r(11 + (y ? 1 : 0), 5 + y, 1, 1, "#1d1a16");
    r(12, 7 + y, 1, 2, "#d8334a")
  },
  goats(c, X, Y, f, l, i, eat) {
    const [a, b] = [["#f1ece0", "#c9bfa8"], ["#a4774a", "#76522f"]][i % 2], m = (x, w) => X + (l ? 17 - x - w : x),
              r = (x, y, w, h, k) => R(c, m(x, w), Y + y, w, h, k), y = eat && f ? 3 : 0;
    r(2, 14, 14, 1, "rgba(20,30,25,.3)");
    r(3 + f, 10, 2, 4, b);
    r(6 - f, 10, 1, 4, b);
    r(9 + f, 10, 1, 4, b);
    r(11 - f, 10, 2, 4, b);
    r(2, 5, 11, 6, a);
    r(2, 9, 11, 2, b);
    r(1, 3, 2, 3, a);
    r(11, 2 + y, 3, 5, a);
    r(12, 1 + y, 5, 4, a);
    r(16, 3 + y, 1, 2, b);
    r(14, 2 + y, 1, 1, "#1d1a16");
    r(11, -2 + y, 1, 3, "#7d7466");
    r(13, -2 + y, 1, 3, "#7d7466");
    r(10, -3 + y, 1, 2, "#7d7466");
    r(14, 5 + y, 1, 3, b);
    r(10, 3 + y, 2, 1, b)
  },
  sheep(c, X, Y, f, l, i, eat) {
    const m = (x, w) => X + (l ? 17 - x - w : x), r = (x, y, w, h, k) => R(c, m(x, w), Y + y, w, h, k),
          y = eat && f ? 4 : 0, k = i % 2 ? "#4a4038" : "#e2c7a4";
    r(1, 14, 15, 1, "rgba(20,30,25,.3)");
    r(4 + f, 11, 2, 3, k);
    r(10 - f, 11, 2, 3, k);
    r(1, 3, 13, 8, "#f4efe2");
    r(2, 2, 11, 10, "#f4efe2");
    for (const [a, b] of [[3, 4], [7, 3], [10, 6], [4, 8], [8, 9]])
      r(a, b, 2, 1, "#d3cab4");
    r(2, 10, 11, 1, "#d3cab4");
    r(12, 4 + y, 4, 5, k);
    r(12, 3 + y, 3, 2, "#fffaf0");
    r(14, 6 + y, 1, 1, "#1d1a16");
    r(11, 5 + y, 2, 1, k)
  },
  bees(c, X, Y, t) {
    for (let i = 0; i < 9; i++) {
      const h = i % 2 ? 68 : 28, a = t * (.5 + rnd(i, 1) * .7) + i * 2.1,
            x = X + h + Math.cos(a) * (9 + rnd(i, 2) * 17), y = Y + 26 + Math.sin(a * 1.7) * (5 + rnd(i, 3) * 14);
      R(c, x | 0, y | 0, 3, 2, "#f2c14e");
      R(c, (x | 0) + 1, y | 0, 1, 2, "#2b1d14");
      R(c, (x | 0) + (t * 14 + i | 0) % 2, (y | 0) - 1, 2, 1, "rgba(255,255,255,.75)")
    }
  }
};
const HERD = {
  hens: [3, 46, 34, .23],
  goats: [2, 48, 34, .17],
  sheep: [2, 46, 28, .11]
};  // how many, the ground they roam (wide, high), how fast
const PRODUCT = {
  eggs(c, X, Y) {
    R(c, X + 1, Y + 5, 12, 6, "#a87142");
    R(c, X + 1, Y + 5, 12, 1, "#c08a58");
    R(c, X + 1, Y + 8, 12, 1, "#8f5a2b");
    for (const a of [2, 6, 10])
      R(c, X + a, Y + 2, 3, 4, a === 6 ? "#e3bd95" : "#fff6e8")
  },
  honey(c, X, Y) {
    R(c, X + 3, Y + 3, 8, 8, "#e8a02c");
    R(c, X + 4, Y + 4, 2, 5, "#ffd36a");
    R(c, X + 2, Y + 1, 10, 2, "#f7f1e1");
    R(c, X + 5, Y + 6, 4, 3, "#fff6cf")
  },
  milk(c, X, Y) {
    R(c, X + 3, Y + 3, 8, 8, "#b3b8c2");
    R(c, X + 4, Y + 3, 2, 8, "#dfe4ea");
    R(c, X + 5, Y, 4, 3, "#8b909c");
    R(c, X + 4, Y, 6, 1, "#dfe4ea")
  },
  wool(c, X, Y) {
    R(c, X + 2, Y + 3, 10, 8, "#f4efe2");
    R(c, X + 1, Y + 5, 12, 4, "#f4efe2");
    R(c, X + 4, Y + 5, 5, 1, "#cfc5ad");
    R(c, X + 3, Y + 8, 6, 1, "#cfc5ad");
    R(c, X + 6, Y + 3, 1, 8, "#d8483a")
  }
};
/* what lives and waits in one pen. p comes from the server's farm state */
function penLife(c, p, X, Y, t) {
  const o = HERD[p.kind];
  if (!o)
    BEAST.bees(c, X, Y, t);
  else {
    const [n, w, h, v] = o, A = [];
    for (let i = 0; i < n; i++) {
      const a = t * v + i * 2.4 + X, b = t * v * .7 + i * 1.9, q = Math.sin(a * 3.1), go = q > -.2, g = go ? 0 : q + .2,
            x = 20 + w * (.5 + .5 * Math.sin(a + g)), y = 22 + (h - 14) * (.5 + .5 * Math.sin(b * 1.3 + g));
      A.push([x | 0, y | 0, go, Math.cos(a) < 0, i])
    }
    A.sort((a, b) => a[1] - b[1])
        .forEach(([x, y, go, l, i]) => BEAST[p.kind](c, X + x, Y + y, (t * (go ? 5 : 2) + i | 0) % 2, l, i, !go))
  }
  if (p.ready > 0)
    PRODUCT[p.item](c, X + (o ? 7 : 41), Y + (o ? 39 : 47));
  if (p.hungry) {
    const y = Y - 19 + ((t * 2 | 0) % 2);
    R(c, X + 41, y, 14, 11, "#fdf3cf");
    R(c, X + 46, y + 11, 4, 2, "#fdf3cf");
    if (p.kind === "bees") {
      R(c, X + 45, y + 3, 6, 5, "#8b909c");
      R(c, X + 50, y + 2, 2, 2, "#8b909c");
      R(c, X + 52, y, 1, 2, "#c4c9d2")
    } else {
      R(c, X + 44, y + 5, 8, 3, "#a87142");
      R(c, X + 45, y + 8, 6, 1, "#6d4524");
      R(c, X + 46, y + 3, 4, 2, "#d9b95a")
    }
  }
}
Object.assign(SIGN, {
  learning: SIGN.reading,
  "feeding the hens"(c, X, Y, f) {
    R(c, X + 3, Y, 8, 6, "#c9b073");
    R(c, X + 4, Y - 1, 6, 1, "#8f6536");
    for (let i = 0; i < 4; i++)
      R(c, X + 11 + i % 2 * 2, Y + 2 + i * 2 + f, 1, 1, "#f2d680")
  },
  "looking into the hives"(c, X, Y, f) {
    R(c, X + 3, Y + 2, 6, 6, "#8b909c");
    R(c, X + 9, Y + 1, 3, 2, "#6c717d");
    for (const [a, b] of [[12, -1], [14, -4], [11, -6]])
      R(c, X + a + f, Y + b, 3, 2, "rgba(235,235,235,.75)")
  },
  "milking the goats"(c, X, Y, f) {
    R(c, X + 4, Y + 1, 8, 7, "#b3b8c2");
    R(c, X + 4, Y + 1, 8, 1, "#fff");
    R(c, X + 5, Y - 2 + f, 1, 3, "#fff");
    R(c, X + 10, Y - 1 - f + 1, 1, 3, "#fff")
  },
  "combing the sheep"(c, X, Y, f) {
    R(c, X + 3 + f, Y, 9, 3, "#8f6536");
    for (let i = 0; i < 4; i++)
      R(c, X + 4 + f + i * 2, Y + 3, 1, 3, "#c9ced6");
    R(c, X + 5, Y + 7, 6, 2, "#f4efe2")
  }
});

/* ---- what is left lying in the land, and what grows once it is gone ---- */
const LITTER = {
  "apple core"(c, X, Y) {
    R(c, X + 6, Y + 6, 5, 1, "#d8483a");
    R(c, X + 7, Y + 7, 3, 3, "#f4e8c4");
    R(c, X + 6, Y + 10, 5, 1, "#d8483a");
    R(c, X + 8, Y + 4, 1, 2, "#6d4524")
  },
  "fish bones"(c, X, Y) {
    R(c, X + 3, Y + 8, 9, 1, "#f1ede0");
    for (const a of [5, 7, 9])
      R(c, X + a, Y + 6, 1, 5, "#f1ede0");
    R(c, X + 12, Y + 7, 3, 3, "#f1ede0");
    R(c, X + 13, Y + 8, 1, 1, "#3a3f4a");
    R(c, X + 2, Y + 6, 1, 5, "#f1ede0")
  },
  "leaf wrapper"(c, X, Y) {
    R(c, X + 4, Y + 7, 8, 4, "#a8b25a");
    R(c, X + 6, Y + 5, 5, 3, "#c3cc74");
    R(c, X + 4, Y + 9, 8, 1, "#7f8a3c");
    R(c, X + 11, Y + 6, 2, 2, "#7f8a3c")
  },
  "wood shavings"(c, X, Y) {
    for (const [a, b, w] of [[3, 8, 4], [8, 6, 4], [7, 10, 5], [11, 9, 3]]) {
      R(c, X + a, Y + b, w, 1, "#e3bd82");
      R(c, X + a + w - 1, Y + b + 1, 1, 1, "#b98a4a")
    }
  },
  "frayed rope"(c, X, Y) {
    R(c, X + 4, Y + 6, 7, 1, "#d9c48c");
    R(c, X + 3, Y + 7, 1, 3, "#d9c48c");
    R(c, X + 4, Y + 10, 7, 1, "#b89d5c");
    R(c, X + 11, Y + 7, 1, 3, "#b89d5c");
    R(c, X + 12, Y + 10, 3, 1, "#d9c48c");
    R(c, X + 14, Y + 11, 1, 2, "#d9c48c")
  },
  "broken bottle"(c, X, Y) {
    R(c, X + 4, Y + 7, 6, 4, "#5fb48e");
    R(c, X + 4, Y + 7, 6, 1, "#a9dccb");
    R(c, X + 10, Y + 8, 3, 2, "#5fb48e");
    R(c, X + 3, Y + 11, 2, 1, "#a9dccb");
    R(c, X + 8, Y + 12, 2, 1, "#a9dccb")
  },
  "bent tin"(c, X, Y) {
    R(c, X + 5, Y + 6, 6, 6, "#a3a9b5");
    R(c, X + 5, Y + 6, 6, 1, "#e2e6ec");
    R(c, X + 5, Y + 8, 6, 2, "#b5482a");
    R(c, X + 10, Y + 4, 3, 2, "#c9ced6")
  }
};
function oldCamp(c, tx, ty, X, Y) {
  for (const [a, b] of [[2, 9], [6, 12], [11, 11], [12, 7], [4, 6]])
    R(c, X + a, Y + b, 3, 3, "#7c818d");
  R(c, X + 5, Y + 8, 7, 4, "#4a4744");
  R(c, X + 6, Y + 8, 3, 1, "#8f8a84");
  R(c, X + 8, Y + 10, 4, 1, "#2b2523");
  R(c, tx + 3, ty + 13, 26, 3, "rgba(15,25,20,.3)");
  for (let i = 0; i < 9; i++)
    R(c, tx + 13 - i, ty + 5 + i, 6 + i * 2, 1, i % 3 === 2 ? "#7d7358" : "#94896b");
  R(c, tx + 13, ty + 3, 1, 4, "#6d4524");
  R(c, tx + 18, ty + 4, 8, 1, "#6d4524");
  R(c, tx + 3, ty + 13, 9, 2, "#7d7358");
  R(c, tx + 22, ty + 12, 7, 3, "#94896b")
}
function sprout(c, X, Y) {
  for (const [a, b, k] of [[3, 9, "#f6e27a"], [8, 6, "#f4a6c0"], [11, 11, "#fff"]]) {
    R(c, X + a + 1, Y + b + 2, 1, 3, "#4f9a4a");
    R(c, X + a, Y + b, 3, 3, k);
    R(c, X + a + 1, Y + b + 1, 1, 1, "#d98a2b")
  }
  R(c, X + 5, Y + 12, 1, 3, "#5fae62");
  R(c, X + 14, Y + 7, 1, 3, "#5fae62")
}
SIGN.tidying = (c, X, Y, f) => {
  R(c, X + 4, Y + f, 8, 8, "#c9b073");
  R(c, X + 5, Y - 1 + f, 6, 1, "#8f6536");
  R(c, X + 6, Y + 3 + f, 4, 1, "#5f8a3c");
  R(c, X + 7, Y + 2 + f, 2, 3, "#5f8a3c")
};
SIGN["opening a trail"] = (c, X, Y, f) => {
  R(c, X + 7, Y - 1 + f, 2, 12, "#8f6536");
  R(c, X + 4, Y - 1 + f, 8, 3, "#c3cbd8");
  R(c, X + 3, Y + f, 2, 4, "#eef2f8")
};

/* ---- a document quest: an elixir in the library, a circle of runes, one rune for each piece ---- */
const ELIX = {
  x: 556,
  y: 262,
  rx: 38,
  ry: 46
},
      BREW = 5, CROSS = 1.2;
const RUNE = [
  "010111010101010", "111001111100111", "101010111010101", "110011010110011", "010101111101010", "111010010010111",
  "100110101110100", "011110010011110"
];
function rune(c, x, y, n, z, k) {
  const q = RUNE[n % RUNE.length];
  for (let j = 0; j < 5; j++)
    for (let i = 0; i < 3; i++)
      if (q[j * 3 + i] === "1")
        R(c, x + i * z, y + j * z, z, z, k)
}
function cauldron(c, x, y, t, hot) {
  R(c, x - 12, y + 12, 24, 3, "rgba(20,16,30,.4)");
  R(c, x - 9, y + 8, 3, 5, "#23222e");
  R(c, x + 6, y + 8, 3, 5, "#23222e");
  if (hot) {
    const f = (t * 8 | 0) % 3;
    R(c, x - 5, y + 11, 10, 3, "#e8642c");
    R(c, x - 3 + f, y + 9, 3, 4, "#f9c74f");
    R(c, x + 2 - f, y + 10, 3, 3, "#e8642c")
  }
  R(c, x - 10, y - 5, 20, 15, "#23222e");
  R(c, x - 12, y - 2, 24, 9, "#23222e");
  R(c, x - 8, y, 2, 6, "#4a4860");
  R(c, x - 12, y - 8, 24, 4, "#57556a");
  R(c, x - 12, y - 8, 24, 1, "#77748c");
  if (!hot)
    return R(c, x - 10, y - 7, 20, 2, "#15141d");
  R(c, x - 10, y - 7, 20, 2, "#b79cff");
  for (let i = 0; i < 3; i++) {
    const q = (t * 1.3 + i / 3) % 1;
    R(c, x - 8 + i * 7, y - 8 - (q * 5 | 0), q < .7 ? 3 : 1, q < .7 ? 3 : 1, "#e6dbff")
  }
}
/* sc: what stage the scene is in; who: where the heroes stand on this screen, in pixels */
function elixir(c, t, sc, who) {
  const {x, y, rx, ry} = ELIX, k = sc.k, a = sc.a || 0, n = sc.items.length, two = n > 20,
                   half = two ? Math.ceil(n / 2) : n, z = two ? 1 : 2, w = 3 * z,
                   h = 5 * z;  // a long document: two rings
  if (k !== "ready") {
    const shown = k === "brew" ? Math.ceil(n * Math.min(1, a / (BREW * .8))) : n;
    for (let i = 0; i < shown; i++) {
      const inner = i >= half, g = -Math.PI / 2 + (inner ? (i - half) / (n - half) : i / half) * Math.PI * 2,
            px = Math.round(x + Math.cos(g) * (inner ? rx - 12 : rx) - w / 2),
            py = Math.round(y + Math.sin(g) * (inner ? ry - 14 : ry) - h / 2), q = sc.items[i];
      const ink = k !== "work" ? "#d9c8ff" :
          q.status === "done"  ? (q.sure ? "#ffffff" : "#c9b27a") :
          q.status === "doing" ? ((t * 3 | 0) % 2 ? "#d9c8ff" : "#8d7fc0") :
                                 "#55536a";
      R(c, px - z, py - z, w + 2 * z, h + 2 * z, "#1d1c28");
      rune(c, px, py, i, z, ink)
    }
  }
  cauldron(c, x, y, t, k !== "ready");
  if (k === "ready")
    return;
  for (let i = 0, m = k === "work" ? 14 : 36; i < m; i++) {
    const q = (t * .55 + rnd(i, 7)) % 1, s = i % 3 ? 2 : 3;
    c.globalAlpha = 1 - q;
    R(c, x + (rnd(i, 1) - .5) * 24 + Math.sin(t * 3 + i) * 3 | 0, y - 10 - q * (k === "work" ? 30 : 52) | 0, s, s,
      ["#b79cff", "#7fe0d0", "#fff2b3"][i % 3])
  }
  c.globalAlpha = 1;
  if (k === "work")
    return;
  who.forEach(([hx, hy], j) => {
    for (let i = 0; i < 9; i++) {
      const u = (t * .9 + i / 9) % 1;
      R(c, hx + (x - hx) * u | 0, hy + (y - 12 - hy) * u - Math.sin(u * Math.PI) * 34 | 0, 3, 3,
        j ? "#c9d0ff" : "#ffd0b0")
    }
  });
  if (k === "cross") {
    const p = (a - BREW) / CROSS;
    c.globalAlpha = Math.max(0, 1 - p * p);
    for (let i = 0; i < 56; i++) {
      const r = p * 520 * (.15 + rnd(i, 9) * .85), g = i * .52 + p * 7;
      R(c, x + Math.cos(g) * r | 0, y + Math.sin(g) * r * .7 | 0, 4, 4, i % 2 ? "#ffffff" : "#b79cff")
    }
    c.globalAlpha = 1
  }
}
/* colour coming back: it spills out of the cauldron. u runs from 0 to 1 */
function colourBack(c, u) {
  const {x, y} = ELIX;
  cauldron(c, x, y, 0, false);
  c.globalAlpha = 1 - u;
  for (let i = 0; i < 40; i++) {
    const g = i * .63, r = 14 + u * 130 * (.3 + rnd(i, 4) * .7);
    R(c, x + Math.cos(g) * r | 0, y + Math.sin(g) * r * .8 - u * 24 | 0, 4, 4,
      ["#f08a5d", "#f2c14e", "#7bd389", "#6fd0e8", "#9fa8f0"][i % 5])
  }
  c.globalAlpha = 1
}

/* ---- what a boss leaves of a building: cracks and fallen stones, then soot and a hole, then a heap of rubble ---- */
THING.cracks = (c, X, Y, w, h, v) => {
  const n = v.n, k = v.level;
  if (v.body)  // a building narrower than its plot: where its walls are
    [X, w] = [X + v.body[0], v.body[1]];
  for (let i = 0; i < 2 + k; i++) {
    let x = X + 4 + rnd(n, i, 6) * (w - 8) | 0;
    const y = Y + 2 + rnd(n, i, 7) * h * .3 | 0, len = 7 + rnd(n, i, 8) * h * .45 | 0;
    for (let j = 0; j < len; j++) {
      R(c, x, y + j, 1, 1, "#1f1512");
      j % 5 === 3 && R(c, x + 1, y + j, 2, 1, "#1f1512");
      if (rnd(n, i * 31 + j, 9) < .45)
        x += rnd(n, i * 31 + j, 10) < .5 ? -1 : 1
    }
  }
  for (let i = 0; i < 2 + k * 2; i++)
    R(c, X + 1 + rnd(n, i, 11) * (w - 5) | 0, Y + h - 2 + rnd(n, i, 12) * 4 | 0, 3, 2, i % 2 ? "#7b7672" : "#8d8782");
  if (k > 1) {
    for (let i = 0; i < 4; i++) {
      const x = X + 2 + rnd(n, i, 13) * (w - 10) | 0, y = Y + 1 + rnd(n, i, 14) * (h - 12) | 0;
      R(c, x, y, 6, 5, "rgba(20,14,12,.4)");
      R(c, x + 1, y - 1, 4, 7, "rgba(20,14,12,.28)")
    }
    R(c, X + w / 2 - 4 | 0, Y + h * .3 | 0, 8, 6, "#1c1412");
    R(c, X + w / 2 - 2 | 0, Y + h * .3 - 2 | 0, 5, 2, "#1c1412")
  }
};
THING.rubble = (c, X, Y, w, h, n) => {
  R(c, X + 1, Y + h - 3, w - 2, 5, "rgba(15,35,25,.35)");
  [[2, 15, 5], [w - 8, 10, 6]].forEach(([a, up, wd]) => {  // what is left of two walls
    R(c, X + a, Y + h - up - 1, wd, up, "#6f6a66");
    R(c, X + a, Y + h - up - 1, wd, 2, "#96908a");
    R(c, X + a + 1, Y + h - up + 4, 1, 5, "#1f1512")
  });
  for (let i = 0; i < 3; i++) {  // broken beams
    const x = X + 5 + rnd(n, i, 4) * (w - 18) | 0, y = Y + h - 7 - rnd(n, i, 5) * h * .25 | 0;
    for (let j = 0; j < 9; j++)
      R(c, x + j, y + (i % 2 ? j >> 1 : -(j >> 1)), 2, 2, j % 4 ? "#5b3d26" : "#74513a")
  }
  for (let i = 0; i < Math.round(w * h / 34); i++) {  // the heap, highest in the middle
    const a = rnd(n, i, 1), s = 3 + (rnd(n, i, 3) * 4 | 0), x = X + 3 + a * (w - 9) | 0,
          y = Y + h - 3 - rnd(n, i, 2) * (1 - Math.abs(a - .5) * 1.7) * h * .45 | 0;
    R(c, x, y, s, s - 1, ["#7b7672", "#8d8782", "#5f5a57", "#96705a"][i % 4]);
    R(c, x, y, s, 1, "#aaa49e")
  }
};
