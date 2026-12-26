"use strict";
/* The Desk's part "Dev box": the drills, one of them step by step, and your mark. Uses $, el and api of desk.js. All text goes on the page as text, never as HTML. */
const Drills = (() => {
  const FAULT = {
    stopped: "A program stopped",
    spelling: "Spelling mistake",
    address: "Wrong address",
    password: "New password",
    port: "Port taken",
    disk: "Disk full",
    rights: "File may not be read",
    certificate: "Certificate ran out",
    hang: "Worker hangs",
    two: "Two at once"
  };
  const MARK = {"all good": "All good", "wrong turn": "Wrong turn", "not usable": "Not usable"};
  const SHOW = {all: "All", open: "To look at", done: "Marked"};
  let L = null, D = null, run = "", which = "all", at = 0, asking = false, trouble = "", turn = 0, shown = false,
      back = 0;
  const day = t =>
      new Date(t * 1000).toLocaleString([], {day: "numeric", month: "short", hour: "2-digit", minute: "2-digit"});
  const steps = n => n + (n === 1 ? " step" : " steps"),
        played = d => d.result === "mended" || d.result === "not mended", todo = d => played(d) && !d.kind;
  const mine = () => L.drills.filter(d => d.run === run);
  const button = (text, f, cls) => {
    const b = el("button", cls || "", text);
    b.type = "button";
    b.onclick = f;
    return b
  };
  const option = (v, text) => {
    const o = el("option", "", text || v);
    o.value = v;
    return o
  };
  const field = (id, text, input) => {
    const l = el("label", "", text), d = el("div");
    l.htmlFor = input.id = id;
    d.append(l, input);
    return d
  };

  async function load() {
    if (asking)
      return;
    asking = true;
    at = Date.now();
    try {
      L = await api("drills");
      trouble = "";
      if (!run)
        run = L.drills.some(d => d.run === "live") || !L.drills.length ? "live" : "trial"
    } catch (x) {
      trouble = x.message
    }
    asking = false;
    if (!D)
      draw()
  }
  async function look(id) {
    if (!D)
      back = scrollY;
    try {
      D = await api("drill/" + id);
      trouble = "";
      turn = D.mark && D.mark.n || 0;
      shown = !!D.mark
    } catch (x) {
      trouble = x.message
    }
    draw();
    scrollTo(0, 0);
    const h = $("drill-h");
    if (h)
      h.focus()
  }
  /* refused: what to do with the reason. The form keeps what was typed and says it there */
  async function mark(b, next, refused) {
    const id = D.id;
    try {
      await api("mark", {id, ...b});
      trouble = "";
      await load();
      const more = b.kind && next && mine().find(d => todo(d) && d.id !== id);
      if (more)
        return look(more.id);
      if (b.kind)
        return leave();
      return look(id)
    } catch (x) {
      if (refused)
        return refused(x.message);
      trouble = x.message;
      draw()
    }
  }
  function leave() {
    D = null;
    draw();
    scrollTo(0, back)
  }

  /* ---- the list ---- */
  function chips(name, all, now, set) {
    const c = el("div", "chips");
    c.setAttribute("role", "group");
    c.setAttribute("aria-label", name);
    c.append(...Object.entries(all).map(([k, text]) => {
      const b = button(text, () => {
        set(k);
        draw()
      }, k === now ? "on" : "");
      b.setAttribute("aria-pressed", k === now);
      return b
    }));
    return c
  }
  function tally(rows) {
    const t = {};
    for (const d of rows)
      if (played(d)) {
        const x = t[d.fault] = t[d.fault] || {n: 0, ok: 0, steps: 0};
        x.n++;
        x.ok += d.result === "mended";
        x.steps += d.steps
      }
    const c = el("section", "card"), b = el("table", "tally"), h = el("tr");
    c.append(el("h2", "", "How they do, by kind of fault"), b);
    h.append(...["Fault", "Mended", "Steps, average"].map(x => {
      const c = el("th", "", x);
      c.scope = "col";
      return c
    }));
    b.append(
        h,
        ...Object.entries(t)
            .sort((x, y) => x[1].ok / x[1].n - y[1].ok / y[1].n || y[1].steps / y[1].n - x[1].steps / x[1].n)
            .map(([k, x]) => {
              const r = el("tr"), m = el("td"), bar = el("span", "bar"), fill = el("i");
              fill.style.width = 100 * x.ok / x.n + "%";
              bar.append(fill);
              bar.setAttribute("aria-hidden", "true");
              m.append(bar, el("span", "", `${x.ok} of ${x.n}`));
              const name = el("th", "", FAULT[k] || k);
              name.scope = "row";
              r.append(name, m, el("td", "", (x.steps / x.n).toFixed(1).replace(".0", "")));
              return r
            }));
    return c
  }
  function files(rows) {
    const c = el("section", "card"), n = k => rows.filter(k).length, u = el("ul", "files");
    c.append(
        el("h2", "", "Take them out"),
        el("p", "hint", "One line of JSON for each example. Nothing goes back to the heroes by itself."), u);
    const good = n(d => d.kind === "all good" || d.kind === "wrong turn" && d.n > 1),
          better = n(d => d.kind === "wrong turn");
    for (const [k, name, text, on] of [
             ["good", "Good steps", `what they did right, from ${good} marked drill${good === 1 ? "" : "s"}`, good],
             [
               "better", "Your corrections", `your better moves, from ${better} wrong turn${better === 1 ? "" : "s"}`,
               better
             ],
             ["everything", "Everything", `all ${rows.length} drills with every step and your marks`, rows.length]]) {
      const i = el("li"), a = el(on ? "a" : "b", "", name);
      if (on) {
        a.href = `/desk/api/drillfile/${run}-${k}.jsonl`;
        a.download = `drills-${run}-${k}.jsonl`
      }
      i.append(a, el("span", "", text));
      u.append(i)
    }
    return c
  }
  function list() {
    const rows = mine(), left = rows.filter(todo), late = rows.filter(d => d.t > Date.now() / 1e3 - 7 * 86400),
          week = late.filter(played), alone = late.filter(d => d.result === "nobody came").length, out = [];
    const bar = el("div", "drillbar");
    bar.append(
        chips("Which drills", {live: "Live", trial: "Trial"}, run, k => run = k),
        chips("Marked or not", SHOW, which, k => which = k));
    out.push(
        el("p", "mid sum",
           rows.length ?
               `Last 7 days: ${week.length} drill${week.length === 1 ? "" : "s"}, ${
                   week.filter(d => d.result === "mended").length} mended. ${
                   alone ? `Nobody came ${alone === 1 ? "once" : alone + " times"}. ` :
                           ""}${left.length ? left.length + " to look at." : "All looked at."}` :
               run === "live" ?
               "No live drill yet. The imps come out at random times, about three a day while the practice machine is on." :
                           "No trial drill is stored."),
        bar);
    if (!rows.length)
      return out;
    const now = rows.filter(d => which === "all" || (which === "open" ? todo(d) : d.kind)), u = el("ul", "drills");
    u.append(...now.map(d => {
      const i = el("li"), b = button("", () => look(d.id)), r = d.result || "going on";
      b.append(
          el("span", "when", day(d.t)), el("b", "", FAULT[d.fault] || d.fault),
          el("span",
             "res " +
                 (r === "mended"         ? "ok" :
                      r === "not mended" ? "bad" :
                                           ""),
             r),
          el("span", "len", d.steps ? steps(d.steps) : ""),
          el("span", "tag" + (todo(d) ? " do" : ""),
             d.kind      ? MARK[d.kind] :
                 todo(d) ? "To look at" :
                           ""));
      i.append(b);
      return i
    }));
    if (!now.length)
      u.append(el("li", "none", which === "open" ? "Nothing left to look at." : "Nothing is marked yet."));
    const side = el("div", "side"), two = el("div", "drillcols");
    side.append(tally(rows), files(rows));
    two.append(u, side);
    return [...out, two]
  }

  /* ---- one drill ---- */
  function cause() {
    const c = el("div", "cause");
    if (!D.cause)
      return c.append(el("p", "hint", "What was really broken was not written down for this drill.")), c;
    if (!shown) {
      c.append(button("Show what was really broken", () => {
                 shown = true;
                 draw();
                 $("cause").focus()
               }), el("span", "hint", "Or find it yourself first."));
      return c
    }
    const u = el("ul");
    u.id = "cause";
    u.tabIndex = -1;
    for (const x of D.cause.split("\n")) {
      const [what, how] = x.split(". Mended by: "), i = el("li");
      i.append(el("b", "", what[0].toUpperCase() + what.slice(1) + "."));
      if (how)
        i.append(el("span", "", "What mends it: " + how + "."));
      u.append(i)
    }
    c.append(el("h3", "", "Really broken"), u);
    return c
  }
  function form(s) {
    const f = el("form", "turn"), m = D.mark && D.mark.n === s.n ? D.mark : {}, d = m.detail || {}, move = el("select"),
          set = el("select"), value = el("input"), file = el("select"), note = el("textarea");
    move.append(option("", "I don't know, leave it open"), ...L.moves.map(x => option(x)));
    move.value = m.better || "";
    set.append(...L.settings.map(x => option(x)));
    file.append(...L.files.map(x => option(x)));
    if (d.setting)
      set.value = d.setting;
    if (d.file)
      file.value = d.file;
    value.value = d.value || "";
    value.maxLength = 40;
    value.autocomplete = "off";
    value.spellcheck = false;
    note.value = m.note || "";
    note.maxLength = 600;
    note.rows = 2;
    const which = el("div", "two"), files = field("t-file", "Which file", file);
    which.append(field("t-set", "Which setting", set), field("t-value", "What it should be", value));
    const fit = () => {
      which.hidden = move.value !== "change a setting";
      value.required = !which.hidden;
      files.hidden = move.value !== "make a file readable again"
    };
    move.onchange = fit;
    fit();
    const acts = el("div", "acts"), save = el("button", "", "Save");
    acts.append(save, button("Cancel", () => {
                  turn = D.mark && D.mark.n || 0;
                  draw()
                }, "quiet"));
    f.append(
        el("h3", "", "Wrong turn at step " + s.n), field("t-move", `What ${s.hero} should have done`, move), which,
        files, field("t-note", "Why, in your words. It goes into the file as the reason.", note), acts);
    const bad = el("p", "err");
    bad.setAttribute("role", "alert");
    f.append(bad);
    f.onsubmit = e => {
      e.preventDefault();
      save.disabled = true;
      bad.textContent = "";
      mark(
          {
            kind: "wrong turn",
            n: s.n,
            better: move.value,
            note: note.value,
            detail: which.hidden ? files.hidden ? {} : {file: file.value} : {setting: set.value, value: value.value}
          },
          true, why => {
            bad.textContent = why;
            save.disabled = false
          })
    };
    return f
  }
  const problem = () => {
    const p = el("p", "err", trouble);
    p.setAttribute("role", "alert");
    return p
  };
  function step(s) {
    const i =
              el("li",
                 "dstep " + (s.hero === "Fern" ? "fern" : "moss") + (turn && s.n > turn ? " after" : "") +
                     (s.n === turn ? " wrong" : "")),
          h = el("div", "did"), d = s.detail;
    h.append(
        el("span", "n", s.n), el("b", "", s.hero),
        el("span", "",
           s.action +
               (d.setting ? `: ${d.setting} = ${d.value}` :
                    d.file ? ": " + d.file :
                             "")));
    if (s.n !== turn && s.n <= D.steps)
      h.append(button("Wrong turn here", () => {
        turn = s.n;
        trouble = "";
        draw();
        $("t-move").focus({preventScroll: true});
        $("t-move").scrollIntoView({block: "center"})
      }, "here"));
    i.append(h);
    if (s.again)
      i.append(el("p", "again", "Same question, same answer as in step " + s.again));
    i.append(el("pre", "", s.answer));
    if (s.why)
      i.append(el("p", "why", s.why));
    if (s.page)
      i.append(el("p", "page", "A visitor then saw: " + s.page));
    if (s.n === turn)
      i.append(form(s));
    return i
  }
  function one() {
    const h = el("h2", "", FAULT[D.fault] || D.fault), top = el("section", "card dtop"), m = D.mark,
          acts = el("div", "acts"), r = D.result || "going on", o = el("ol", "dsteps");
    h.id = "drill-h";
    h.tabIndex = -1;
    top.append(
        h, el("p", "hint", `${day(D.t)} · ${r} · ${steps(D.steps)} · ${D.model} · box ${D.box}`),
        el("p", "saw", "A visitor saw: " + D.seen), cause());
    if (m) {
      const p = el("p", "has");
      p.append(
          el("b", "", MARK[m.kind] + (m.n ? " at step " + m.n : "")),
          el("span", "",
             m.better ? "Better: " + m.better +
                     (m.detail && m.detail.setting ? `: ${m.detail.setting} = ${m.detail.value}` :
                          m.detail && m.detail.file ? ": " + m.detail.file :
                                                      "") :
                        ""),
          button("Take the mark away", () => mark({kind: ""}), "quiet"));
      top.append(p)
    }
    if (D.did.length && D.result)
      acts.append(
          button("All of it was good", () => mark({kind: "all good"}, true)),
          button("Not usable", () => mark({kind: "not usable"}, true), "quiet"));
    o.append(...D.did.map(step));
    const out = [button("Back to the drills", leave, "quiet back"), top];
    if (trouble)
      out.push(problem());
    return [
      ...out,
      el("p", "hint lead",
         D.result === "nobody came" ?
             "The heroes had other plans, so the imps climbed back in." :
             D.result ?
             "Press “Wrong turn here” at the first step that led them astray. What came before counts as good, what comes after is left out." :
             "This drill is still going on. It can be marked when it has ended."),
      o, acts
    ]
  }

  function draw() {
    const v = $("drills");
    v.replaceChildren(
        ...(D     ? one() :
                L ? [...(trouble ? [problem()] : []), ...list()] :
                    [el("p", "empty mid", trouble || "Fetching the drills…")]))
  }
  /* desk.js calls this when the part is opened and at every beat of the page: a new list once a minute, and never while you look at a drill */
  return {
    beat(on) {
      if (on && !D && Date.now() - at > (trouble ? 15000 : 60000))
        load()
    }
  }
})();
