"use strict";
/* The look of the Middle Ages. A set of its own: art.js, era1.js and era2.js stay as they are. Used only in areas
   opened in that era. Needs art.js, era1.js (pen, disc2) and era2.js (meadow2) before it.
   New in the picture with this era: things cast shadows, all the same way; road and water have soft edges; smoke. */
const OAK = {
  plaster: "#e9dcc0",
  plasterlit: "#f6eeda",
  plasterside: "#c9bb9a",
  beam: "#5b3d28",
  beamlit: "#7a5538",
  thatch: "#c9a24e",
  thatchlit: "#e2c173",
  thatchside: "#a07a34",
  stone: "#a39d92",
  stonelit: "#c4beb2",
  stoneside: "#7b766d",
  slate: "#5a5f6b",
  slatelit: "#767c8a",
  tile: "#a5512f",
  tilelit: "#c56c43",
  iron: "#3b3f4a",
  ironlit: "#6c7280",
  glow: "#f08a2c",
  red: "#b3322c",
  gold: "#e0b040",
  water: "#4a8fb8",
  waterlit: "#a9d6ea",
  shade: "rgba(20,28,44,.24)"
};
/* the shadow a standing thing casts: on the ground to its right and a little down. x, w: where it stands on the
   ground line; h: how tall it is. Drawn before the thing itself */
