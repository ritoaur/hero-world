/* The dev box in the world: a cabinet with four lamps, a crate, a striped sign, and the imps that pop out when something was broken on purpose.
   Loaded after art.js and era1.js. Ground: 5 tiles by 2, nothing of it can be walked on; sign and imps stand above that.
   Imps are small and silly; real outages stay bosses at the ruins. */
const GLYPH = {
  D: [6, 5, 5, 5, 6],
  E: [7, 4, 6, 4, 7],
  V: [5, 5, 5, 5, 2],
  B: [6, 5, 6, 5, 6],
  O: [7, 5, 5, 5, 7],
  X: [5, 5, 2, 5, 5],
  " ": [0, 0, 0, 0, 0]
};
const tiny = (q, s, x, y, k) => [...s].forEach((l, i) => GLYPH[l].forEach((r, j) => {
  for (let b = 0; b < 3; b++)
    if (r & 4 >> b)
      q(x + i * 4 + b, y + j, 1, 1, k)
}));
const BOXLOOK = [
  {a: "#b98a4e", lit: "#d9ae70", b: "#7a5230", in : "#2b1d14", post: "#7a5230"},
  {a: "#a99e8c", lit: "#c9bfae", b: "#6f675b", in : "#2a2622", post: "#8a6a44"},
  {a: "#c98a5a", lit: "#e2ab7c", b: "#8f5636", in : "#33190f", post: "#8f6a3e"},
  {a: "#8a6a44", lit: "#a98250", b: "#5b3d28", in : "#241e1c", post: "#3b3f4a"}
];  // First Land wood, Prehistory stone and basket, Ancient clay, Middle Ages oak and iron

/* one imp, 14 wide and about 16 high, feet at Y+16. f: 0 or 1, the beat. mood: "" up to mischief, "nap", "caught" */
const IMP = {
  cork(c, X, Y, f, m) {
    const q = pen(c, X, Y - (m ? 0 : f));
    q(3, 4, 8, 11, "#d9b07a");
    q(2, 5, 10, 9, "#d9b07a");
    q(10, 5, 2, 9, "#b58a54");
    q(4, 7, 1, 1, "#b58a54");
    q(7, 12, 2, 1, "#b58a54");
    q(5, 10, 1, 1, "#b58a54");
    q(4, 1, 6, 4, "#a97843");
    q(4, 1, 6, 1, "#c99a62");
    q(3, 15, 3, 1, "#7a5230");
    q(8, 15, 3, 1, "#7a5230");
    face(q, 4, 7, m);
    if (!m) {
      q(0, 8 + f, 2, 4, "#b58a54");
      q(12, 6 - f, 2, 4, "#b58a54");
      q(12, 3 - f, 3, 3, "#4a4a55");
      q(13, 1 - f, 1, 2, "#c9cdd6");
      q(15, 2 - f, 1, 1, "#ffe08a")
    }
  },  // holds a pulled plug
  ink(c, X, Y, f, m) {
    const q = pen(c, X, Y);
    q(3, 5, 8, 9, "#33407e");
    q(2, 8, 10, 6, "#33407e");
    q(5, 2, 4, 4, "#33407e");
    q(6, 0 + f, 2, 3, "#33407e");
    q(4, 6, 2, 2, "#5a6bb8");
    q(1, 13, 12, 2, "#262f60");
    q(0 + f, 15, 14 - f * 2, 1, "#262f60");
    face(q, 4, 8, m, "#f3ecd8");
    if (!m) {
      q(12, 3 + f, 1, 9, "#efe6cf");
      q(13, 1 + f, 2, 5, "#efe6cf");
      q(12, 12 + f, 1, 2, "#262f60");
      q(-3, 14, 2, 1, "#262f60");
      q(-5, 15, 1, 1, "#262f60")
    }
  },  // a blot with a quill
  cellar(c, X, Y, f, m) {
    const q = pen(c, X, Y);
    q(1, 6, 12, 8, "#8a6f9e");
    q(2, 4, 10, 11, "#8a6f9e");
    q(11, 6, 2, 8, "#66507a");
    q(3, 9, 8, 5, "#b7a0c8");
    q(2, 2, 3, 3, "#8a6f9e");
    q(9, 2, 3, 3, "#8a6f9e");
    q(3, 3, 1, 1, "#e0a8b8");
    q(10, 3, 1, 1, "#e0a8b8");
    q(3, 15, 3, 1, "#4d3b5e");
    q(8, 15, 3, 1, "#4d3b5e");
    face(q, 4, 6, m);
    if (!m)
      for (let i = 0; i < 3; i++) {
        q(1 + i % 2, -2 - i * 3 - f, 12, 3, i % 2 ? "#e6d9b8" : "#f7eed2");
        q(1 + i % 2, -f - i * 3, 12, 1, "#b9a878")
      }
  },  // full to the ears, still stacking paper
  key(c, X, Y, f, m) {
    const q = pen(c, X, Y - (m ? 0 : 1 - f));
    q(3, 3, 8, 8, "#e3b23c");
    q(2, 4, 10, 6, "#e3b23c");
    q(10, 4, 2, 6, "#b3832a");
    q(4, 3, 3, 1, "#f8dc8a");
    q(5, 11, 4, 4, "#e3b23c");
    q(8, 11, 1, 4, "#b3832a");
    q(4, 15, 2, 1, "#8a6420");
    q(8, 15, 2, 1, "#8a6420");
    q(9, 12, 3, 1, "#b3832a");
    q(9, 14, 2, 1, "#b3832a");
    face(q, 4, 5, m);
    if (!m) {
      q(-3, 8 + f, 5, 4, "#9aa1ad");
      q(-3, 8 + f, 5, 1, "#c9cdd6");
      q(-2, 5 + f, 1, 3, "#c9cdd6");
      q(0, 5 + f, 1, 3, "#c9cdd6");
      q(-2, 5 + f, 3, 1, "#c9cdd6");
      q(-1, 9 + f, 1, 2, "#2b3440")
    }
  }
};  // a key that has locked something and kept the lock
function face(q, x, y, m, k = "#2b1d14") {
  if (m === "nap") {
    q(x, y + 1, 2, 1, k);
    q(x + 4, y + 1, 2, 1, k);
    q(x + 2, y + 3, 2, 1, k)
  } else if (m) {
    q(x, y, 2, 2, k);
    q(x + 4, y, 2, 2, k);
    q(x + 2, y + 3, 2, 2, k)
  } else {
    q(x, y, 2, 2, "#fff");
    q(x + 4, y, 2, 2, "#fff");
    q(x + 1, y, 1, 2, "#2b1d14");
    q(x + 5, y, 1, 2, "#2b1d14");
    q(x - 1, y - 1, 2, 1, k);
    q(x + 5, y - 1, 2, 1, k);
    q(x + 1, y + 3, 4, 1, k);
    q(x + 4, y + 2, 1, 1, k)
  }
}

