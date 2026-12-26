"use strict";
/* The look of the Ancient era. A set of its own: art.js and era1.js stay as they are. Used only in areas opened
   in that era. Needs art.js, era1.js (pen, disc2) and pieces.js before it. */
const CLAY = {
  wall: "#d2a870",
  lit: "#e6c492",
  side: "#b0854f",
  line: "#bb9058",
  dark: "#4a2f1b",
  pot: "#c9713c",
  potdark: "#a5542a",
  stone: "#d8cdb4",
  stonelit: "#f7f1e1",
  stoneside: "#b3a486",
  blue: "#3f6fa8"
};
/* a building of pieces.js, drawn once and kept; X, Y is the corner of its plot */
const KEPT2 = {}, piece2 = (c, k, X, Y, from, id) => {
  const [x, y, w, ks, d] = (from || PIECES2)[k];
  k = (id || "") + k;
  R(c, X + x + 3, Y + 46, w - 2, 3, "rgba(20,30,25,.3)");
  if (!KEPT2[k]) {
    const v = KEPT2[k] = document.createElement("canvas");
    v.width = w;
    v.height = d.length / w;
    const g = v.getContext("2d");
    for (let i = 0; i < d.length; i++)
      if (d[i] !== ".")
        R(g, i % w, i / w | 0, 1, 1, ks[parseInt(d[i], 36)])
  }
  c.drawImage(KEPT2[k], X + x, Y + y)
};
Object.assign(THING, {
  /* plots of 4 x 3 tiles. The buildings are the low-poly model's, in dots (pieces.js); what changes, and what it
     got wrong, is drawn over them here */
  brickhouse(c, X, Y) { piece2(c, "brickhouse", X, Y) },
  pottery(c, X, Y) {
    piece2(c, "pottery", X, Y);
    const q = pen(c, X - 4, Y - 16);
    q(7, 36, 27, 2, "#6d4a34");
    for (const [a, b, k] of [[9, 8, CLAY.pot], [18, 6, "#d9a86a"], [26, 8, "#b5633a"]]) {
      q(a, 36 - b, 6, b, k);
      q(a + 4, 36 - b, 2, b, "rgba(60,25,10,.25)");
      q(a + 1, 34 - b, 4, 2, k);
      q(a, 38 - b, 6, 1, "#f0e4c4")
    }
    q(10, 54, 16, 4, "#8b909c");
    q(10, 54, 16, 1, "#b9bec8");
    q(22, 55, 4, 3, "#747986");
    q(14, 58, 8, 6, "#6c717d");
    q(19, 58, 3, 6, "#565b67");
    q(14, 47, 8, 7, CLAY.pot);
    q(14, 47, 2, 6, "#dc8a5a");
    q(19, 47, 3, 7, CLAY.potdark);
    q(16, 45, 4, 3, CLAY.potdark)
  },
  /* v.tablets: the findings kept so far; the shelves behind the columns fill, twenty-four in all */
  tablethouse(c, X, Y, w, h, v) {
    piece2(c, "tablethouse", X, Y);
    const q = pen(c, X - 4, Y - 16), n = v && v.tablets != null ? v.tablets : 0;
    let at = 0;
    for (let r = 0; r < 3; r++)
      for (const [a, m] of [[14, 2], [30, 4], [51, 2]])
        for (let i = 0; i < m; i++, at++)
          if (at < n) {
            const x = a + i * (m === 4 ? 3.4 : 4), k = [CLAY.pot, "#d9a86a", "#b5633a"][(at + r) % 3];
            q(x, 28 + r * 9, 3, 5, k);
            q(x + 2, 28 + r * 9, 1, 5, "rgba(60,25,10,.3)");
            q(x, 30 + r * 9, 2, 1, "#6d3a20")
          }
  },
  heraldstone(c, X, Y) {
    piece2(c, "heraldstone", X, Y);
    const q = pen(c, X - 4, Y - 16);
    q(18, 34, 2, 25, "#7a5230");
    q(19, 34, 1, 25, "#5b3a22");
    q(16, 33, 14, 1, "#7a5230")
  },
  /* 8 x 5 tiles, raised in twelve parts: five piers, four arches, two lengths of channel, then the water */
  aqueduct(c, X, Y, w, h, v) {
    const n = v && v.stones != null ? v.stones : 12;
    for (let i = 0; i < n; i++)
      aquaPart(c, X, Y, i)
  },
  brazier(c, X, Y) {
    R(c, X + 1, Y + 14, 14, 2, "rgba(20,30,25,.35)");
    R(c, X + 3, Y + 12, 10, 3, CLAY.stone);
    R(c, X + 6, Y + 9, 4, 4, CLAY.stoneside);
    R(c, X + 2, Y + 6, 12, 4, "#a8743a");
    R(c, X + 2, Y + 6, 12, 1, "#e0b060");
    R(c, X + 4, Y + 5, 8, 2, "#3b2614")
  },
  gatepillar(c, X, Y) {
    R(c, X + 2, Y + 13, 13, 2, "rgba(20,30,25,.35)");
    R(c, X + 2, Y + 11, 12, 3, CLAY.stone);
    R(c, X + 4, Y - 9, 8, 20, CLAY.stonelit);
    R(c, X + 10, Y - 9, 2, 20, CLAY.stoneside);
    R(c, X + 2, Y - 12, 12, 3, "#ece2ca");
    R(c, X + 2, Y - 10, 12, 1, CLAY.stoneside);
    R(c, X + 6, Y - 6, 3, 3, CLAY.blue);
    R(c, X + 6, Y - 1, 3, 1, CLAY.blue);
    R(c, X + 6, Y + 2, 3, 1, CLAY.blue);
    R(c, X + 6, Y + 5, 3, 1, CLAY.blue)
  },
  oillamp(c, X, Y) {
    R(c, X + 5, Y + 14, 7, 2, "rgba(20,30,25,.3)");
    R(c, X + 7, Y + 3, 2, 12, "#8a6a34");
    R(c, X + 4, Y + 13, 8, 2, "#8a6a34");
    R(c, X + 4, Y, 8, 4, "#b98a3c");
    R(c, X + 4, Y, 8, 1, "#e6bd6a");
    R(c, X + 11, Y - 1, 3, 2, "#b98a3c")
  },
  /* the ways of the settlement: trodden earth with pale slabs. v = tiles */
  slabs(c, X, Y, w, h, v) {
    v.forEach(([x, y]) => {
      const a = x * T, b = y * T;
      R(c, a, b, T, T, "rgba(196,164,108,.55)");
      for (const [i, j] of [[0, 0], [1, 0], [0, 1], [1, 1]])
        if (rnd(x * 2 + i, y * 2 + j, 21) > .22) {
          const X0 = a + 1 + i * 8, Y0 = b + 1 + j * 8;
          R(c, X0, Y0, 6, 6, rnd(x + i, y + j, 22) > .5 ? "#d3c49f" : "#c9b88f");
          R(c, X0, Y0 + 5, 6, 1, "#a08c64");
          R(c, X0, Y0, 6, 1, "#e6dabb")
        }
    })
  }
});
/* one part of the aqueduct, whole */
const PIER = [2, 31, 60, 89, 116];
function aquaPart(c, X, Y, i) {
  const q = pen(c, X, Y);
  if (i < 5) {
    const x = PIER[i];
    q(x - 2, 75, 15, 4, "rgba(20,30,25,.3)");
    q(x, 38, 10, 38, CLAY.stone);
    q(x, 38, 2, 38, CLAY.stonelit);
    q(x + 7, 38, 3, 38, CLAY.stoneside);
    for (let j = 0; j < 5; j++)
      q(x + 1 + (j % 2) * 3, 43 + j * 7, 5, 1, CLAY.stoneside);
    q(x - 1, 72, 12, 5, "#c9bb9b");
    q(x - 1, 72, 12, 1, CLAY.stonelit);
    q(x - 1, 36, 12, 3, "#ece2ca");
    return
  }
  if (i < 9) {
    const a = PIER[i - 5] + 10, b = PIER[i - 4], r = (b - a) / 2;
    for (let j = 0; j < 14; j++) {
      const o = j < 3 ? 0 : Math.sqrt(Math.max(0, r * r - Math.max(0, r - (j - 3)) ** 2)) | 0, m = (a + b) / 2;
      q(a, 22 + j, m - o - a, 1, CLAY.stone);
      q(m + o, 22 + j, b - m - o, 1, CLAY.stone);
      if (o) {
        q(m - o - 1, 22 + j, 1, 1, CLAY.stonelit);
        q(m + o, 22 + j, 2, 1, CLAY.stoneside)
      }
    }
    q(a - 10, 22, 10, 14, CLAY.stone);
    q(a - 10, 28, 8, 1, CLAY.stoneside);
    if (i === 8) {
      q(b, 22, 10, 14, CLAY.stone);
      q(b + 7, 22, 3, 14, CLAY.stoneside)
    }
    q((a + b) / 2 - 2, 22, 4, 4, CLAY.stonelit);
    return
  }
  if (i < 11) {
    const x = i === 9 ? 0 : 64;
    q(x, 12, 64, 10, "#ece2ca");
    q(x, 12, 64, 2, CLAY.stonelit);
    q(x, 20, 64, 2, CLAY.stoneside);
    for (let k = 0; k < 5; k++)
      q(x + 6 + k * 13, 15, 1, 5, CLAY.stoneside);
    return
  }
  q(2, 13, 124, 3, "#4fa0cc");
  q(2, 13, 124, 1, "#a5dcf0");
  q(124, 13, 5, 56, "#4fa0cc");
  q(126, 13, 1, 56, "#c9ecfa");
  disc2(c, X + 122, Y + 73, 12, 6, CLAY.stone);
  disc2(c, X + 122, Y + 72, 9, 4, "#4fa0cc");
  q(118, 70, 8, 1, "#c9ecfa")
}
/* part number i on its way up: hauled from below behind a wooden frame. p from 0 to 1 */
function hoist(c, X, Y, i, p) {
  const q = pen(c, X, Y);
  if (i === 11) {
    c.save();
    c.beginPath();
    c.rect(X, Y, 128 * Math.min(1, p * 1.4) + 2 | 0, 24 + Math.max(0, p - .7) / .3 * 60 | 0);
    c.clip();
    aquaPart(c, X, Y, i);
    c.restore();
    return
  }
  const [x, y, w, h] = i < 5 ? [PIER[i] - 1, 36, 12, 41] :
      i < 9                  ? [PIER[i - 5], 22, PIER[i - 4] - PIER[i - 5] + 10, 15] :
                               [i === 9 ? 0 : 64, 12, 64, 10],
                  up = h * p | 0;
  c.save();
  c.beginPath();
  c.rect(X + x - 2, Y + y + h - up, w + 5, up + 4);
  c.clip();
  aquaPart(c, X, Y, i);
  c.restore();
  for (const a of [x - 4, x + w + 2])
    q(a, y - 6, 2, 82 - y, "#c9a86a");
  q(x - 6, y - 6, w + 10, 2, "#c9a86a");
  q(x + w / 2, y - 4, 1, Math.max(1, h - up), "#e6cba0");
  if (p < 1)
    q(x + w / 2 - 4, y + h - up - 5, 8, 5, CLAY.stonelit)
}
/* broad light and dark patches in the grass, tufts, and a warm light over all: goes over the finished ground of an area, before the buildings.
   ground tiles only: a function that says whether a tile may be touched is handed in. Fits every biome; snow and sand stay plain */