function cast3(c, X, Y, x, w, h) {
  const base = 46;
  const l = Math.min(14, 4 + h * .22) | 0;
  c.fillStyle = OAK.shade;
  c.beginPath();
  c.moveTo(X + x + 2, Y + base + 3);
  c.lineTo(X + x + w + l, Y + base + 3);
  c.lineTo(X + x + w + l, Y + base - h * .45 | 0);
  c.lineTo(X + x + w, Y + base - h * .6 | 0);
  c.lineTo(X + x + w, Y + base);
  c.lineTo(X + x + 2, Y + base);
  c.fill()
}
/* a roof that narrows towards its ridge, row by row: from y0 down to y1, x0..x1 at the eaves, in by `in` at the top */
function roof3(q, x0, x1, y0, y1, inn, k, lit, side) {
  const n = y1 - y0;
  for (let j = 0; j < n; j++) {
    const a = inn * (1 - j / (n - 1)) | 0, w = x1 - x0 - 2 * a, s = Math.max(2, w * .28 | 0);
    q(x0 + a, y0 + j, w, 1, k);
    q(x0 + a + w - s, y0 + j, s, 1, side);
    j % 4 === 0 && q(x0 + a, y0 + j, w - s, 1, lit)
  }
}
Object.assign(THING, {
  /* plots of 4 x 3 tiles, drawn by hand in flat faces: a lit front, a darker side, a roof in two tones */
  timberhouse(c, X, Y) {
    const q = pen(c, X, Y);
    cast3(c, X, Y, 4, 56, 44);
    q(52, -16, 7, 22, OAK.stone);
    q(57, -16, 2, 22, OAK.stoneside);
    q(51, -18, 9, 3, OAK.stonelit);
    q(5, 14, 54, 32, OAK.plaster);
    q(5, 14, 3, 32, OAK.plasterlit);
    q(50, 14, 9, 32, OAK.plasterside);
    for (const x of [5, 21, 39, 56])
      q(x, 14, 3, 32, OAK.beam);
    for (const y of [14, 29, 44])
      q(5, y, 54, 2, OAK.beam);
    for (let i = 0; i < 13; i++) {
      q(8 + i, 16 + i, 2, 1, OAK.beam);
      q(54 - i, 16 + i, 2, 1, OAK.beam)
    }
    q(5, 14, 54, 1, OAK.beamlit);
    q(26, 31, 11, 15, "#6b4429");
    q(26, 31, 11, 1, OAK.beam);
    q(34, 31, 3, 15, "#523320");
    q(28, 38, 1, 2, OAK.gold);
    q(42, 19, 10, 8, "#2f3b4c");
    q(42, 19, 10, 1, OAK.beam);
    q(46, 19, 1, 8, OAK.beam);
    q(42, 23, 10, 1, OAK.beam);
    q(43, 20, 2, 2, "#f6d77a");
    roof3(q, 1, 63, -12, 15, 12, OAK.thatch, OAK.thatchlit, OAK.thatchside);
    q(1, 14, 62, 2, OAK.thatchside);
    for (let i = 0; i < 15; i++)
      q(3 + i * 4, 15, 2, 2, OAK.thatch)
  },
  /* an open front with the hearth glowing inside, an anvil before it; the smoke of its chimney is drawn live */
  smithy(c, X, Y) {
    const q = pen(c, X, Y);
    cast3(c, X, Y, 4, 56, 40);
    q(9, -17, 9, 20, OAK.stone);
    q(15, -17, 3, 20, OAK.stoneside);
    q(8, -19, 11, 3, OAK.stonelit);
    q(5, 12, 54, 34, OAK.stone);
    q(5, 12, 3, 34, OAK.stonelit);
    q(50, 12, 9, 34, OAK.stoneside);
    for (let j = 0; j < 5; j++)
      for (let i = 0; i < 6; i++)
        rnd(i, j, 61) > .35 && q(9 + i * 8 + (j % 2) * 4, 16 + j * 6, 5, 1, OAK.stoneside);
    q(12, 22, 30, 24, "#241e1c");
    q(10, 20, 34, 3, OAK.beam);
    q(10, 20, 34, 1, OAK.beamlit);
    q(10, 22, 3, 24, OAK.beam);
    q(41, 22, 3, 24, OAK.beam);
    q(16, 34, 12, 12, "#4a3f3a");
    q(16, 34, 12, 2, "#6a5c54");
    q(18, 30, 8, 5, OAK.glow);
    q(20, 31, 4, 3, "#f9d56a");
    q(30, 26, 1, 12, OAK.ironlit);
    q(34, 27, 1, 10, OAK.ironlit);
    q(29, 25, 3, 2, OAK.iron);
    q(46, 38, 9, 8, "#7a5538");
    q(52, 38, 3, 8, OAK.beam);
    q(44, 33, 13, 4, OAK.iron);
    q(44, 33, 13, 1, OAK.ironlit);
    q(47, 37, 7, 2, OAK.iron);
    q(47, 31, 8, 2, OAK.glow);
    q(47, 31, 4, 1, "#f9d56a");
    roof3(q, 1, 63, -6, 13, 9, OAK.slate, OAK.slatelit, "#454a55");
    q(1, 12, 62, 2, "#454a55")
  },
  /* v.tablets: the findings kept so far; the shelf behind the great window fills with books, twenty-four in all */
  scriptorium(c, X, Y, w, h, v) {
    const q = pen(c, X, Y), n = v && v.tablets != null ? v.tablets : 0;
    cast3(c, X, Y, 4, 56, 46);
    q(5, 8, 54, 38, "#d2c9b6");
    q(5, 8, 3, 38, "#ece5d6");
    q(50, 8, 9, 38, "#a9a08c");
    for (let j = 0; j < 6; j++)
      for (let i = 0; i < 6; i++)
        rnd(i, j, 63) > .4 && q(9 + i * 8 + (j % 2) * 4, 12 + j * 6, 5, 1, "#b8af9b");
    for (const x of [5, 47]) {
      q(x, 22, 4, 24, "#bdb49f");
      q(x, 22, 4, 2, "#ece5d6")
    }
    /* the great window: a pointed arch, shelves and books behind it */
    for (let j = 0; j < 8; j++) {
      const a = 8 - Math.sqrt(64 - (8 - j) ** 2) | 0;
      q(12 + a, 14 + j, 24 - 2 * a, 1, "#33261c")
    }
    q(12, 22, 24, 20, "#33261c");
    for (let r = 0; r < 3; r++) {
      q(12, 27 + r * 7, 24, 1, "#7a5538");
      for (let i = 0; i < 8; i++)
        if (r * 8 + i < n) {
          const k = [OAK.red, "#2f5d8a", "#3f7a4a", "#8a6a2c"][(i + r * 3) % 4], t = 4 + (i + r) % 2;
          q(13 + i * 2.8, 27 + r * 7 - t, 2, t, k);
          q(13 + i * 2.8, 25 + r * 7 - t + 2, 2, 1, OAK.gold)
        }
    }
    q(23, 14, 2, 28, "#8f8672");
    q(12, 42, 24, 2, "#ece5d6");
    q(40, 30, 8, 16, "#5b3d28");
    q(40, 30, 8, 1, "#33261c");
    q(45, 30, 3, 16, "#46301f");
    q(41, 37, 1, 2, OAK.gold);
    q(51, 16, 5, 9, "#33261c");
    q(52, 21, 1, 3, "#f4ead0");
    q(52, 19, 1, 2, "#f9c74f");
    roof3(q, 1, 63, -14, 9, 14, OAK.tile, OAK.tilelit, "#7e3b22");
    q(1, 8, 62, 2, "#7e3b22");
    q(30, -19, 2, 6, OAK.iron);
    q(28, -17, 6, 1, OAK.iron)
  },
  /* a stone foot, a timber shaft and an open belfry under a pointed roof; the bell itself is drawn live, so it can swing */
  belltower(c, X, Y) {
    const q = pen(c, X, Y);
    cast3(c, X, Y, 16, 32, 86);
    q(16, 20, 32, 26, OAK.stone);
    q(16, 20, 3, 26, OAK.stonelit);
    q(40, 20, 8, 26, OAK.stoneside);
    for (let j = 0; j < 4; j++)
      for (let i = 0; i < 4; i++)
        rnd(i, j, 65) > .3 && q(20 + i * 7 + (j % 2) * 3, 24 + j * 6, 5, 1, OAK.stoneside);
    q(27, 32, 10, 14, "#33261c");
    q(28, 30, 8, 2, "#33261c");
    q(28, 34, 8, 12, "#6b4429");
    q(34, 34, 2, 12, "#523320");
    q(19, -10, 26, 30, OAK.plaster);
    q(19, -10, 2, 30, OAK.plasterlit);
    q(39, -10, 6, 30, OAK.plasterside);
    for (const x of [19, 31, 43])
      q(x, -10, 2, 30, OAK.beam);
    for (const y of [-10, 4, 18])
      q(19, y, 26, 2, OAK.beam);
    for (let i = 0; i < 10; i++) {
      q(21 + i, -8 + i, 2, 1, OAK.beam);
      q(41 - i, 6 + i, 2, 1, OAK.beam)
    }
    q(17, -28, 30, 18, "#241e1c");
    for (const x of [17, 31, 45])
      q(x, -28, 2, 18, OAK.beam);
    q(17, -12, 30, 3, OAK.beam);
    q(17, -12, 30, 1, OAK.beamlit);
    q(17, -29, 30, 2, OAK.beam);
    roof3(q, 13, 51, -48, -28, 17, OAK.slate, OAK.slatelit, "#454a55");
    q(31, -54, 2, 7, OAK.iron);
    q(33, -54, 5, 3, OAK.red)
  },
  /* 8 x 5 tiles, raised in twelve parts over a mill pond that is there from the first part on */
  toweredbridge(c, X, Y, w, h, v) {
    const n = v && v.stones != null ? v.stones : 12;
    pond3(c, X, Y);
    for (let i = 0; i < n; i++)
      bridgePart(c, X, Y, i)
  },
  /* the fire of the settlement burns in an iron basket on a stone foot */
  firebasket(c, X, Y) {
    R(c, X + 1, Y + 14, 16, 2, OAK.shade);
    R(c, X + 3, Y + 12, 10, 3, OAK.stone);
    R(c, X + 3, Y + 12, 10, 1, OAK.stonelit);
    R(c, X + 7, Y + 8, 2, 4, OAK.iron);
    R(c, X + 2, Y + 3, 12, 6, OAK.iron);
    R(c, X + 2, Y + 3, 12, 1, OAK.ironlit);
    for (const a of [4, 7, 10])
      R(c, X + a, Y + 4, 2, 4, "#7a2c12");
    R(c, X + 4, Y + 2, 8, 2, "#3b2614")
  },
  gatearch(c, X, Y) {
    R(c, X + 2, Y + 13, 16, 2, OAK.shade);
    R(c, X + 2, Y + 11, 12, 3, OAK.stoneside);
    R(c, X + 3, Y - 10, 10, 22, OAK.stone);
    R(c, X + 3, Y - 10, 2, 22, OAK.stonelit);
    R(c, X + 10, Y - 10, 3, 22, OAK.stoneside);
    R(c, X + 4, Y - 13, 8, 3, OAK.stone);
    R(c, X + 6, Y - 15, 4, 2, OAK.stonelit);
    R(c, X + 6, Y - 6, 4, 8, "#33261c");
    R(c, X + 7, Y - 8, 2, 2, "#33261c");
    R(c, X + 7, Y - 5, 2, 1, OAK.gold);
    R(c, X + 3, Y + 4, 10, 1, OAK.iron)
  },
  ironlantern(c, X, Y) {
    R(c, X + 5, Y + 14, 9, 2, OAK.shade);
    R(c, X + 7, Y + 5, 2, 10, OAK.iron);
    R(c, X + 5, Y + 13, 6, 2, OAK.iron);
    R(c, X + 4, Y - 2, 8, 7, OAK.iron);
    R(c, X + 5, Y - 1, 6, 5, "#f6d77a");
    R(c, X + 7, Y - 1, 1, 5, OAK.iron);
    R(c, X + 5, Y - 4, 6, 2, OAK.ironlit);
    R(c, X + 7, Y - 6, 2, 2, OAK.iron)
  },
  /* the ways of the settlement: cobbles, round and grey, close together. v = tiles */
  cobbles(c, X, Y, w, h, v) {
    v.forEach(([x, y]) => {
      const a = x * T, b = y * T;
      R(c, a, b, T, T, "rgba(120,112,100,.6)");
      for (let j = 0; j < 4; j++)
        for (let i = 0; i < 4; i++) {
          const o = (j % 2) * 2, k = rnd(x * 4 + i, y * 4 + j, 71);
          if (k > .12) {
            R(c, a + i * 4 + o - 1, b + j * 4, 3, 3, k > .6 ? "#b3ada1" : "#9a948a");
            R(c, a + i * 4 + o - 1, b + j * 4, 2, 1, "#cbc5b9")
          }
        }
    })
  }
});
/* the mill pond the bridge spans: a stream comes in from the left and leaves on the right, reeds on the banks */
function pond3(c, X, Y) {
  const q = pen(c, X, Y);
  for (let j = 0; j < 34; j++) {
    const a = Math.sin(j * .19) * 5 + 4 | 0;
    q(a - 2, 42 + j, 132 - 2 * a, 1, "rgba(206,190,140,.5)");
    q(a, 42 + j, 128 - 2 * a, 1, j < 3 ? "#3d7ea6" : OAK.water)
  }
  for (let i = 0; i < 9; i++) {
    const x = 6 + rnd(i, 3, 73) * 112 | 0, y = 48 + rnd(i, 5, 73) * 22 | 0;
    q(x, y, 6 + i % 3 * 2, 1, OAK.waterlit)
  }
  for (const x of [3, 9, 119, 124]) {
    q(x, 68, 1, 8, "#4f7a3c");
    q(x + 1, 66, 1, 9, "#6b9a4a");
    q(x, 65, 2, 2, "#7a5230")
  }
}
/* where each of the twelve parts stands: x, y, width, height on the plot */
const SPAN3 = [
  [2, 30, 20, 34], [106, 30, 20, 34], [44, 26, 12, 44], [72, 26, 12, 44], [22, 22, 22, 14], [56, 22, 16, 14],
  [84, 22, 22, 14], [0, -14, 24, 46], [104, -14, 24, 46], [22, 12, 84, 12], [30, 40, 26, 30], [4, -28, 120, 16]
];
/* one part of the bridge, whole: 2 footings, 2 piers, 3 arches, 2 towers, the roadway, the wheel, the flags */
function bridgePart(c, X, Y, i) {
  const q = pen(c, X, Y), [x, y, w, h] = SPAN3[i], stones = (x0, y0, w0, h0, s) => {
    q(x0, y0, w0, h0, OAK.stone);
    q(x0, y0, 2, h0, OAK.stonelit);
    q(x0 + w0 - 3, y0, 3, h0, OAK.stoneside);
    for (let j = 0; j * 6 < h0 - 3; j++)
      for (let k = 0; k * 7 < w0 - 6; k++)
        rnd(k + x0, j, s) > .3 && q(x0 + 3 + k * 7 + (j % 2) * 3, y0 + 3 + j * 6, 4, 1, OAK.stoneside)
  };
  if (i < 2) {
    q(x + (i ? -2 : 4), 62, w + 2, 4, OAK.shade);
    stones(x, y, w, h, 75);
    q(x - 1, y + h - 5, w + 2, 5, OAK.stoneside);
    q(x - 1, y + h - 5, w + 2, 1, OAK.stonelit);
    return
  }
  if (i < 4) {
    stones(x, y, w, h, 77);
    q(x - 2, y + h - 6, w + 4, 6, OAK.stoneside);
    q(x - 2, y + h - 6, w + 4, 1, OAK.waterlit);
    q(x + w, y + 22, 5, h - 26, "rgba(20,28,44,.2)");
    return
  }
  if (i < 7) {
    const r = w / 2, m = x + r;
    for (let j = 0; j < h; j++) {
      const o = j < 3 ? 0 : Math.sqrt(Math.max(0, r * r - Math.max(0, r - (j - 3) * r / (h - 3)) ** 2)) | 0;
      q(x, y + j, m - o - x, 1, OAK.stone);
      q(m + o, y + j, x + w - m - o, 1, OAK.stone);
      if (o) {
        q(m - o - 1, y + j, 1, 1, OAK.stonelit);
        q(m + o, y + j, 2, 1, OAK.stoneside)
      }
    }
    q(m - 2, y, 4, 4, OAK.stonelit);
    q(x, y, w, 1, OAK.stonelit);
    return
  }
  if (i < 9) {
    stones(x + 2, y + 6, w - 4, h - 6, 79);
    for (let k = 0; k < 4; k++)
      q(x + 1 + k * 6, y, 4, 7, k % 2 ? OAK.stone : OAK.stonelit);
    q(x + 1, y + 6, w - 2, 2, OAK.stoneside);
    q(x + w / 2 - 2, y + 14, 4, 8, "#241e1c");
    q(x + w / 2 - 1, y + 12, 2, 2, "#241e1c");
    q(x + 6, y + 30, w - 12, 16, "#241e1c");
    q(x + 7, y + 28, w - 14, 2, "#241e1c");
    return
  }
  if (i === 9) {
    q(x, y + 6, w, 6, "#8f897e");
    q(x, y + 6, w, 1, OAK.stonelit);
    q(x, y + 11, w, 1, OAK.stoneside);
    for (let k = 0; k * 6 < w; k++)
      q(x + k * 6, y, 4, 6, k % 2 ? OAK.stone : OAK.stonelit);
    q(x, y + 4, w, 2, OAK.stone);
    return
  }
  if (i === 10) {
    q(42, 39, 3, 4, OAK.beam);  // the wheel itself turns, so it is drawn live (live3)
    return
  }
  for (const [a, k] of [[11, OAK.red], [115, OAK.gold]]) {
    q(a, y, 2, 16, OAK.iron);
    q(a + 2, y, 9, 6, k);
    q(a + 2, y + 2, 9, 1, "rgba(255,255,255,.35)")
  }
}
/* the water wheel at the first pier; a is how far it has turned */
function wheel3(c, X, Y, a) {
  const q = pen(c, X, Y), cx = 43, cy = 55, r = 13;
  q(cx - 1, cy - r - 3, 3, 4, OAK.beam);
  for (let k = 0; k < 8; k++) {
    const u = a + k * Math.PI / 4, dx = Math.cos(u), dy = Math.sin(u);
    for (let s = 2; s <= r; s++)
      q(cx + dx * s - .5, cy + dy * s - .5, 2, 2, s === r ? "#8a6a44" : OAK.beam);
    q(cx + dx * r - 2, cy + dy * r - 2, 4, 4, OAK.beamlit)
  }
  for (let k = 0; k < 40; k++) {
    const u = k * Math.PI / 20;
    q(cx + Math.cos(u) * (r - 3) - .5, cy + Math.sin(u) * (r - 3) - .5, 2, 2, "#8a6a44")
  }
  q(cx - 2, cy - 2, 4, 4, OAK.iron);
  q(cx - 1, cy - 1, 2, 2, OAK.ironlit)
}
/* part number i on its way up: lifted by a wooden crane with a treadwheel. p from 0 to 1 */
function crane3(c, X, Y, i, p) {
  const q = pen(c, X, Y), [x, y, w, h] = SPAN3[i], up = h * p | 0;
  i || pond3(c, X, Y);
  c.save();
  c.beginPath();
  c.rect(X + x - 3, Y + y + h - up, w + 16, up + 5);
  c.clip();
  bridgePart(c, X, Y, i);
  i === 10 && wheel3(c, X, Y, 0);
  c.restore();
  if (i > 9)
    return;
  const m = x + w / 2 | 0, top = Math.min(y - 10, 4);
  q(x - 5, top, 2, 78 - top, "#8a6a44");
  q(x - 5, top, w / 2 + 8, 2, "#8a6a44");
  for (let k = 0; k < 6; k++)
    q(x - 4 + k, top + 8 - k, 2, 1, "#8a6a44");
  q(m, top + 2, 1, Math.max(1, y + h - up - 6 - top), "#e6cba0");
  disc2(c, X + x - 9, Y + 70, 5, 5, "#7a5538");
  disc2(c, X + x - 9, Y + 70, 3, 3, "#c9a86a");
  if (p < 1) {
    q(m - 4, y + h - up - 6, 9, 6, OAK.stonelit);
    q(m - 4, y + h - up - 1, 9, 1, OAK.stoneside)
  }
}
/* what the era adds to the ground of an area, over the patches and tufts of the era before: the shadows of the trees,
   and soft edges where grass meets water or a road. row: the area's tiles; may: whether a tile is open ground */
