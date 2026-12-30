"use strict";
/* The end of a world, as the watch page shows it: the signs in the sky while the heroes warn everyone, the shelter that
   fits what is coming (it stands on the home screen, east of the camp), and the strike itself. The state's "doom" says
   which kind and how far it is; everything here follows from that and the clock. Each kind has three drawings:
   its shelter, its signs and its strike. */
const DOOM_AT = [14, 9], DOOM_STRIKE = 14;
const DOOM = {
  flood: {
    tint: "40,80,150",
    shelter(c, X, Y, shut) {
      R(c, X + 4, Y + 30, 72, 12, "#6b4423");
      R(c, X + 10, Y + 42, 60, 4, "#4f3119");
      R(c, X, Y + 26, 80, 5, "#8a5a2f");
      R(c, X + 20, Y + 10, 40, 17, "#a3703c");
      R(c, X + 16, Y + 6, 48, 5, "#5a3a1e");
      R(c, X + 36, Y + 15, 8, 12, shut ? "#4f3119" : "#1d140c");
      for (let i = 0; i < 6; i++)
        R(c, X + 8 + i * 12, Y + 33, 6, 2, "#4f3119");
      R(c, X + 39, Y - 8, 2, 14, "#3b2a18");
      R(c, X + 41, Y - 8, 12, 7, "#e9dfc3")
    },
    signs(c, a, t) {
      for (let i = 0; i < 40 + 160 * a; i++) {
        const x = (rnd(i, 7) * PW + t * 90) % PW, y = (rnd(i, 3) * PH + t * (420 + 200 * rnd(i, 5))) % PH;
        R(c, x | 0, y | 0, 1, 7, "rgba(170,205,240,.55)")
      }
      const h = 26 * a;  // the river is already over its banks at the bottom of the picture
      R(c, 0, PH - h, PW, h, "rgba(47,111,158,.7)")
    },
    strike(c, p, t) {
      const h = PH * Math.min(1, p * 1.25);
      R(c, 0, PH - h, PW, h, "rgba(38,96,146,.93)");
      for (let x = 0; x < PW; x += 8)
        R(c, x, PH - h - 2 + Math.sin(t * 3 + x / 22) * 3 | 0, 8, 4, "#a5d3ee")
    }
  },
  fire: {
    tint: "190,80,20",
    shelter(c, X, Y, shut) {
      R(c, X + 6, Y + 14, 68, 34, "#6f7479");
      R(c, X + 14, Y + 6, 52, 10, "#868c91");
      R(c, X + 24, Y, 30, 8, "#9aa0a5");
      R(c, X + 28, Y + 22, 24, 26, shut ? "#4a4e52" : "#15181b");
      R(c, X + 24, Y + 20, 32, 3, "#565b60");
      R(c, X + 60, Y + 16, 3, 32, "#5fa3cc");
      R(c, X + 54, Y + 44, 16, 4, "#5fa3cc")
    },
    signs(c, a, t) {
      R(c, 0, 0, PW, 30 + 50 * a, `rgba(60,52,48,${(.35 + .4 * a).toFixed(2)})`);
      for (let i = 0; i < 20 + 70 * a; i++) {
        const x = PW - (rnd(i, 2) * PW + t * (60 + 80 * rnd(i, 9))) % PW, y = PH - (rnd(i, 4) * PH + t * 50) % PH;
        R(c, x | 0, y | 0, 2, 2, i % 3 ? "#ffb347" : "#ff6a2a")
      }
      R(c, PW - 10 * a, 0, 10 * a, PH, "rgba(255,120,30,.6)")
    },
    strike(c, p, t) {
      const w = PW * Math.min(1, p * 1.3);
      R(c, PW - w, 0, w, PH, "rgba(120,26,10,.92)");
      for (let y = 0; y < PH; y += 6) {
        const l = 26 + 22 * Math.sin(t * 9 + y / 9) + 14 * rnd(y, t * 8 | 0);
        R(c, PW - w - l, y, l, 6, y % 12 ? "#ff7a1a" : "#ffd25a")
      }
    }
  },
  sky: {
    tint: "24,34,70",
    shelter(c, X, Y, shut) {
      R(c, X + 4, Y + 28, 72, 20, "#5e4a2c");
      R(c, X + 14, Y + 20, 52, 10, "#6d5733");
      R(c, X + 22, Y + 14, 36, 8, "#57a04a");
      R(c, X + 30, Y + 28, 20, 20, shut ? "#3f321d" : "#120e08");
      R(c, X + 28, Y + 26, 24, 3, "#3f321d");
      [[10, 24], [62, 26], [18, 36], [56, 38]].forEach(([x, y]) => R(c, X + x, Y + y, 10, 2, "#3b2a18"))
    },
    signs(c, a, t) {
      for (let i = 0; i < 3; i++) {
        const x = PW * (.2 + .3 * i) + Math.sin(t * .8 + i * 2) * 40, y = 22 + 46 * a + Math.sin(t * 1.3 + i) * 6;
        c.fillStyle = "rgba(150,255,210,.22)";
        c.beginPath();
        c.arc(x, y, 34, 0, 7);
        c.fill();
        R(c, x - 18 | 0, y - 3 | 0, 36, 6, "#8f9aa8");
        R(c, x - 8 | 0, y - 8 | 0, 16, 6, "#c9f5e6");
        for (let k = 0; k < 4; k++)
          R(c, x - 15 + k * 9 | 0, y + 3 | 0, 3, 2, (t * 4 + k | 0) % 2 ? "#ffe66b" : "#4de0a8")
      }
    },
    strike(c, p, t) {
      R(c, 0, 0, PW, PH, `rgba(10,20,40,${(.5 + .45 * p).toFixed(2)})`);
      for (let i = 0; i < 4; i++) {
        const x = (PW * (i / 4) + t * 120 * (i % 2 ? 1 : -1.3) + PW * 4) % PW;
        R(c, x - 14 | 0, 0, 28, PH, "rgba(150,255,210,.5)");
        R(c, x - 4 | 0, 0, 8, PH, "rgba(235,255,245,.85)")
      }
    }
  },
  riders: {
    tint: "120,90,50",
    shelter(c, X, Y, shut) {
      R(c, X, Y + 30, 80, 18, "#5c8a44");
      R(c, X + 8, Y + 22, 64, 10, "#6a9a4e");
      for (let i = 0; i < 11; i++) {
        R(c, X + 9 + i * 6, Y + 6 + (i % 2) * 2, 4, 20, "#7a5630");
        R(c, X + 10 + i * 6, Y + 3 + (i % 2) * 2, 2, 3, "#9a7242")
      }
      R(c, X + 33, Y + 12, 14, 16, shut ? "#5a3e22" : "#1d140c");
      R(c, X + 39, Y - 6, 2, 12, "#3b2a18");
      R(c, X + 41, Y - 6, 10, 6, "#c94f3a")
    },
    signs(c, a, t) {
      R(c, 0, PH * .55, PW * (.25 + .5 * a), PH * .45, `rgba(170,140,95,${(.25 + .35 * a).toFixed(2)})`);
      for (let i = 0; i < 6 + 14 * a; i++) {
        const x = ((rnd(i, 1) * .3 * PW + t * 12) % (PW * .3 + 60 * a)) | 0, y = PH * .6 + rnd(i, 6) * PH * .35 | 0;
        R(c, x, y, 7, 4, "#2a2018");
        R(c, x + 5, y - 3, 3, 3, "#2a2018");
        R(c, x + 2, y - 5, 2, 5, "#5a3a22")
      }
    },
    strike(c, p, t) {
      R(c, 0, 0, PW, PH, `rgba(140,112,72,${(.35 + .5 * p).toFixed(2)})`);
      for (let i = 0; i < 70; i++) {
        const x = ((rnd(i, 1) * PW + t * (150 + 90 * rnd(i, 8))) % (PW + 40)) - 20 | 0,
              y = 20 + rnd(i, 6) * (PH - 40) + Math.abs(Math.sin(t * 10 + i)) * -4 | 0;
        R(c, x, y, 12, 6, "#241a12");
        R(c, x + 9, y - 4, 5, 5, "#241a12");
        R(c, x + 3, y - 8, 4, 8, "#6a2f22");
        R(c, x - 8, y + 4, 8, 2, "rgba(200,175,130,.7)")
      }
    }
  },
  blast: {
    tint: "150,30,30",
    shelter(c, X, Y, shut) {
      R(c, X + 2, Y + 20, 76, 28, "#74787d");
      R(c, X + 8, Y + 14, 64, 8, "#8b9096");
      R(c, X + 26, Y + 24, 28, 24, "#3c4046");
      R(c, X + 28, Y + 26, 24, 22, shut ? "#5d636b" : "#0f1113");
      shut && R(c, X + 38, Y + 34, 4, 6, "#d9b13b");
      [[10, 28], [60, 28], [10, 40], [60, 40]].forEach(([x, y]) => R(c, X + x, Y + y, 8, 3, "#5d636b"));
      R(c, X + 34, Y + 6, 12, 8, "#d9b13b");
      R(c, X + 38, Y + 8, 4, 4, "#1c1c1c")
    },
    signs(c, a, t) {
      const b = .5 + .5 * Math.sin(t * 5);
      const q = c.createRadialGradient(PW / 2, PH / 2, PH * .3, PW / 2, PH / 2, PW * .62);
      q.addColorStop(0, "rgba(200,30,30,0)");
      q.addColorStop(1, `rgba(200,30,30,${(.25 + .45 * a * b).toFixed(2)})`);
      c.fillStyle = q;
      c.fillRect(0, 0, PW, PH)
    },
    strike(c, p) {
      if (p < .18)
        return R(c, 0, 0, PW, PH, `rgba(255,255,240,${Math.min(1, p / .08).toFixed(2)})`);
      const r = (p - .18) / .82;
      R(c, 0, 0, PW, PH, `rgba(${255 - 150 * r | 0},${240 - 160 * r | 0},${220 - 150 * r | 0},.94)`);
      c.fillStyle = `rgba(255,150,40,${(.9 * (1 - r)).toFixed(2)})`;
      c.beginPath();
      c.arc(PW / 2, PH * .62, 40 + 420 * r, 0, 7);
      c.fill();
      R(c, PW / 2 - 14, PH * .62 - 150 * Math.min(1, r * 2), 28, 150 * Math.min(1, r * 2), "rgba(90,80,76,.85)");
      R(c, PW / 2 - 60, PH * .62 - 150 * Math.min(1, r * 2) - 26, 120, 34, "rgba(110,98,92,.9)")
    }
  },
  winter: {
    tint: "170,200,230",
    shelter(c, X, Y, shut) {
      R(c, X + 6, Y + 24, 68, 24, "#e8f1f7");
      R(c, X + 14, Y + 14, 52, 12, "#f4f9fc");
      R(c, X + 24, Y + 8, 32, 8, "#ffffff");
      for (let i = 0; i < 5; i++)
        R(c, X + 8 + i * 14, Y + 34, 12, 1, "#b9cfdd");
      R(c, X + 14, Y + 24, 52, 1, "#b9cfdd");
      R(c, X + 32, Y + 30, 16, 18, shut ? "#cfe0ea" : "#1b2731");
      R(c, X + 30, Y + 28, 20, 3, "#cfe0ea")
    },
    signs(c, a, t) {
      for (let i = 0; i < 50 + 200 * a; i++) {
        const x = (rnd(i, 7) * PW + Math.sin(t + i) * 14 + t * 20) % PW,
              y = (rnd(i, 3) * PH + t * (40 + 60 * rnd(i, 5))) % PH;
        R(c, x | 0, y | 0, 2, 2, "#ffffff")
      }
    },
    strike(c, p, t) {
      const e = Math.min(1, p * 1.2), w = PW / 2 * e, h = PH / 2 * e;
      c.fillStyle = "rgba(226,240,250,.95)";
      c.fillRect(0, 0, PW, h);
      c.fillRect(0, PH - h, PW, h);
      c.fillRect(0, 0, w, PH);
      c.fillRect(PW - w, 0, w, PH);
      for (let i = 0; i < 120; i++)
        R(c, (rnd(i, 7) * PW + t * 160) % PW | 0, (rnd(i, 3) * PH + t * 90) % PH | 0, 3, 2, "#ffffff")
    }
  }
};
/* the shelter, into a screen that is being drawn: only the home screen has it */
function doomShelter(c, D, home) {
  if (!D || !home || !DOOM[D.kind])
    return;
  const X = DOOM_AT[0] * T, Y = DOOM_AT[1] * T;
  R(c, X + 6, Y + 46, 70, 4, "rgba(0,0,0,.25)");
  DOOM[D.kind].shelter(c, X, Y, D.stage !== "warn")
}
/* over the finished picture, whatever screen is on view */
function doomSky(c, D, now, quiet) {
  const K = D && DOOM[D.kind];
  if (!K)
    return;
  const t = quiet ? 0 : now, a = Math.max(0, Math.min(1, (now - D.t) / Math.max(1, D.until - D.t)));
  if (D.stage === "warn" || D.stage === "shelter") {
    const s = D.stage === "shelter" ? 1 : a;
    R(c, 0, 0, PW, PH, `rgba(${K.tint},${(.12 + .3 * s).toFixed(2)})`);
    quiet || K.signs(c, s, t)
  } else {
    const p = D.stage === "over" ? 1 : Math.max(0, Math.min(1, (now - D.struck) / DOOM_STRIKE));
    R(c, 0, 0, PW, PH, `rgba(${K.tint},.42)`);
    K.strike(c, quiet ? 1 : p, t);
    if (D.stage === "over" || p > .85)
      R(c, 0, 0, PW, PH, `rgba(8,10,12,${D.stage === "over" ? .92 : ((p - .85) / .15 * .9).toFixed(2)})`)
  }
}
/* the line over the picture */
function doomWords(D) {
  return !D              ? "" :
      D.stage === "warn" ? `${D.coming}. Seek shelter: ${D.where}!` :
      D.stage === "shelter" ? `Everyone is in ${D.where}.` :
      D.stage === "strike" ? `World ${D.n} is ending.` :
                             `World ${D.n} has ended. A new one begins.`
}
/* over a hero's head: the hand bell they ring while they warn, and the roof they are under */
Object.assign(SIGN, {
  warning(c, X, Y, f) {
    R(c, X + 7, Y, 2, 2, "#8f5a2b");
    R(c, X + 5 + f, Y + 2, 6, 4, "#f2c14e");
    R(c, X + 4 + f, Y + 6, 8, 1, "#d99a2b");
    R(c, X + 7 + 2 * f, Y + 7, 2, 2, "#8f5a2b");
    R(c, X + (f ? 13 : 1), Y + 2, 1, 3, "#fdf3cf")
  },
  sheltering(c, X, Y) {
    R(c, X + 7, Y + 1, 2, 1, "#8f5a2b");
    R(c, X + 5, Y + 2, 6, 1, "#8f5a2b");
    R(c, X + 3, Y + 3, 10, 1, "#8f5a2b");
    R(c, X + 4, Y + 4, 8, 5, "#fdf3cf");
    R(c, X + 7, Y + 6, 2, 3, "#5a3a1e")
  }
});