function meadow2(c, ox, oy, may, biome) {
  const green = !["snow", "coast", "desert"].includes(biome);
  if (green)
    for (let y = 0; y < PH; y += 4)
      for (let x = 0; x < PW; x += 4) {
        if (!may(x / T | 0, y / T | 0))
          continue;
        const wx = x + ox * T, wy = y + oy * T,
              m = Math.sin(wx * .021 + 1) + Math.sin(wy * .034 + wx * .008) + Math.sin((wx - wy) * .015 + 2) +
            (rnd(wx, wy, 9) - .5) * .5;
        if (m > .7)
          R(c, x, y, 4, 4, "rgba(226,232,130,.13)");
        else if (m < -.7)
          R(c, x, y, 4, 4, "rgba(10,50,50,.13)")
      }
  if (green)
    for (let i = 0; i < 150; i++) {
      const x = rnd(i + ox, oy + 1, 8) * (PW - 8) | 0, y = 4 + rnd(i + oy, ox + 2, 8) * (PH - 10) | 0;
      if (!may(x / T | 0, y / T | 0) || !may((x + 5) / T | 0, (y + 3) / T | 0))
        continue;
      R(c, x, y, 1, 3, "#8cc768");
      R(c, x + 2, y - 1, 1, 4, "#3f7a3a");
      R(c, x + 4, y + 1, 1, 2, "#8cc768")
    };
  if (biome !== "snow")
    R(c, 0, 0, PW, PH, "rgba(226,186,90,.10)")
}
/* a linen tunic over the clothes, their own colour kept at the shoulder; drawn after the hero */
function tunic(c, n, X, Y, dir) {
  X |= 0;
  Y |= 0;
  const q = pen(c, X, Y);
  q(4, 8, 8, 6, "#f4ecd8");
  q(4, 13, 8, 1, "#d9cdb0");
  q(n === "Fern" ? 4 : 9, 8, 3, 5, LOOK[n].cloak);
  q(4, 11, 8, 1, "#d9a441");
  if (dir === "up")
    q(5, 8, 6, 3, LOOK[n].cloak)
}
/* signs over their heads. brick, pot and tablet also show what is being made */
const CRAFT_SIGN2 = {
  brick(c, X, Y, f) {
    R(c, X + 2, Y + 3, 5, 4, CLAY.wall);
    R(c, X + 8, Y + 3, 5, 4, CLAY.lit);
    R(c, X + 2, Y + 6, 11, 1, CLAY.side);
    R(c, X + 5, Y - 2 + f, 5, 4, CLAY.wall);
    R(c, X + 5, Y - 2 + f, 5, 1, CLAY.lit)
  },
  pot(c, X, Y, f) {
    R(c, X + 4, Y, 7, 6, CLAY.pot);
    R(c, X + 5, Y - 2, 5, 2, CLAY.potdark);
    R(c, X + 4 + f * 3, Y + 2, 3, 1, "#f0e4c4");
    R(c, X + 2, Y + 6, 11, 2, "#8b909c");
    R(c, X + 3 + f * 6, Y + 7, 2, 1, "#d3dbe4")
  },
  tablet(c, X, Y, f) {
    R(c, X + 3, Y - 1, 8, 9, "#d9a86a");
    R(c, X + 3, Y + 7, 8, 1, "#a5742f");
    for (let i = 0; i < 2 + f; i++)
      R(c, X + 4, Y + 1 + i * 2, 5 - i % 2, 1, "#6d3a20");
    R(c, X + 10 + f, Y + 1 - f, 1, 5, "#7a5230")
  },
  arch(c, X, Y, f) {
    R(c, X + 2, Y + 1, 3, 8, CLAY.stone);
    R(c, X + 10, Y + 1, 3, 8, CLAY.stone);
    R(c, X + 2, Y - 1, 11, 3, CLAY.stone);
    R(c, X + 6, Y - 2 - f, 3, 3, CLAY.stonelit)
  }
};
const SIGN2 = {
  sweeping(c, X, Y, f) {
    const x = X + (f ? 12 : 14);
    R(c, x, Y, 1, 10, "#8a6a34");
    R(c, x - 2, Y + 9, 5, 2, "#b5482a");
    R(c, x - 3, Y + 11, 7, 3, "#e0c070");
    for (let i = 0; i < 3; i++)
      R(c, x - 3 + i * 3, Y + 14, 1, 1, "#c79a3f");
    R(c, X + (f ? 19 : 17), Y + 13, 1, 1, "rgba(230,225,210,.7)")
  },
  heralding(c, X, Y, f) {
    R(c, X + 2, Y + 3, 7, 2, "#d9a441");
    R(c, X + 9, Y + 1, 3, 6, "#f2c14e");
    R(c, X + 1, Y + 3, 1, 2, "#a3741c");
    for (let i = 0; i < 2 + f; i++)
      R(c, X + 13 + i * 2, Y + 3 - i, 1, 2 + i * 2, "#fdf3cf")
  }
};
ERA_SIGN[2] = {
  ...SIGN2,
  "at the tablet house": (c, X, Y, f) => CRAFT_SIGN2.tablet(c, X, Y, f)
};
/* an outage is a minotaur here, in one of four hides. 48 x 52 like the others */
const MINOTAUR = [["#8a5a3a", "#5e3a24"], ["#6e5148", "#48332d"], ["#a3754a", "#74502f"], ["#5d5a66", "#3d3a46"]].map(
    ([a0, b]) => (c, X, Y, f, hurt) => {
      const a = hurt ? "#f3e6d6" : a0, q = pen(c, X, Y);
      q(6, 47, 36, 5, "rgba(15,20,25,.4)");
      q(14, 36, 8, 13, b);
      q(27, 36, 8, 13, b);
      q(13, 47, 10, 3, "#2b1d14");
      q(26, 47, 10, 3, "#2b1d14");
      q(13, 30 - f, 23, 9, "#b5482a");
      q(13, 30 - f, 23, 2, "#d9a441");
      q(22, 32 - f, 5, 9, "#8f3620");
      q(10, 16 - f, 29, 15, a);
      q(14, 20 - f, 9, 4, b);
      q(26, 20 - f, 9, 4, b);
      q(24, 24 - f, 1, 6, b);
      q(5, 17 - f, 7, 16, a);
      q(5, 31 - f, 7, 5, b);
      q(37, 17 - f, 7, 14, a);
      q(38, 29 - f, 6, 5, b);
      q(41, 4 - f, 2, 40, "#7a5230");
      q(35, 4 - f, 6, 11, "#c9cdd6");
      q(43, 4 - f, 5, 11, "#c9cdd6");
      q(35, 4 - f, 1, 11, "#fff");
      q(47, 4 - f, 1, 11, "#8b909c");
      q(16, 5 - f, 17, 13, a);
      q(19, 12 - f, 11, 8, b);
      q(21, 15 - f, 2, 2, "#2b1d14");
      q(26, 15 - f, 2, 2, "#2b1d14");
      q(23, 18 - f, 3, 2, "#f2c14e");
      q(19, 8 - f, 3, 3, "#ffe08a");
      q(27, 8 - f, 3, 3, "#ffe08a");
      q(20, 9 - f, 1, 2, "#2b1d14");
      q(28, 9 - f, 1, 2, "#2b1d14");
      q(10, 3 - f, 7, 3, "#f0e4c4");
      q(8, -2 - f, 3, 6, "#f0e4c4");
      q(32, 3 - f, 5, 3, "#f0e4c4");
      q(36, -2 - f, 3, 6, "#f0e4c4");
      q(18, 3 - f, 13, 3, b)
    });