function shade3(c, row, may) {
  const at = (x, y) => (row[y] || "")[x];
  for (let y = 0; y < SH; y++)
    for (let x = 0; x < SW; x++) {
      if ("TPONKY".includes(at(x, y) || "-"))
        disc2(c, x * T + 15, y * T + 15, 9, 3, "rgba(20,28,44,.17)");
      if (!may(x, y))
        continue;
      for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const k = at(x + i, y + j), wet = k === "~";
        if (!wet && k !== "p")
          continue;
        const d = wet ? 3 : 2, f = wet ? "rgba(222,206,154,.42)" : "rgba(150,120,80,.24)";
        R(c, x * T + (i > 0 ? T - d : 0), y * T + (j > 0 ? T - d : 0), i ? d : T, j ? d : T, f);
        wet &&
            R(c, x * T + (i > 0 ? T - 1 : 0), y * T + (j > 0 ? T - 1 : 0), i ? 1 : T, j ? 1 : T,
              "rgba(255,255,255,.22)")
      }
    }
}
/* a hood in their own colour and a woollen cloak over the clothes; drawn after the hero */
function cloak3(c, n, X, Y, dir) {
  X |= 0;
  Y |= 0;
  const q = pen(c, X, Y), k = LOOK[n];
  q(3, 8, 10, 6, "#6d5a48");
  q(3, 13, 10, 1, "#54453a");
  q(11, 8, 2, 6, "#54453a");
  q(3, 0, 10, 2, k.cloak);
  q(2, 1, 2, 7, k.cloak);
  q(12, 1, 2, 7, k.dark);
  q(4, 8, 8, 1, k.cloak);
  if (dir === "up") {
    q(4, 1, 8, 7, k.cloak);
    q(7, 3, 2, 4, k.dark)
  } else
    q(7, 9, 2, 1, OAK.gold)
}
/* signs over their heads. beam, iron and book also show what is being made */
const CRAFT_SIGN3 = {
  beam(c, X, Y, f) {
    R(c, X + 1, Y + 5, 13, 3, OAK.beam);
    R(c, X + 1, Y + 5, 13, 1, OAK.beamlit);
    R(c, X + 4, Y + 4, 2, 5, "#33261c");
    R(c, X + 9, Y - 2 + f * 3, 4, 3, "#8a6a44");
    R(c, X + 13, Y - 3 + f * 3, 1, 5, "#c9a86a")
  },
  iron(c, X, Y, f) {
    R(c, X + 3, Y + 6, 10, 2, OAK.iron);
    R(c, X + 3, Y + 6, 10, 1, OAK.ironlit);
    R(c, X + 6, Y + 8, 4, 2, OAK.iron);
    R(c, X + 2, Y + 4, 8, 2, f ? "#f9d56a" : OAK.glow);
    R(c, X + 9, Y - 3 + f * 4, 4, 3, OAK.ironlit);
    R(c, X + 13, Y - 4 + f * 4, 1, 5, "#8a6a44");
    f && R(c, X + 6, Y + 2, 1, 1, "#fff2b0")
  },
  book(c, X, Y, f) {
    R(c, X + 1, Y + 2, 7, 7, "#f4ead0");
    R(c, X + 8, Y + 2, 7, 7, "#e6dabb");
    R(c, X + 7, Y + 2, 2, 8, OAK.red);
    for (let i = 0; i < 3; i++)
      R(c, X + 2, Y + 3 + i * 2, 4, 1, "#6d5a48");
    for (let i = 0; i < 1 + f; i++)
      R(c, X + 10, Y + 3 + i * 2, 4, 1, "#6d5a48");
    R(c, X + 13 - f, Y - 3 + f, 1, 6, "#fdfdfd");
    R(c, X + 14 - f, Y - 4 + f, 1, 3, "#d8d8d8")
  },
  wheel(c, X, Y, f) {
    R(c, X + 3, Y - 1, 10, 2, "#8a6a44");
    R(c, X + 3, Y + 9, 10, 2, "#8a6a44");
    R(c, X + 2, Y, 2, 10, "#8a6a44");
    R(c, X + 12, Y, 2, 10, "#8a6a44");
    if (f) {
      R(c, X + 7, Y, 2, 10, OAK.beam);
      R(c, X + 3, Y + 4, 10, 2, OAK.beam)
    } else
      for (let i = 0; i < 9; i++) {
        R(c, X + 4 + i, Y + 1 + i, 2, 1, OAK.beam);
        R(c, X + 12 - i, Y + 1 + i, 2, 1, OAK.beam)
      }
    R(c, X + 1, Y + 11, 14, 1, OAK.waterlit)
  }
};
const SIGN3 = {
  /* sweeping is done with a handcart here */
  sweeping(c, X, Y, f) {
    const x = X + (f ? 9 : 10);
    R(c, x, Y + 6, 9, 5, "#8a6a44");
    R(c, x, Y + 6, 9, 1, "#c9a86a");
    R(c, x + 9, Y + 5, 4, 1, OAK.beam);
    R(c, x + 2, Y + 3, 5, 3, "#9a948a");
    disc2(c, x + 3, Y + 12, 3, 3, OAK.beam);
    R(c, x + 2 + f, Y + 11, 2, 2, "#c9a86a");
    R(c, X + 3, Y + 2, 1, 10, "#8a6a34");
    R(c, X + 1, Y + 11, 5, 3, "#e0c070")
  },
  "crying the news"(c, X, Y, f) {
    const x = X + 4 + (f ? 2 : -1);
    R(c, X + 6, Y - 2, 2, 3, OAK.beam);
    R(c, x, Y + 1, 7, 6, OAK.gold);
    R(c, x - 1, Y + 6, 9, 2, "#b98a2c");
    R(c, x + 1, Y + 1, 2, 5, "#f6d77a");
    R(c, x + 3 + (f ? -2 : 2), Y + 8, 2, 2, OAK.iron);
    for (let i = 0; i < 1 + f; i++)
      R(c, X + 14 + i * 2, Y + 2 - i, 1, 3 + i * 2, "#fdf3cf")
  }
};
ERA_SIGN[3] = {
  ...SIGN3,
  "at the scriptorium": (c, X, Y, f) => CRAFT_SIGN3.book(c, X, Y, f)
};
/* the game looks a sign up by what is being done or made */
Object.assign(CRAFT_SIGN, {
  beams(c, X, Y, f) { CRAFT_SIGN3.beam(c, X, Y, f) },
  "framing with beams"(c, X, Y, f) { CRAFT_SIGN3.beam(c, X, Y, f) },
  ironwork(c, X, Y, f) { CRAFT_SIGN3.iron(c, X, Y, f) },
  "forging iron"(c, X, Y, f) { CRAFT_SIGN3.iron(c, X, Y, f) },
  "copying books"(c, X, Y, f) { CRAFT_SIGN3.book(c, X, Y, f) },
  "building a water wheel"(c, X, Y, f) { CRAFT_SIGN3.wheel(c, X, Y, f) }
});
/* an outage is a dragon here, in one of four hides: tall, winged and horned, nothing like the little one the market sells. 48 x 52 like the others */
const DRAGON = [["#8a2f2a", "#541c1b"], ["#454d5c", "#272c36"], ["#5d7040", "#39482b"], ["#9a8a66", "#62553b"]].map(
    ([a0, b]) => (c, X, Y, f, hurt) => {
      const a = hurt ? "#f3e6d6" : a0, q = pen(c, X, Y), belly = "#e0bd72";
      q(5, 47, 38, 5, "rgba(15,20,25,.4)");
      /* the wings, behind everything: three bones each and the skin between them */
      for (const [x, s] of [[1, 1], [47, -1]]) {
        for (let j = 0; j < 20; j++)
          q(s > 0 ? x : x - 15 + j * .5, 6 - f + j, 15 - j * .5, 1, b);
        for (const d of [0, 6, 12])
          for (let j = 0; j < 20; j++)
            q(x + s * (d - j * d / 26), 6 - f + j, 1, 1, a);
        q(s > 0 ? x : x - 15, 5 - f, 15, 2, a)
      }
      /* tail, legs, body */
      q(32, 38, 12, 5, a);
      q(41, 33, 5, 7, a);
      q(44, 28, 4, 6, b);
      q(45, 25, 3, 3, belly);
      q(14, 38, 7, 11, b);
      q(27, 38, 7, 11, b);
      q(12, 47, 10, 3, "#2b1d14");
      q(26, 47, 10, 3, "#2b1d14");
      q(13, 20 - f, 22, 21, a);
      q(18, 23 - f, 12, 17, belly);
      for (let i = 0; i < 4; i++)
        q(18, 26 - f + i * 4, 12, 1, "#b98f4a");
      q(33, 22 - f, 2, 17, b);
      /* the neck leans to the left, the head looks down at them */
      q(15, 10 - f, 9, 12, a);
      q(22, 12 - f, 2, 9, b);
      q(8, 3 - f, 15, 10, a);
      q(4, 8 - f, 8, 6, a);
      q(4, 12 - f, 10, 2, b);
      q(5, 13 - f, 1, 2, "#fff");
      q(8, 13 - f, 1, 2, "#fff");
      q(11, 13 - f, 1, 2, "#fff");
      q(4, 8 - f, 2, 1, "#2b1d14");
      q(12, 5 - f, 4, 3, "#ffe08a");
      q(13, 6 - f, 2, 2, "#2b1d14");
      q(11, 4 - f, 6, 1, b);
      q(18, -2 - f, 2, 6, "#f0e4c4");
      q(22, -3 - f, 2, 7, "#f0e4c4");
      for (let i = 0; i < 4; i++)
        q(22 + i * 3, 9 - f + i * 3, 3, 3, b);
      /* a breath of fire now and then */
      if (f && !hurt) {
        q(-2, 12, 7, 3, "#e8642c");
        q(-5, 13, 5, 2, "#f9c74f");
        q(-1, 15, 3, 2, "#f9c74f")
      }
    });