/* s: {state, kinds, lamps, since}. state: "well", "alert" (they come out), "broken", "mended", "missed" (not repaired in time),
   "off" (the box is not in reach). lamps: page, app, store, worker as the box last answered: true, false, or null for "nobody has
   looked". since: seconds in this state. era: 0 First Land, 1, 2 */
function devbox(c, X, Y, t, s, era = 0) {
  const k = BOXLOOK[era] || BOXLOOK[0], q = pen(c, X, Y), f = (t * 3 | 0) % 2, off = s.state === "off",
        u = Math.min(1, s.since / .7), kinds = (s.kinds || []).slice(0, 2),
        out = s.state === "alert"                  ? u :
      s.state === "broken" || s.state === "missed" ? 1 :
      s.state === "mended"                         ? 1 - Math.min(1, Math.max(0, s.since - .8) / .6) :
                                                     0,
        open = out > 0;
  q(2, 44, 76, 4, "rgba(15,20,25,.28)");
  /* the sign, behind everything */
  q(40, 14, 3, 31, k.post);
  q(42, 14, 1, 31, "rgba(0,0,0,.25)");
  q(22, 0, 39, 17, "#2b2b30");
  for (let i = 0; i < 39; i++)
    for (const j of [0, 1, 15, 16])
      if ((i + j) % 8 < 4)
        q(22 + i, j, 1, 1, "#f2c14e");
  for (let j = 2; j < 15; j++)
    for (const i of [0, 1, 37, 38])
      if ((i + j) % 8 < 4)
        q(22 + i, j, 1, 1, "#f2c14e");
  q(25, 3, 33, 11, "#fdf3cf");
  tiny(q, "DEV BOX", 28, 6, off ? "#a89f86" : "#2b1d14");
  /* the cabinet, one lamp for each program */
  q(3, 18, 32, 27, k.a);
  q(3, 18, 32, 2, k.lit);
  q(33, 20, 2, 25, k.b);
  q(3, 43, 32, 2, k.b);
  q(1, 16, 36, 3, k.lit);
  q(1, 18, 36, 1, k.b);
  q(6, 22, 24, 18, k.in);
  if (era === 1)
    for (const [x, y] of [[4, 27], [31, 24], [31, 35], [4, 38]])
      q(x, y, 1, 3, k.b);
  if (era === 2)
    for (let i = 0; i < 8; i++)
      q(4 + i * 4, 41, 2, 1, i % 2 ? "#3f6f9c" : "#f0e4c4");
  if (era === 0)
    for (const y of [27, 34])
      q(3, y, 3, 1, k.b);
  (s.lamps || [null, null, null, null]).forEach((l, i) => {
    const x = 8 + i * 6, on = !off && l !== null, bad = l === false,
          g = !on ? "#4a4640" :
        bad       ? (f ? "#ff6a4a" : "#a83a2a") :
                    "#8fe07a";
    if (on && (!bad || f))
      q(x - 1, 24, 5, 6, bad ? "rgba(255,106,74,.35)" : "rgba(143,224,122,.25)");
    q(x, 25, 3, 4, g);
    if (on)
      q(x, 25, 1, 1, "#fff");
    q(x, 31, 3, 1, k.lit);
    if (i === 0) {
      q(x, 34, 3, 4, "#cfe4ea");
      q(x, 34, 3, 1, "#8b909c")
    }
    if (i === 1) {
      q(x, 35, 3, 3, "#b3b8c2");
      q(x + 1, 34, 1, 5, "#b3b8c2")
    }
    if (i === 2) {
      q(x, 34, 3, 4, "#b9824a");
      q(x, 36, 3, 1, "#7a5230")
    }
    if (i === 3) {
      q(x + 1, 34, 1, 4, "#d9b276");
      q(x, 34, 3, 2, "#8b909c")
    }
  });  // a window, a cog, a cupboard, a hammer
  if (off) {
    q(1, 20, 36, 12, "#6f7f8c");
    q(1, 20, 36, 1, "#8fa0ad");
    for (let i = 0; i < 6; i++)
      q(1 + i * 6, 32, 4, 2, "#6f7f8c");
    for (let i = 0; i < 4; i++)
      q(8 + i * 8, 22, 1, 9, "#5b6973")
  }  // a cloth over it
  /* the crate they live in */
  const cx = 50, lid = open ? 1 : 0;
  q(cx + 2, 26, 22, 6, k.in);
  const from = (i) => kinds.length > 1 ? i * 13 : 5, imp = (n, i, front) => {
    if (!out)
      return;
    const side = kinds.length > 1 ? i : 0, jump = Math.sin(out * Math.PI) * 12, home = out < 1, px = cx + from(side),
          py = home ? 28 - out * 16 - jump * .6 : 12;
    if (home !== !front)
      return;
    const m = s.state === "missed" ? "nap" : s.state === "mended" ? "caught" : "";
    c.save();
    if (home) {
      c.beginPath();
      c.rect(X, Y - 40, 80, 68);
      c.rect(X + cx, Y + 28, 26, 20);
      c.clip()
    }
    IMP[n](c, X + px | 0, Y + py | 0, s.state === "broken" ? (f + i) % 2 : 0, m);
    c.restore();
    if (m === "nap" && !i) {
      const z = (t * .5) % 1;
      const zy = 6 - z * 8 | 0;
      q(px + 13, zy, 5, 1, "#fff");
      q(px + 16, zy + 1, 1, 1, "#fff");
      q(px + 15, zy + 2, 1, 1, "#fff");
      q(px + 14, zy + 3, 1, 1, "#fff");
      q(px + 13, zy + 4, 5, 1, "#fff")
    }
  };
  kinds.forEach((n, i) => imp(n, i, false));
  if (era === 2) {
    for (let j = 0; j < 17; j++) {
      const w = 11 + (j < 9 ? j * .35 : (17 - j) * .4) | 0;
      q(cx + 13 - w, 28 + j, w * 2, 1, k.a);
      q(cx + 13 + w - 3, 28 + j, 3, 1, k.b)
    }
    q(cx + 1, 27, 24, 2, k.lit);
    q(cx + 4, 34, 18, 1, "#f0e4c4");
    for (let i = 0; i < 4; i++)
      q(cx + 5 + i * 4, 36, 2, 2, "#3f6f9c")
  } else if (era === 1) {
    q(cx, 28, 26, 17, "#b08a55");
    for (let j = 0; j < 4; j++)
      for (let i = 0; i < 7; i++)
        q(cx + i * 4 - (j % 2) * 2 + (j % 2 && !i ? 2 : 0), 29 + j * 4, 3, 2, (i + j) % 2 ? "#d3ad74" : "#8a6638");
    q(cx - 1, 27, 28, 2, "#d3ad74")
  } else {
    q(cx, 28, 26, 17, k.a);
    q(cx, 28, 26, 2, k.lit);
    q(cx, 35, 26, 1, k.b);
    q(cx, 41, 26, 1, k.b);
    q(cx, 28, 3, 17, k.lit);
    q(cx + 23, 28, 3, 17, k.b);
    for (const y of [31, 38])
      for (const x of [1, 24])
        q(cx + x, y, 1, 1, "#4d3420")
  }
  /* its lid: shut, or thrown open and leaning behind */
  if (lid) {
    q(cx + 26, 22, 3, 22, k.b);
    q(cx + 26, 22, 1, 22, k.lit)
  } else {
    q(cx - 1, 24, 28, 4, era === 1 ? "#c79f66" : k.lit);
    q(cx - 1, 27, 28, 1, k.b);
    q(cx + 11, 23, 4, 1, k.b)
  }
  kinds.forEach((n, i) => imp(n, i, true));
  if (s.state === "alert" && s.since < 1.4 && f) {
    q(cx + 11, -8, 4, 8, "#ff6a4a");
    q(cx + 11, 2, 4, 3, "#ff6a4a")
  }
  if (s.state === "mended" && s.since < 3)
    for (let i = 0; i < 14; i++) {
      const a = s.since * .5 + rnd(i, 7) * .3;
      if (a < 1)
        q(6 + rnd(i, 3) * 68, 10 + a * 34 - rnd(i, 5) * 14, 2, 2, ["#f2c14e", "#8fe07a", "#7fc4e8", "#f4a6c0"][i % 4])
    }
  if (s.state === "mended" && s.since >= .2) {
    q(7, 7, 2, 2, "#8fe07a");
    q(9, 9, 2, 2, "#8fe07a");
    q(11, 5, 2, 4, "#8fe07a");
    q(13, 2, 2, 4, "#8fe07a")
  }
}