/* what belongs on the ground of an area of the era: like settled() of Prehistory, with this era's things. The
   great work of the state is still called circle and stones */
function settled2(e, ox, oy, built) {
  const L = [], [hx, hy] = [e.hearth[0] - ox, e.hearth[1] - oy], W = new Map(),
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
    L.push(["slabs", 0, -1, 0, 0, [...W.values()]]);
    L.push(["brazier", hx, hy, 1, 1, 0])
  }
  L.push(["gatepillar", e.gate[0] - ox, e.gate[1] - oy, 1, 1, 0]);
  e.torches.forEach(([x, y]) => L.push(["oillamp", x - ox, y - oy, 1, 1, 0]));
  if (e.stones && !built.some(b => b.kind === "aqueduct"))
    L.push(["aqueduct", e.circle[0] - ox, e.circle[1] - oy, 8, 5, {stones: e.stones}]);
  return L
}
/* the game looks a sign up by what is being done or made */
Object.assign(CRAFT_SIGN, {
  "mud bricks"(c, X, Y, f) { CRAFT_SIGN2.brick(c, X, Y, f) },
  "moulding mud bricks"(c, X, Y, f) { CRAFT_SIGN2.brick(c, X, Y, f) },
  pots(c, X, Y, f) { CRAFT_SIGN2.pot(c, X, Y, f) },
  "throwing pots"(c, X, Y, f) { CRAFT_SIGN2.pot(c, X, Y, f) },
  "writing on clay"(c, X, Y, f) { CRAFT_SIGN2.tablet(c, X, Y, f) },
  "building arches"(c, X, Y, f) { CRAFT_SIGN2.arch(c, X, Y, f) }
});
/* backend work the way of the Ancient world: the herald's square. The seats and steps mean the same as in the
   news studio; the pictures and words are the reel's own */