/* what belongs on the ground of an area of the era: like settled2() of the Ancient world, with this era's things.
   The great work of the state is still called circle and stones */
function settled3(e, ox, oy, built) {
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
    L.push(["cobbles", 0, -1, 0, 0, [...W.values()]]);
    L.push(["firebasket", hx, hy, 1, 1, 0])
  }
  L.push(["gatearch", e.gate[0] - ox, e.gate[1] - oy, 1, 1, 0]);
  e.torches.forEach(([x, y]) => L.push(["ironlantern", x - ox, y - oy, 1, 1, 0]));
  if (e.stones && !built.some(b => b.kind === "towered bridge"))
    L.push(["toweredbridge", e.circle[0] - ox, e.circle[1] - oy, 8, 5, {stones: e.stones}]);
  return L
}
/* what moves in a settlement of the era, drawn each frame over the kept picture: smoke from the chimneys, the bell
   (it swings while the news is rung out), the water wheel once it is in. t = 0 when nothing may move */
function live3(g, e, ox, oy, t, built, ring) {
  const smoke = (X, Y, n, s) => {
    for (let i = 0; i < n; i++) {
      const a = (t * .2 + i / n) % 1, d = 3 + a * 6 | 0;
      R(g, X + Math.sin(a * 5 + i * 2) * 4 + a * 6 | 0, Y - a * 34 | 0, d, d, `rgba(232,230,226,${s * (1 - a)})`)
    }
  };
  built.forEach(b => {
    const X = (b.plot[0] - ox) * T, Y = (b.plot[1] - oy) * T;
    if (b.kind === "smithy")
      smoke(X + 11, Y - 22, 5, .55);
    if (b.kind === "timber house")
      smoke(X + 53, Y - 21, 3, .4);
    if (b.kind === "bell tower") {
      const d = ring && t ? Math.round(Math.sin(t * 7) * 4) : 0;
      R(g, X + 30, Y - 28, 4, 3, OAK.beam);
      R(g, X + 28 + d, Y - 25, 8, 8, OAK.gold);
      R(g, X + 27 + d, Y - 18, 10, 2, "#b98a2c");
      R(g, X + 29 + d, Y - 25, 2, 7, "#f6d77a");
      R(g, X + 31 + d * 2, Y - 16, 2, 3, OAK.iron)
    }
  });
  if (e.stones > 10) {
    const X = (e.circle[0] - ox) * T, Y = (e.circle[1] - oy) * T;
    wheel3(g, X, Y, t * .9);
    if (t)
      for (let i = 0; i < 3; i++)
        R(g, X + 34 + i * 7 + (t * 6 + i | 0) % 3, Y + 67, 4, 1, OAK.waterlit)
  }
}
/* backend work the way of the Middle Ages: the market square. The seats and steps mean the same as in the news
   studio; the pictures and words are the reel's own */