/* over a busy hero's head; on a small card, because the dark cabinet stands right behind them */
const card = q => {
  q(1, -2, 14, 15, "#2b2b30");
  q(0, -1, 16, 13, "#2b2b30");
  q(1, -1, 14, 13, "#fdf3cf")
};
Object.assign(SIGN, {
  "looking into the dev box"(c, X, Y, f) {
    card(pen(c, X, Y));
    const q = pen(c, X + (f ? 1 : 0), Y);
    q(4, 0, 5, 1, "#6d7686");
    q(3, 1, 1, 5, "#6d7686");
    q(9, 1, 1, 5, "#6d7686");
    q(4, 6, 5, 1, "#6d7686");
    q(4, 1, 5, 5, "rgba(143,208,232,.75)");
    q(5, 2, 2, 1, "#fff");
    q(9, 7, 2, 2, "#7a5230");
    q(11, 9, 2, 2, "#7a5230")
  },
  "reading at the dev box"(c, X, Y, f) {
    const q = pen(c, X, Y);
    card(q);
    q(3, 0, 10, 1, "#d9c48c");
    q(3, 10, 10, 1, "#d9c48c");
    for (let i = 0; i < 3; i++)
      q(5, 2 + i * 2, 6 - i % 2 * 2, 1, i === (f ? 1 : 2) ? "#d9534f" : "#9c8a68")
  },
  "mending the dev box"(c, X, Y, f) {
    card(pen(c, X, Y));
    const q = pen(c, X, Y - (f ? 1 : 0));
    q(3, 0, 2, 3, "#7d8695");
    q(7, 0, 2, 3, "#7d8695");
    q(3, 2, 6, 3, "#7d8695");
    q(5, 5, 2, 3, "#5f6775");
    q(5, 8, 2, 4, "#d9534f");
    if (f) {
      q(11, 2, 2, 1, "#f2c14e");
      q(10, 5, 2, 1, "#f2c14e")
    }
  }
});