const DESKS2 = {
  script: [[196, 206], [440, 206]],
  wait: [[196, 206], [344, 212]],
  pictures: [[440, 206], [372, 120]],
  voice: [[196, 206], [378, 210]],
  captions: [[196, 206], [388, 210]],
  edit: [[508, 196], [566, 196]],
  done: [[196, 252], [330, 252]],
  static: [[196, 206], [344, 212]]
};
const FACE2 = {
  script: ["down", "left"],
  wait: ["right", "left"],
  pictures: ["up", "up"],
  voice: ["down", "left"],
  captions: ["right", "left"],
  edit: ["down", "down"],
  done: ["down", "down"],
  static: ["right", "left"]
};
let SQUARE2 = null;  // what never moves is drawn once
function square2() {
  const v = document.createElement("canvas");
  v.width = PW;
  v.height = PH;
  const c = v.getContext("2d"), q = (x, y, w, h, f) => R(c, x | 0, y | 0, w | 0, h | 0, f);
  /* late afternoon: sky, hills, the aqueduct far away */
  ["#86b7cf", "#98c1cf", "#adcac8", "#c5d2bb", "#dcd6aa", "#ecd49a", "#f3cd8c"].forEach(
      (k, i) => q(0, i * 28, PW, 28, k));
  disc2(c, 584, 150, 17, 17, "#fff0b8");
  disc2(c, 584, 150, 13, 13, "#fff8da");
  for (let x = 0; x < PW; x += 4) {
    const a = Math.sin(x * .013) * 10 + Math.sin(x * .031 + 2) * 5;
    q(x, 176 - a, 4, 40 + a, "#b9a878");
    const b = Math.sin(x * .02 + 4) * 7;
    q(x, 194 - b, 4, 24 + b, "#9c9a62")
  }
  for (let i = 0; i < 5; i++) {
    q(544 + i * 20, 166, 3, 22, "#d9c59a");
    q(536 + i * 20, 160, 20, 6, "#e4d2a8")
  }
  /* the temple wall, where the tiles go */
  q(112, 0, 416, 196, "#e2cfa2");
  q(112, 0, 416, 8, "#c9b27e");
  for (let j = 0; j < 8; j++)
    for (let i = 0; i < 11; i++)
      rnd(i, j, 41) > .35 && q(118 + i * 39 + (j % 2) * 14, 16 + j * 22, 22, 1, "#d3bd8a");
  for (let i = 0; i < 26; i++)
    q(112 + i * 16, 4, 8, 4, i % 2 ? CLAY.blue : "#b5482a");
  q(112, 128, 416, 6, "#b5482a");
  q(112, 134, 416, 2, "#d9a441");
  q(112, 196, 416, 8, "#cdb98c");
  q(104, 204, 432, 10, "#ece2ca");
  q(104, 212, 432, 3, "#b3a486");
  for (const x of [92, 516]) {
    q(x - 5, 0, 42, 10, "#ece2ca");
    q(x - 5, 8, 42, 3, CLAY.stoneside);
    q(x, 10, 32, 192, CLAY.stonelit);
    q(x + 24, 10, 8, 192, "#cfc3a6");
    for (const a of [6, 13, 20])
      q(x + a, 12, 1, 188, "#ddd2b6");
    q(x - 5, 202, 42, 12, "#ece2ca");
    q(x - 5, 211, 42, 3, CLAY.stoneside)
  }
  /* the square: big slabs, wider towards the front */
  q(0, 214, PW, PH - 214, "#d8c294");
  for (let j = 0, y = 214; y < PH; j++) {
    const h = 12 + j * 5;
    q(0, y, PW, 1, "#b79f6e");
    q(0, y + 1, PW, 1, "#e8d6ae");
    for (let i = -1; i < 14; i++) {
      const w = 46 + j * 7, x = i * w + (j % 2) * w / 2;
      q(x, y, 1, h, "#b79f6e");
      if (rnd(i, j, 43) > .6)
        q(x + 3, y + 3, w - 6, h - 5, "rgba(190,160,100,.22)")
    }
    y += h
  }
  /* the herald stone, and the block to speak from */
  q(26, 250, 86, 6, "rgba(70,50,20,.3)");
  q(24, 238, 84, 14, CLAY.stone);
  q(24, 238, 84, 3, CLAY.stonelit);
  q(24, 249, 84, 3, CLAY.stoneside);
  q(38, 64, 56, 174, "#d8c094");
  q(38, 64, 7, 174, "#ecd9b2");
  q(86, 64, 8, 174, "#b39a6c");
  q(44, 54, 44, 10, "#d8c094");
  q(50, 48, 32, 6, "#d8c094");
  disc2(c, 66, 80, 9, 9, "#d9a441");
  for (let j = 0; j < 15; j++)
    for (let i = 0; i < 4; i++)
      rnd(i, j, 2) > .15 && q(50 + i * 9, 98 + j * 9, 6, 4, "#8a6c40");
  q(174, 262, 94, 5, "rgba(70,50,20,.3)");
  q(178, 250, 86, 14, CLAY.stone);
  q(178, 250, 86, 3, CLAY.stonelit);
  q(178, 261, 86, 3, CLAY.stoneside);
  for (const [x, y, k] of [[596, 196, CLAY.pot], [612, 204, "#d9a86a"]]) {
    q(x, y, 16, 24, k);
    q(x + 12, y, 4, 24, "rgba(60,25,10,.25)");
    q(x + 3, y - 5, 10, 5, CLAY.potdark);
    q(x, y + 7, 16, 2, "#f0e4c4")
  }
  return v
}
function studio2(c, n, who, pics, t, now) {
  const k = n.step, q = (x, y, w, h, f) => R(c, x | 0, y | 0, w | 0, h | 0, f), beat = t * 3 | 0, lit = k !== "static",
        hot = k === "wait" || k === "pictures";
  c.drawImage(SQUARE2 = SQUARE2 || square2(), 0, 0);
  /* the tiles, one for each picture that is really there; for the others only the bed of plaster is ready */
  const of = Math.max(n.of, n.shots.length) || 5, step = Math.min(58, Math.floor(366 / of)), w = step - 12,
        h = Math.round(w * 1.75), x0 = 137 + (366 - step * of >> 1);
  for (let i = 0; i < of; i++) {
    const x = x0 + i * step + 4, p = pics[i];
    if (i < n.shots.length) {
      q(x - 4, 17, w + 8, h + 9, "rgba(90,60,25,.35)");
      q(x - 4, 15, w + 8, h + 8, CLAY.pot);
      q(x - 4, 15, w + 8, 1, "#e29a6a");
      q(x - 3, 16, w + 6, h + 6, "#8f4526");
      if (p && p.complete && p.naturalWidth) {
        c.drawImage(p, x - 1, 18, w + 2, h + 2);
        c.fillStyle = "rgba(214,150,80,.14)";
        c.fillRect(x - 1, 18, w + 2, h + 2)
      } else
        q(x - 1, 18, w + 2, h + 2, "#d9a86a")
    } else {
      q(x - 2, 17, w + 4, h + 4, "#eee0bd");
      q(x - 2, 17, w + 4, 1, "#b79f6e");
      q(x - 2, 17, 1, h + 4, "#b79f6e")
    }
  }
  /* the ledge the painter stands on */
  q(356, 168, 84, 46, "#b98f55");
  q(356, 168, 84, 4, "#d9b276");
  for (const x of [362, 428])
    q(x, 172, 5, 42, "#7a5230");
  q(362, 190, 71, 4, "#7a5230");
  for (const [a, f] of [[418, "#b5482a"], [427, CLAY.blue]]) {
    q(a, 161, 8, 7, CLAY.pot);
    q(a + 1, 160, 6, 2, f)
  }
  const at = DESKS2[k],
        sprite =
            (name, r) => {
              const [X, Y] = at[r], hop = k === "done" && t ? -Math.abs(Math.sin(t * 5 + r)) * 7 : 0, d = FACE2[k][r];
              c.save();
              c.translate(X, Y + hop | 0);
              c.scale(3, 3);
              hero(c, name, 0, 0, d, k === "edit" && beat % 2, k === "done" ? "hold" : "", who[name]);
              tunic(c, name, 0, 0, d);
              c.restore()
            },
        names = Object.keys(who), R0 = x => x === n.anchor ? 0 : 1, all = () => names.forEach(x => sprite(x, R0(x))),
        has = r => names.some(x => R0(x) === r);
  /* the kiln where the tiles are fired */
  q(272, 262, 66, 5, "rgba(70,50,20,.3)");
  for (let j = 0; j < 44; j++) {
    const a = 31 * Math.sqrt(1 - ((j - 43) / 44) ** 2) | 0;
    q(304 - a, 220 + j, a * 2, 1, "#a55f43");
    q(304 + a - 7, 220 + j, 7, 1, "#874833");
    q(304 - a, 220 + j, 3, 1, "#bd7756")
  }
  q(294, 210, 20, 12, "#8a4b34");
  q(298, 206, 12, 5, "#6d3826");
  q(290, 240, 28, 24, "#3b2018");
  q(294, 237, 20, 3, "#3b2018");
  if (lit) {
    const H = hot ? 18 : 8;
    for (let i = 0; i < 4; i++) {
      const u = H * (.6 + .4 * rnd(i, beat));
      q(292 + i * 6, 263 - u, 6, u, "#e8642c");
      q(293 + i * 6, 263 - u * .6, 4, u * .6, "#f9c74f")
    }
    if (hot)
      for (let i = 0; i < 5; i++) {
        const a = (t * .22 + i / 5) % 1;
        q(300 + Math.sin(a * 6 + i) * 5, 204 - a * 54, 4 + a * 7, 4 + a * 7, `rgba(240,236,226,${.5 * (1 - a)})`)
      }
  } else {
    for (let i = 0; i < 4; i++)
      q(292 + i * 6, 259 + i % 2, 6, 4, "#6c625c");
    q(306, 222, 2, 16, "#3b2018");
    q(302, 232, 5, 2, "#3b2018")
  }
  if (k !== "done")
    all();
  /* what each of them holds */
  const signs = (x, y, cols, rows, f, p = 9) => {
    for (let j = 0; j < rows; j++)
      for (let i = 0; i < cols; i++)
        if (rnd(i, j, 47) > .14) {
          q(x + i * p, y + j * p, 5, 2, f);
          q(x + i * p + (i + j) % 3 * 2, y + j * p, 2, 5, f)
        }
  };
  if (k === "script" && has(0)) {
    q(196, 240, 46, 27, "#d9a86a");
    q(196, 240, 46, 2, "#ecc794");
    q(196, 264, 46, 3, "#a5742f");
    signs(201, 245, 1 + beat % 4, 2, "#7a4a24");
    q(203 + beat % 4 * 9, 230 - beat % 2 * 2, 2, 16, "#7a5230");
    q(203 + beat % 4 * 9, 244 - beat % 2 * 2, 2, 3, "#f0e4c4")
  }
  if (k === "script" && has(1)) {
    q(432, 240, 26, 22, "#8f6a3e");
    q(429, 237, 32, 5, "#a98250");
    disc2(c, 445, 238, 11, 4, "#c9864a");
    q(438 + beat % 2 * 5, 231, 8, 6, "#d9a86a")
  }
  if (k === "wait" && has(1)) {
    q(340, 240, 3, 20, "#7a5230");
    q(326, 257 + beat % 2, 18, 3, "#7a5230")
  }
  if (k === "pictures" && has(1)) {
    q(388 + beat % 2 * 5, 96, 3, 32, "#7a5230");
    q(387 + beat % 2 * 5, 91, 5, 7, beat % 4 < 2 ? "#b5482a" : CLAY.blue)
  }
  if (k === "pictures" && has(0)) {
    q(446, 238, 36, 26, CLAY.pot);
    q(448, 240, 32, 22, "#eee0bd");
    q(446, 238, 36, 1, "#e29a6a")
  }
  const scroll = (x, y, w, h) => {
    q(x, y, w, h, "#f3e6c4");
    q(x, y, 3, h, "#d9c48c");
    q(x + w - 3, y, 3, h, "#d9c48c");
    for (const b of [y - 5, y + h - 1]) {
      q(x - 5, b, w + 10, 6, "#b98a3c");
      q(x - 5, b, w + 10, 2, "#e0b86a");
      q(x - 8, b + 1, 3, 4, "#7a5230");
      q(x + w + 5, b + 1, 3, 4, "#7a5230")
    }
  };
  if (k === "voice") {
    if (has(1)) {
      scroll(352, 224, 34, 46);
      const m = beat % 5;
      for (let i = 0; i < 5; i++)
        q(357, 230 + i * 8, i === m ? 24 : 20 - i % 2 * 4, 2, i === m ? "#b5482a" : "#9c8a68")
    }
    if (has(0) && t) {
      c.strokeStyle = "rgba(255,250,225,.9)";
      c.lineWidth = 3;
      for (let i = 0; i < 3; i++) {
        const r = (t * .8 + i / 3) % 1;
        c.globalAlpha = 1 - r;
        c.beginPath();
        c.arc(226, 230, 18 + r * 34, -.75, .6);
        c.stroke()
      }
      c.globalAlpha = 1
    }
  }
  if (k === "captions" && has(1)) {
    q(346, 226, 54, 46, "rgba(70,50,20,.25)");
    q(344, 222, 54, 46, "#d9a86a");
    q(344, 222, 54, 3, "#ecc794");
    q(344, 265, 54, 3, "#a5742f");
    signs(350, 229, 4, 3, "#6d3a20", 12)
  }
  /* the stone table where the tablets are laid in order */
  q(498, 274, 130, 4, "rgba(70,50,20,.3)");
  q(494, 238, 138, 12, "#ece2ca");
  q(494, 238, 138, 3, CLAY.stonelit);
  q(494, 248, 138, 3, CLAY.stoneside);
  for (const x of [504, 602]) {
    q(x, 251, 20, 24, CLAY.stone);
    q(x + 15, 251, 5, 24, CLAY.stoneside)
  }
  for (let i = 0; i < 7; i++) {
    const up = k === "edit" && i === beat % 7 ? 5 : 0;
    q(502 + i * 18, 226 - up, 13, 13, [CLAY.pot, "#d9a86a", "#b5633a"][i % 3]);
    q(504 + i * 18, 229 - up, 8, 2, "#6d3a20");
    q(504 + i * 18, 233 - up, 5, 2, "#6d3a20")
  }
  if (k === "static") {
    q(438, 269, 46, 3, "rgba(70,50,20,.3)");
    q(438, 252, 22, 18, CLAY.pot);
    q(440, 254, 18, 14, "#eee0bd");
    q(456, 250, 4, 10, "#d8c294");
    q(464, 258, 18, 12, CLAY.pot);
    q(466, 260, 14, 8, "#eee0bd");
    q(464, 256, 5, 5, "#d8c294")
  }
  if (k === "done")
    all();
  /* the reel's own words, on a scroll */
  const s = !n.split && page(n, now);
  if (s) {
    q(96, 324, 448, 54, "rgba(70,50,20,.25)");
    q(100, 326, 440, 50, "#f3e6c4");
    q(100, 326, 440, 2, "#fff6dc");
    q(100, 373, 440, 3, "#d9c48c");
    for (const x of [90, 538]) {
      q(x, 320, 12, 62, "#b98a3c");
      q(x, 320, 4, 62, "#e0b86a");
      q(x + 2, 316, 8, 5, "#7a5230");
      q(x + 2, 381, 8, 3, "#7a5230")
    }
    c.fillStyle = "#5b2c16";
    c.font = "bold 13px ui-monospace,Menlo,monospace";
    c.textAlign = "center";
    s[0].forEach((x, i) => c.fillText(x.slice(0, 53), 320, (s[0].length > 1 ? 347 : 356) + i * 17))
  }
  if (n.flash) {
    c.fillStyle = `rgba(255,240,190,${n.flash * .7})`;
    c.fillRect(112, 0, 416, 214)
  }
}
