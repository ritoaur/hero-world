"use strict";
/* The Desk's part "Settings": every setting with what it does, a checked way to change config.json, and a new start of
   the game at a calm moment. Uses $, el and api of desk.js. All text goes on the page as text, never as HTML. */
const Settings = (() => {
  let S = null, timer = 0, note = "", bad = "", busy = false, born = 0, away = false, on = false;
  const edits = new Map(), wrong = new Map();
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b), inside = f => f.name.includes(".");
  const fields = () => S.groups.flatMap(g => g.fields), by = n => fields().find(f => f.name === n);
  const shown = (f, v) => f.kind === "list" ? Array.isArray(v) ? v.join("\n") :
          v == null                                            ? "" :
                                                                 JSON.stringify(v) :
      f.kind === "json"                     ? v == null ? "" : JSON.stringify(v, null, 2) :
      v == null                             ? "" :
                                              String(v);
  function read(f, c) {
    if (f.kind === "bool")
      return c.checked;
    const t = c.value.trim();
    if (f.kind === "text")
      return t;
    if (f.kind === "list")
      return t.split("\n").map(x => x.trim()).filter(Boolean);
    if (f.kind === "json") {
      if (!t || t === "null") {
        if (f.delivered === null || inside(f))
          return null;
        return {}
      }
      let v;
      try {
        v = JSON.parse(t)
      } catch {
        throw Error("This is not JSON yet.")
      }
      if (!v || typeof v !== "object" || Array.isArray(v))
        throw Error("A JSON object, in braces.");
      return v
    }
    if (!t) {
      if (inside(f))
        return null;
      throw Error("A number.")
    }
    const n = Number(t);
    if (!Number.isFinite(n) || f.kind === "int" && !Number.isInteger(n))
      throw Error(f.kind === "int" ? "A whole number." : "A number.");
    return n
  }
  const said = v => v === "" || v == null || same(v, []) || same(v, {}) ? "empty" :
      typeof v === "boolean"                                            ? v ? "yes" : "no" :
      typeof v === "object"                                             ? JSON.stringify(v) :
                                                                          String(v);
  function state(f) {
    if (wrong.has(f.name))
      return ["bad", wrong.get(f.name)];
    if (edits.has(f.name))
      return ["new", "Changed here, not saved yet."];
    if (f.waits)
      return ["waits", "In config.json. The game uses it after its next start."];
    if (f.lock === "secret")
      return ["", f.set ? "Set." : "Not set."];
    return [
      "",
      f.set && !same(f.value, f.delivered) ? "Set. As delivered: " + said(f.delivered).slice(0, 80) + "." :
                                             "As delivered."
    ]
  }
  function control(f, line) {
    let c;
    if (f.lock === "secret") {
      c = el("input");
      c.value = f.set ? "\u2022\u2022\u2022\u2022\u2022\u2022" : "";
      c.disabled = true;
      return c
    }
    if (f.kind === "bool") {
      c = el("input");
      c.type = "checkbox";
      c.checked = f.value === true
    } else if (f.kind === "list" || f.kind === "json") {
      c = el("textarea");
      c.value = shown(f, f.value);
      c.rows = Math.min(14, Math.max(2, c.value.split("\n").length));
      c.spellcheck = false
    } else {
      c = el("input");
      c.value = shown(f, f.value);
      c.spellcheck = false;
      if (f.kind !== "text")
        c.inputMode = "decimal";
      if (f.choices && f.choices.length) {
        const d = el("datalist");
        d.id = "set-list-" + f.name;
        d.append(...f.choices.map(x => {
          const o = el("option");
          o.value = x;
          return o
        }));
        c.setAttribute("list", d.id);
        line.append(d)
      }
    }
    c.id = "set-" + f.name;
    c.disabled = !!f.lock;
    c.oninput = c.onchange = () => {
      if (!c.isConnected)
        return;  // a field that was drawn anew: the old one says nothing any more
      wrong.delete(f.name);
      edits.delete(f.name);
      try {
        const v = read(f, c);
        if (!same(v, f.value) && !(v === null && same(f.value, f.delivered)))
          edits.set(f.name, v)
      } catch (x) {
        wrong.set(f.name, x.message)
      }
      note = bad = "";
      mark(f, line);
      bar()
    };
    return c
  }
  function mark(f, line) {
    const [cls, text] = state(f), s = line.querySelector(".set-state");
    s.className = "set-state " + cls;
    s.textContent = text
  }
  function row(f) {
    const line = el("div", "set-row" + (f.lock ? " locked" : "")), what = el("div"), how = el("div");
    const name = el("label", "", f.name);
    name.htmlFor = "set-" + f.name;
    what.append(name, el("p", "hint", f.help));
    if (f.why && f.lock !== "view")
      what.append(el("p", "hint set-why", f.why));
    how.append(el("p", "set-state"));
    line.append(what, how);
    how.prepend(control(f, how));
    mark(f, line);
    return line
  }
  function draw() {
    edits.clear();
    wrong.clear();
    const box = $("settings"), y = scrollY;
    const parts = S.groups.filter(g => g.fields.length).map(g => {
      const s = el("section", "card");
      s.append(el("h2", "", g.name), ...g.fields.map(row));
      return s
    });
    const b = el("div", "set-bar");
    b.id = "set-bar";
    b.setAttribute("role", "status");
    const top = el(
        "p", "hint mid",
        "Every setting of the game, as config.json has it. A change is checked and written to the file; the game uses it after its next start. " +
            (S.mode === "all" ? "" :
                                "What is marked \"File only\" is changed in config.json itself" +
                     (S.mode === "edit" ? "; \"desk_settings\": \"all\" there opens all but the keys here." : ".")));
    box.replaceChildren(top, ...parts, b);
    bar();
    scrollTo(0, y)
  }
  const button = (text, f, cls) => {
    const b = el("button", cls || "", text);
    b.type = "button";
    b.disabled = busy;
    b.onclick = f;
    return b
  };
  function bar() {
    const b = $("set-bar");
    if (!b)
      return;
    const say = el("p"), acts = el("div", "set-acts"), n = edits.size, r = S.restart.state;
    if (away)
      say.textContent = "The game is starting anew. This page comes back by itself.";
    else if (S.mode === "view")
      say.textContent = "This page only shows: \"desk_settings\" in config.json is \"view\".";
    else if (wrong.size)
      say.textContent = "One field cannot be read yet: " + [...wrong.keys()].join(", ") + ".";
    else if (n) {
      say.textContent = (n === 1 ? "1 change" : n + " changes") + " not saved: " + [...edits.keys()].join(", ") + ".";
      acts.append(button("Save to config.json", save, "go"), button("Discard", draw))
    } else if (r !== "idle") {
      say.textContent = "Waiting for a calm moment" + (S.restart.why ? " (now " + S.restart.why + ")" : "") +
          ". Then the game starts anew.";
      acts.append(button("Do not restart", () => restart(true)))
    } else if (S.waits.length) {
      say.textContent = "config.json differs from what the game runs with: " + S.waits.join(", ") + ".";
      acts.append(button("Restart at a calm moment", () => restart(false), "go"))
    } else
      say.textContent = note || "The game runs with these settings.";
    if (note && (n || r !== "idle" || S.waits.length) && !away)
      say.textContent = note + " " + say.textContent;
    b.replaceChildren(say, acts);
    if (bad)
      b.append(el("p", "err", bad))
  }
  function take(s) {
    if (born && s.born !== born)
      note = "The game started anew.";
    born = s.born;
    away = false;
    const fresh = !S || !same(S.groups, s.groups) || !same(S.mode, s.mode);
    S = s;
    if (fresh && !edits.size && !wrong.size)
      draw();
    else
      bar();
    clearTimeout(timer);
    if (on && S.restart.state !== "idle")
      timer = setTimeout(get, 3000)
  }
  async function get() {
    clearTimeout(timer);
    try {
      take(await api("settings"))
    } catch (x) {
      if (S && S.restart.state !== "idle") {
        away = true;
        bar();
        timer = setTimeout(get, 2000)
      } else if (!S)
        $("settings").replaceChildren(el("p", "err", x.message))
    }
  }
  async function save() {
    busy = true;
    bad = note = "";
    bar();
    try {
      const s = await api("settings", {set: Object.fromEntries(edits)});
      edits.clear();
      note = s.saved ? "Saved to config.json." : "Nothing had to be written.";
      S = null;
      busy = false;
      take(s)
    } catch (x) {
      busy = false;
      bad = x.message;
      bar()
    }
  }
  async function restart(cancel) {
    busy = true;
    bad = note = "";
    bar();
    try {
      const s = await api("restart", cancel ? {cancel: true} : {});
      busy = false;
      take(s)
    } catch (x) {
      busy = false;
      bad = x.message;
      bar()
    }
  }
  return {
    /* desk.js calls this when a part is opened and at every beat of the page. What you typed is never drawn over. */
    beat(now) {
      if (now && !on && !edits.size && !wrong.size)
        get();
      on = now;
      if (!now)
        clearTimeout(timer)
    }
  }
})();