const DESKS3 = {
  script: [[196, 206], [440, 206]],
  wait: [[196, 206], [344, 212]],
  pictures: [[440, 206], [372, 120]],
  voice: [[196, 206], [378, 210]],
  captions: [[196, 206], [388, 210]],
  edit: [[508, 196], [566, 196]],
  done: [[196, 252], [330, 252]],
  static: [[196, 206], [344, 212]]
};
const FACE3 = {
  script: ["down", "left"],
  wait: ["right", "left"],
  pictures: ["up", "up"],
  voice: ["down", "left"],
  captions: ["right", "left"],
  edit: ["down", "down"],
  done: ["down", "down"],
  static: ["right", "left"]
};
let MARKET3 = null;  // what never moves is drawn once
function market3() {
  const v = document.createElement("canvas");
  v.width = PW;
  v.height = PH;
  const c = v.getContext("2d"), q = (x, y, w, h, f) => R(c, x | 0, y | 0, w | 0, h | 0, f);
  /* a grey morning that clears: sky, far hills, roofs of the town */
  ["#9fb6c6", "#adc0cc", "#bccad0", "#ccd4d2", "#dbdccf", "#e6e0c6", "#ecdfb8"].forEach(
      (k, i) => q(0, i * 28, PW, 28, k));
  for (let x = 0; x < PW; x += 4) {
    const a = Math.sin(x * .011 + 1) * 9 + Math.sin(x * .029) * 5;
    q(x, 172 - a, 4, 44 + a, "#8fa08a")
  }
  for (let i = 0; i < 9; i++) {
    const x = i * 78 - 20, h = 34 + rnd(i, 1, 81) * 20 | 0, k = i % 2 ? OAK.tile : OAK.thatch;
    q(x, 214 - h, 70, h, i % 3 ? OAK.plaster : "#d9ccae");
    for (const a of [0, 22, 46, 67])
      q(x + a, 214 - h, 3, h, OAK.beam);
    q(x, 214 - h + (h >> 1), 70, 2, OAK.beam);
    for (let j = 0; j < 22; j++)
      q(x - 4 + j * 1.6, 214 - h - 22 + j, 78 - j * 3.2, 1, j % 5 ? k : "rgba(255,255,255,.25)");
    q(x + 28, 214 - h + 8, 12, 12, "#2f3b4c");
    q(x + 33, 214 - h + 8, 2, 12, OAK.beam)
  }
  /* the wall of the cloth hall, where the painted pages hang on a line */
  q(112, 0, 416, 200, "#e6dcc4");
  q(112, 0, 416, 8, OAK.beam);
  q(112, 0, 416, 2, OAK.beamlit);
  for (const x of [112, 214, 316, 418, 522])
    q(x, 0, 6, 200, OAK.beam);
  q(112, 132, 416, 5, OAK.beam);
  for (let i = 0; i < 4; i++)
    for (let j = 0; j < 12; j++) {
      q(120 + i * 102 + j * 4, 140 + j * 4, 5, 2, OAK.beam);
      q(206 + i * 102 - j * 4, 140 + j * 4, 5, 2, OAK.beam)
    }
  q(112, 196, 416, 8, OAK.stoneside);
  q(104, 204, 432, 10, OAK.stonelit);
  q(104, 212, 432, 3, OAK.stoneside);
  q(124, 12, 392, 1, "#8a6a44");
  /* the square: cobbles, bigger towards the front */
  q(0, 214, PW, PH - 214, "#9a948a");
  for (let j = 0, y = 214; y < PH; j++) {
    const h = 7 + j * 2;
    for (let i = -1; i * (h + 6) < PW; i++) {
      const w = h + 6, x = i * w + (j % 2) * w / 2, k = rnd(i, j, 83);
      q(x + 1, y + 1, w - 2, h - 2, k > .6 ? "#b3ada1" : k > .25 ? "#a39d92" : "#8f897e");
      q(x + 1, y + 1, w - 2, 1, "#c9c3b7")
    }
    y += h
  }
  /* the market cross with its steps: the place to call from */
  q(22, 252, 96, 6, "rgba(30,30,40,.3)");
  q(20, 240, 92, 14, OAK.stone);
  q(20, 240, 92, 3, OAK.stonelit);
  q(30, 228, 72, 12, OAK.stone);
  q(30, 228, 72, 3, OAK.stonelit);
  q(96, 228, 6, 12, OAK.stoneside);
  q(58, 70, 16, 158, OAK.stone);
  q(58, 70, 4, 158, OAK.stonelit);
  q(70, 70, 4, 158, OAK.stoneside);
  q(36, 96, 60, 14, OAK.stone);
  q(36, 96, 60, 3, OAK.stonelit);
  q(54, 54, 24, 16, OAK.stone);
  q(60, 44, 12, 10, OAK.stonelit);
  disc2(c, 66, 103, 5, 5, OAK.gold);
  q(176, 262, 92, 5, "rgba(30,30,40,.3)");
  q(178, 250, 86, 14, OAK.stone);
  q(178, 250, 86, 3, OAK.stonelit);
  q(178, 261, 86, 3, OAK.stoneside);
  /* barrels by the wall */
  for (const [x, y] of [[594, 192], [612, 202]]) {
    q(x, y, 18, 26, "#8a6a44");
    q(x + 13, y, 5, 26, OAK.beam);
    q(x, y + 5, 18, 2, OAK.iron);
    q(x, y + 19, 18, 2, OAK.iron);
    q(x + 1, y - 2, 16, 3, "#a98250")
  }
  return v
}
function studio3(c, n, who, pics, t, now) {
  const k = n.step, q = (x, y, w, h, f) => R(c, x | 0, y | 0, w | 0, h | 0, f), beat = t * 3 | 0, lit = k !== "static",
        hot = k === "wait" || k === "pictures";
  c.drawImage(MARKET3 = MARKET3 || market3(), 0, 0);
  /* the pages, one for each picture that is really there; for the others only the bare parchment hangs on the line */
  const of = Math.max(n.of, n.shots.length) || 5, step = Math.min(58, Math.floor(366 / of)), w = step - 12,
        h = Math.round(w * 1.75), x0 = 137 + (366 - step * of >> 1);
  for (let i = 0; i < of; i++) {
    const x = x0 + i * step + 4, p = pics[i];
    q(x + 2, 11, 2, 6, "#8a6a44");
    q(x + w - 4, 11, 2, 6, "#8a6a44");
    if (i < n.shots.length) {
      q(x - 4, 17, w + 8, h + 9, "rgba(40,30,20,.3)");
      q(x - 4, 15, w + 8, h + 8, "#f4ead0");
      q(x - 3, 16, w + 6, h + 6, OAK.red);
      q(x - 2, 17, w + 4, h + 4, OAK.gold);
      if (p && p.complete && p.naturalWidth) {
        c.drawImage(p, x - 1, 18, w + 2, h + 2);
        c.fillStyle = "rgba(226,206,150,.14)";
        c.fillRect(x - 1, 18, w + 2, h + 2)
      } else
        q(x - 1, 18, w + 2, h + 2, "#e6dabb")
    } else {
      q(x - 2, 17, w + 4, h + 4, "#efe6cc");
      q(x - 2, 17, w + 4, 1, "#c9bb9a");
      q(x + w + 1, 17, 1, h + 4, "#c9bb9a")
    }
  }
  /* the scaffold the painter stands on */
  q(356, 168, 84, 4, "#a98250");
  q(356, 172, 84, 2, OAK.beam);
  for (const x of [360, 430]) {
    q(x, 172, 4, 42, "#8a6a44");
    for (let j = 0; j < 4; j++)
      q(x + 4, 178 + j * 9, x < 400 ? 12 : -12, 2, "#8a6a44")
  }
  for (const [a, f] of [[418, OAK.red], [427, "#2f5d8a"]]) {
    q(a, 162, 7, 6, "#7b766d");
    q(a + 1, 161, 5, 2, f)
  }
  const at = DESKS3[k],
        sprite =
            (name, r) => {
              const [X, Y] = at[r], hop = k === "done" && t ? -Math.abs(Math.sin(t * 5 + r)) * 7 : 0, d = FACE3[k][r];
              c.save();
              c.translate(X, Y + hop | 0);
              c.scale(3, 3);
              hero(c, name, 0, 0, d, k === "edit" && beat % 2, k === "done" ? "hold" : "", who[name]);
              cloak3(c, name, 0, 0, d);
              c.restore()
            },
        names = Object.keys(who), R0 = x => x === n.anchor ? 0 : 1, all = () => names.forEach(x => sprite(x, R0(x))),
        has = r => names.some(x => R0(x) === r);
  /* the candle they wait by: it burns down while a step takes its time, and stands cold when something went wrong */
  q(286, 262, 40, 5, "rgba(30,30,40,.3)");
  q(292, 256, 28, 8, OAK.iron);
  q(292, 256, 28, 2, OAK.ironlit);
  q(303, 226, 6, 30, OAK.iron);
  q(296, 222, 20, 5, OAK.iron);
  const burnt = hot ? (t * 1.2 | 0) % 14 : 4, top = 196 + burnt;
  q(301, top, 10, 222 - top, "#f4ead0");
  q(308, top, 3, 222 - top, "#d9ccae");
  q(300, top + 4, 3, 5, "#f4ead0");
  q(305, top - 3, 1, 3, "#33261c");
  if (lit) {
    const u = (hot ? 9 : 6) * (.7 + .3 * rnd(1, beat));
    q(303, top - 3 - u, 5, u, "#e8642c");
    q(304, top - 3 - u * .6, 3, u * .6, "#f9c74f");
    c.fillStyle = "rgba(255,226,150,.10)";
    c.beginPath();
    c.arc(305, top - 6, hot ? 44 : 30, 0, 7);
    c.fill()
  } else
    for (let i = 0; i < 3; i++) {
      const a = (t * .3 + i / 3) % 1;
      q(304 + Math.sin(a * 6 + i) * 3, top - 6 - a * 26, 2 + a * 3, 2 + a * 3, `rgba(190,190,190,${.5 * (1 - a)})`)
    }
  if (k !== "done")
    all();
  /* what each of them holds */
  const lines = (x, y, cols, rows, f, p = 9) => {
    for (let j = 0; j < rows; j++)
      for (let i = 0; i < cols; i++)
        rnd(i, j, 85) > .14 && q(x + i * p, y + j * 5, p - 3, 2, f)
  };
  if (k === "script" && has(0)) {
    q(194, 262, 50, 4, OAK.beam);
    q(196, 240, 46, 24, "#8a6a44");
    q(198, 238, 42, 20, "#f4ead0");
    q(198, 238, 42, 2, "#fffaf0");
    lines(202, 243, 1 + beat % 4, 3, "#33261c");
    q(206 + beat % 4 * 9, 226 - beat % 2 * 2, 2, 14, "#fdfdfd");
    q(207 + beat % 4 * 9, 222 - beat % 2 * 2, 3, 6, "#d8d8d8");
    q(206 + beat % 4 * 9, 240 - beat % 2 * 2, 2, 2, "#33261c")
  }
  if (k === "script" && has(1)) {
    q(432, 244, 28, 20, "#8a6a44");
    q(429, 241, 34, 5, "#a98250");
    q(438, 233, 10, 9, "#4a3f3a");
    q(439, 233, 8, 2, "#1d1a22");
    q(446 + beat % 2 * 3, 222, 2, 13, "#8a6a44")
  }
  if (k === "wait" && has(1)) {
    q(330, 238, 12, 3, OAK.iron);
    q(326 + beat % 2 * 3, 234, 6, 3, OAK.ironlit)
  }
  if (k === "pictures" && has(1)) {
    q(388 + beat % 2 * 5, 98, 2, 30, "#8a6a44");
    q(387 + beat % 2 * 5, 92, 4, 7, beat % 4 < 2 ? OAK.red : "#2f5d8a")
  }
  if (k === "pictures" && has(0)) {
    q(446, 238, 36, 26, "#f4ead0");
    q(448, 240, 32, 22, OAK.gold);
    q(450, 242, 28, 18, "#efe6cc");
    q(446, 238, 36, 1, "#fffaf0")
  }
  const sheet = (x, y, w, h) => {
    q(x + 3, y + 3, w, h, "rgba(30,30,40,.25)");
    q(x, y, w, h, "#f4ead0");
    q(x, y, w, 2, "#fffaf0");
    q(x, y + h - 2, w, 2, "#d9ccae");
    q(x + 3, y + 4, 7, 8, OAK.red);
    q(x + 5, y + 6, 3, 4, OAK.gold)
  };
  if (k === "voice") {
    if (has(1)) {
      sheet(352, 224, 36, 46);
      const m = beat % 5;
      for (let i = 0; i < 5; i++)
        q(i ? 356 : 364, 230 + i * 8, i === m ? 26 : 22 - i % 2 * 4, 2, i === m ? OAK.red : "#6d5a48")
    }
    if (has(0)) {
      const d = t ? Math.round(Math.sin(t * 7) * 4) : 0;
      q(236, 214, 3, 12, "#8a6a44");
      q(231 + d, 226, 13, 12, OAK.gold);
      q(229 + d, 237, 17, 3, "#b98a2c");
      q(233 + d, 226, 3, 10, "#f6d77a");
      q(236 + d * 2, 240, 3, 4, OAK.iron);
      if (t) {
        c.strokeStyle = "rgba(255,250,225,.9)";
        c.lineWidth = 3;
        for (let i = 0; i < 3; i++) {
          const r = (t * .8 + i / 3) % 1;
          c.globalAlpha = 1 - r;
          c.beginPath();
          c.arc(238, 232, 18 + r * 34, -.75, .6);
          c.stroke()
        }
        c.globalAlpha = 1
      }
    }
  }
  if (k === "captions" && has(1)) {
    sheet(344, 222, 56, 48);
    lines(358, 228, 4, 2, "#33261c", 10);
    lines(350, 242, 5, 4, "#33261c", 10);
    q(398 + beat % 3 * 2, 216 + beat % 2 * 3, 2, 12, "#fdfdfd")
  }
  /* the trestle table where the pages are bound into a book */
  q(498, 274, 132, 4, "rgba(30,30,40,.3)");
  q(494, 240, 138, 8, "#a98250");
  q(494, 240, 138, 2, "#c9a86a");
  q(494, 246, 138, 2, OAK.beam);
  for (const x of [504, 606]) {
    for (let j = 0; j < 27; j++)
      q(x + (x < 550 ? j * .35 : 14 - j * .35), 248 + j, 4, 1, "#8a6a44");
    q(x + 2, 260, 12, 2, "#8a6a44")
  }
  for (let i = 0; i < 5; i++) {
    const up = k === "edit" && i === beat % 5 ? 5 : 0;
    q(500 + i * 17, 230 - up, 13, 10, "#f4ead0");
    q(502 + i * 17, 233 - up, 8, 1, "#6d5a48");
    q(502 + i * 17, 236 - up, 6, 1, "#6d5a48")
  }
  q(590, 226, 34, 14, OAK.red);
  q(590, 226, 34, 2, "#d0554c");
  q(590, 226, 4, 14, "#7e1f1c");
  q(596, 230, 22, 6, OAK.gold);
  q(594, 238, 30, 2, "#f4ead0");
  if (k === "edit")
    q(588 + beat % 2 * 3, 214, 2, 14, OAK.ironlit);
  if (k === "static") {
    /* the ink pot fell over */
    q(436, 268, 52, 3, "rgba(30,30,40,.3)");
    q(470, 256, 14, 10, "#4a3f3a");
    q(482, 258, 4, 6, "#1d1a22");
    for (const [a, b, d, e] of [[436, 262, 36, 6], [430, 266, 22, 4], [452, 258, 14, 5], [444, 270, 10, 3]])
      q(a, b, d, e, "#1d1a22");
    q(440, 263, 8, 1, "#4b4660")
  }
  if (k === "done")
    all();
  /* the reel's own words, on a broadsheet */
  const s = !n.split && page(n, now);
  if (s) {
    q(104, 328, 440, 52, "rgba(30,30,40,.28)");
    q(100, 324, 440, 52, "#f4ead0");
    q(100, 324, 440, 2, "#fffaf0");
    q(100, 373, 440, 3, "#d9ccae");
    q(104, 328, 432, 1, OAK.red);
    q(104, 371, 432, 1, OAK.red);
    q(108, 334, 18, 22, OAK.red);
    q(112, 338, 10, 14, OAK.gold);
    c.fillStyle = "#2b2118";
    c.font = "bold 13px ui-monospace,Menlo,monospace";
    c.textAlign = "center";
    s[0].forEach((x, i) => c.fillText(x.slice(0, 50), 330, (s[0].length > 1 ? 346 : 355) + i * 17))
  }
  if (n.flash) {
    c.fillStyle = `rgba(255,244,210,${n.flash * .7})`;
    c.fillRect(112, 0, 416, 214)
  }
}
