"use strict";
/* The Desk. All text from files, notes and the model is put on the page as text, never as HTML. */
const $ = i => document.getElementById(i), el = (t, c, x) => {
  const e = document.createElement(t);
  if (c)
    e.className = c;
  if (x != null)
    e.textContent = x;
  return e
};
let tab = "kb", A = null, last = "", timer = 0;
const open = new Set(), notes = {}, hits = {}, busy = new Set();
async function api(path, body, raw) {
  const o = body === undefined ?
      {} :
      {method: "POST", headers: raw || {"Content-Type": "application/json"}, body: raw ? body : JSON.stringify(body)};
  let r;
  try {
    r = await fetch("/desk/api/" + path, o)
  } catch {
    throw Error("The server did not answer. Try again in a moment.")
  }
  const j = await r.json().catch(() => ({}));
  if (r.status === 401) {
    gate();
    throw Error("Sign in first.")
  }
  if (!r.ok)
    throw Error(j.error || "That did not work.");
  return j
}
function gate() {
  $("gate").hidden = false;
  $("desk").hidden = true;
  clearTimeout(timer);
  $("key").focus()
}
$("gate").onsubmit = async e => {
  e.preventDefault();
  $("gate-err").textContent = "";
  try {
    await api("login", {key: $("key").value});
    $("key").value = "";
    load()
  } catch (x) {
    $("gate-err").textContent = x.message
  }
};
async function load() {
  clearTimeout(timer);
  try {
    A = await api("all");
    $("gate").hidden = true;
    $("desk").hidden = false;
    for (const i of open)
      if (A.items.some(x => x.id === i && x.kind !== "task"))
        notes[i] = await api("notes/" + i);
    draw()
  } catch (x) {
    if ($("gate").hidden && !$("desk").hidden) {
      $("trouble").textContent = x.message;
      $("trouble").hidden = false
    }
  }
  if (!$("desk").hidden)
    timer = setTimeout(() => document.hidden ? 0 : load(), 4000)
}
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && !$("desk").hidden)
    load()
});

const num = (n, a, b) => `${n.toLocaleString("en")} ${n === 1 ? a : b || a + "s"}`;
/* ---- giving them something ---- */
const GO = {
  kb: "Create knowledge base",
  research: "Ask the heroes",
  study: "Start the study",
  task: "Give them the task"
};
document.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => {
  tab = b.dataset.tab;
  document.querySelectorAll("[data-tab]").forEach(x => x.setAttribute("aria-selected", x === b));
  document.querySelectorAll("[data-for]").forEach(x => x.hidden = x.dataset.for !== tab);
  $("add-go").textContent = GO[tab];
  $("add-err").textContent = ""
});
$("t-how").onchange = () => {
  $("t-sort").hidden = $("t-how").value !== "sort";
  $("t-write").hidden = $("t-how").value === "sort"
};
const lines = i => $(i).value.split("\n").map(x => x.trim()).filter(Boolean);
$("add").onsubmit = async e => {
  e.preventDefault();
  $("add-err").textContent = "";
  $("add-go").disabled = true;
  const b = {kind: tab, prio: $("prio").value, private: $("private").checked};
  try {
    if (tab === "kb")
      b.title = $("kb-title").value;
    if (tab === "research") {
      b.title = $("q-title").value;
      b.kbs = [...document.querySelectorAll("#q-kbs input:checked")].filter(x => +x.value).map(x => +x.value);
      for (const k of ["arxiv", "data", "elder"])
        b[k] = !!document.querySelector(`#q-kbs input[value=${k}]:checked`)
    }
    if (tab === "study") {
      b.title = $("s-title").value;
      b.questions = +$("s-n").value;
      b.kbs = [...document.querySelectorAll("#s-kbs input:checked")].filter(x => +x.value).map(x => +x.value);
      for (const k of ["arxiv", "data"])
        b[k] = !!document.querySelector(`#s-kbs input[value=${k}]:checked`)
    }
    if (tab === "task") {
      b.title = $("t-title").value;
      b.how = $("t-how").value;
      b.items = lines("t-items");
      if (b.how === "sort") {
        b.boxes = {};
        for (const l of lines("t-boxes")) {
          const i = l.indexOf(":");
          if (i < 1)
            throw Error(`Write each box as name: what belongs in it. This line has no colon: ${l}`);
          b.boxes[l.slice(0, i).trim()] = l.slice(i + 1).trim()
        }
      } else
        b.instruction = $("t-ask").value
    }
    const r = await api("add", b);
    ["kb-title", "q-title", "s-title", "t-title", "t-boxes", "t-ask", "t-items"].forEach(i => $(i).value = "");
    $("s-n").value = 12;
    $("private").checked = false;
    $("prio").value = "free";
    if (tab !== "task")
      open.add(r.id);
    await load()
  } catch (x) {
    $("add-err").textContent = x.message
  }
  $("add-go").disabled = false
};
function bases() {
  $("private-store").hidden = !A.store;
  looks($("q-kbs"), true);
  looks($("s-kbs"), false)
}
function looks(f, chat) {
  const K = A.items.filter(i => i.kind === "kb"),
        k = JSON.stringify([A.arxiv, A.arxiv_live, A.data, A.elder, K.map(i => [i.id, i.title])]);
  if (f.dataset.k === k)
    return;
  f.dataset.k = k;
  const on = new Set([...f.querySelectorAll("input:checked")].map(x => x.value));
  const first = !f.dataset.seen;
  f.dataset.seen = 1;
  const row = (v, name, yes) => {
    const l = el("label", "check"), c = el("input");
    c.type = "checkbox";
    c.value = v;
    c.checked = on.has("" + v) || yes;
    l.append(c, name);
    return l
  };
  f.replaceChildren(
      el("legend", "", "Look in"), ...K.map(i => row(i.id, i.title, first && K.length === 1)),
      ...(A.arxiv ?
              [
                row("arxiv", "Your copy of arXiv", first && !K.length),
                el("p", "hint",
                   A.arxiv_live ?
                       "For papers newer than the copy here, a few search words go to arxiv.org. Private questions never leave this server." :
                       "Only the copy here is searched. Nothing goes online.")
              ] :
              []),
      ...(A.data ?
              [
                row("data", `Your ${num(A.data, "dataset")} here`),
                el("p", "hint", "The heroes pick up to three by name. Name one in your question to be sure it is used.")
              ] :
              []),
      ...(A.elder && chat ?
              [
                row("elder", "Your chat model"),
                el("p", "hint",
                   `Asked only while its card is free, at most ${A.elder.a_day} times a day (${
                       A.elder.left} left). It answers from memory, without sources.`)
              ] :
              []),
      ...(K.length || A.arxiv || A.data || A.elder && chat ?
              [] :
              [el("p", "hint", "There is no knowledge base yet. Create one first.")]))
}

/* ---- what is on the desk ---- */
const kinds = i => {
  const d = i.docs.filter(x => (x.ref || "").startsWith("dataset:")).length, p = i.docs.length - d;
  return [p && num(p, "paper"), d && num(d, "dataset passage")].filter(Boolean).join(" and ")
};
const waits = i => i.elder && !i.elder.text && i.elder.state !== "failed" ? i.elder.state === "doing" ?
                                                                            "asking your chat model now" :
        i.prio === "hold" ? "your chat model is not asked yet" :
                            "your chat model is asked when its card is free" :
                                                                            "";
function status(i) {
  if (i.kind === "task")
    return i.playing ? `On this quest now, ${num(i.left, "line")} to go` :
        i.done ? `Done, ${num(i.items.length, "line")}` :
        i.prio === "hold" ? `Not yet, ${num(i.items.length, "line")}` :
                            `Waiting, ${num(i.items.length, "line")}`;
  if (i.kind === "study") {
    const all = i.questions.length, ch = Object.values(i.chapters).filter(Boolean).length;
    if (i.done)
      return i.agent ? `Done: ${num(ch, "chapter")} and the agent file` : "Done, without an agent file";
    if (!all)
      return i.prio === "hold" ? "Not yet" : "The questions are being drawn up";
    return `${i.answered} of ${num(all, "question")} answered, ${num(ch, "chapter")} written` +
        (i.left ? `, ${num(i.left, "piece")} ${i.prio === "hold" ? "to read, on hold" : "left to read"}` : "")
  }
  if (i.look)
    return i.prio === "hold" ? "To look up, on hold" : "To look up at the camp's computer";
  const p = [];
  if (i.kind === "kb")
    p.push(i.docs.length ? num(i.docs.length, "document") : "Empty: add files or text");
  else if (i.docs.length)
    p.push(kinds(i));
  if (i.left)
    p.push(i.prio === "hold" ? `${num(i.left, "piece")} to read, on hold` : `${num(i.left, "piece")} left to read`);
  else if (i.kind === "research" && i.done) {
    p.length = 0;
    p.push(
        i.docs.length ? `Answered from ${kinds(i)}` :
            i.elder && !i.result && !i.elder.text ? "No answer" :
                                                    "Answered")
  } else if (i.kind === "kb" && i.docs.length)
    p.push("all read");
  if (i.notes.new)
    p.push(`${num(i.notes.new, "note")} to review`);
  if (i.notes.keep)
    p.push(`${i.notes.keep} kept`);
  if (i.failed)
    p.push(`${num(i.failed, "piece")} could not be read`);
  if (waits(i))
    p.push(waits(i));
  const t = p.join(", ");
  return t && t[0].toUpperCase() + t.slice(1)
}
function act(name, f, c) {
  const b = el("button", c, name);
  b.type = "button";
  b.onclick = async () => {
    b.disabled = true;
    try {
      await f()
    } catch (x) {
      $("trouble").textContent = x.message;
      $("trouble").hidden = false;
      b.disabled = false;
      return
    }
    await load()
  };
  return b
}
function item(i) {
  const d = el("article", "item"), t = el("div", "top"), h = el("div");
  d.dataset.id = i.id;
  h.append(el("h2", "", i.title + (i.private ? " (private)" : "")), el("p", "", status(i)));
  const s = el("select");
  s.setAttribute("aria-label", "When: " + i.title);
  [["now", "Now"], ["free", "When free"], ["hold", "Not yet"]].forEach(([v, n]) => {
    const o = el("option", "", n);
    o.value = v;
    o.selected = i.prio === v;
    s.append(o)
  });
  s.onchange = async () => {
    try {
      await api("prio", {id: i.id, prio: s.value})
    } catch (x) {
      $("trouble").textContent = x.message;
      $("trouble").hidden = false
    }
    last = "";
    load()
  };
  t.append(h);
  if (!i.done || i.kind === "kb")
    t.append(s);
  d.append(t);
  const st = i.kind === "study" && i.questions.length,
        all = st        ? 2 * st + 1 :
      i.kind === "task" ? i.items.length :
                          i.left + i.read,
        did = st        ? i.answered + Object.keys(i.chapters).length :
      i.kind === "task" ? i.items.length - i.left :
                          i.read;
  if (all && did < all && !i.look && !i.done) {
    const b = el("div", "bar"), f = el("i");
    f.style.width = 100 * did / all + "%";
    b.append(f);
    d.append(b)
  }
  const a = el("div", "acts"), is = open.has(i.id), o = el("button", "", is ? "Close" : "Open");
  o.type = "button";
  o.setAttribute("aria-expanded", is);
  o.onclick = () => {
    is ? open.delete(i.id) : open.add(i.id);
    last = "";
    load()
  };
  a.append(o);
  if (i.kind === "kb") {
    const l = el("button", "", busy.has(i.id) ? "Adding…" : "Add files"), f = el("input");
    l.type = "button";
    l.disabled = busy.has(i.id);
    f.type = "file";
    f.multiple = true;
    f.hidden = true;
    f.accept = ".txt,.md,.pdf,.docx,.html,.htm,.csv,.tsv,.json,.log,.rst,.tex,.xml,.yaml,.yml";
    l.onclick = () => f.click();
    f.onchange = () => files(i.id, [...f.files]);
    a.append(l, f);
    d.ondragover = e => {
      e.preventDefault();
      d.classList.add("drop")
    };
    d.ondragleave = () => d.classList.remove("drop");
    d.ondrop = e => {
      e.preventDefault();
      d.classList.remove("drop");
      files(i.id, [...e.dataTransfer.files])
    }
  }
  const x = el("button", "", "Delete");
  x.type = "button";
  x.onclick = async () => {
    if (!confirm(`Delete “${i.title}”? Its ${
            i.kind === "kb"        ? "documents and notes" :
                i.kind === "study" ? "questions, notes, chapters and agent file" :
                i.kind === "task"  ? "results" :
                                     "answer and notes"} go too and cannot be brought back.${
            A.store ? " Notes you kept stay in the shared store." : ""}`))
      return;
    try {
      await api("delete", {id: i.id});
      open.delete(i.id)
    } catch (y) {
      $("trouble").textContent = y.message;
      $("trouble").hidden = false
    }
    load()
  };
  a.append(x);
  d.append(a);
  if (is)
    d.append(more(i));
  return d
}
async function files(kb, F) {
  busy.add(kb);
  last = "";
  draw();
  const bad = [];
  for (const f of F) {
    try {
      if (f.size > 2e7)
        throw Error("That file is over 20 MB.");
      await api(
          "upload", f, {"Content-Type": "application/octet-stream", "X-Kb": kb, "X-Name": encodeURIComponent(f.name)})
    } catch (x) {
      bad.push(`${f.name}: ${x.message}`)
    }
  }
  busy.delete(kb);
  open.add(kb);
  last = "";
  await load();
  if (bad.length) {
    $("trouble").textContent = bad.join(" ");
    $("trouble").hidden = false;
    $("trouble").dataset.stay = 1
  }
}
const folds = new Set();
function fold(id, name, on, ...inner) {
  const d = el("details", "paste");
  d.open = on || folds.has(id);
  d.ontoggle = () => d.open ? folds.add(id) : folds.delete(id);
  d.append(el("summary", "", name), ...inner);
  return d
}
function more(i) {
  const m = el("div", "more");
  if (i.kind === "task") {
    const u = el("ul", "res");
    i.items.forEach(r => {
      const l = el("li", r.status === "done" && !r.sure ? "ask" : "");
      l.append(el("span", "", r.text), el("b", "", r.result || ""));
      u.append(l)
    });
    m.append(u);
    return m
  }
  if (i.kind === "study") {
    const file = (name, text) => {
      const a = el("a", "", text);
      a.href = `/desk/api/study/${i.id}/${encodeURIComponent(name)}`;
      a.download = name;
      return a
    };
    if (i.result) {
      m.append(el("div", "paper", i.result));
      if (i.agent)
        m.append(
            file("AGENT.md", "Download the agent file"),
            el("p", "hint",
               "A draft by a model, drawn from the chapters. Nothing uses it by itself: " +
                   "read it, change it, and put what you want of it into the heroes' prompts yourself."))
    }
    if (i.questions.length) {
      const s = el("section"), u = el("ul", "docs"), by = Object.fromEntries(A.items.map(x => [x.id, x]));
      s.append(el("h3", "", "Questions and chapters"));
      i.questions.forEach((c, k) => {
        const q = by[c], l = el("li", "", q ? `${k + 1}. ${q.title}` : `${k + 1}. (deleted)`), f = i.chapters[c];
        if (q)
          l.append(el("small", "", f ? "chapter written" : c in i.chapters ? "no chapter" : status(q) || "waiting"));
        if (f)
          l.append(file(f, "Download"));
        u.append(l)
      });
      s.append(
          u,
          el("p", "hint",
             "The quotes under a chapter's sources are checked to be in the text that was read; the conclusions are not."));
      m.append(s)
    }
  }
  if (i.result && i.kind !== "study") {
    m.append(el("div", "paper", i.result));
    if (i.kind === "research" && i.notes.n)
      m.append(el(
          "p", "hint", "A draft by a small model. The quotes are checked to be in the text; the conclusions are not."))
  }
  if (i.elder) {
    const s = el("section"), e = i.elder;
    s.append(el("h3", "", "Your chat model"));
    if (e.text)
      s.append(
          el("div", "paper", e.text),
          el("p", "hint",
             `From ${e.model}, out of its own memory: nothing here has been checked, and it does not become a note.`));
    else
      s.append(
          el("p", "hint",
             e.state === "failed" ?
                 "It could not be asked: three tries failed. The reason is in the service's log." :
                 e.state === "doing" ?
                 "It is being asked now." :
                 i.prio === "hold" ?
                 "It will not be asked while this is on hold." :
                 `Waiting. ${A.elder && A.elder.why || "One of the heroes will ask it at the camp's computer."}`));
    m.append(s)
  }
  if (i.kind === "research" && i.docs.length) {
    const s = el("section"), u = el("ul", "docs");
    s.append(el("h3", "", "What they read"));
    i.docs.forEach(d => {
      const l = el("li"), ok = /^[a-z\-.\d/]+$/i.test(d.ref || "");
      if (ok) {
        const a = el("a", "", d.name);
        a.href = "https://arxiv.org/abs/" + d.ref;
        a.target = "_blank";
        a.rel = "noreferrer noopener";
        l.append(a)
      } else
        l.textContent = d.name;
      l.append(el("small", "", d.pieces ? `${d.done || 0} of ${num(d.pieces, "chosen piece")} read` : "not read"));
      u.append(l)
    });
    s.append(u);
    m.append(s)
  }
  if (i.kind === "kb") {
    if (i.docs.length) {
      const s = el("section"), u = el("ul", "docs");
      s.append(el("h3", "", "Documents"));
      i.docs.forEach(d => {
        const l = el("li", "", d.name);
        l.append(
            el("small", "",
               `${num(d.chars, "character")}, ${
                   d.done >= d.pieces ? "read" : `${d.done} of ${num(d.pieces, "piece")} read`}`));
        if (d.summary)
          l.append(el("p", "", d.summary));
        u.append(l)
      });
      s.append(u);
      m.append(s)
    }
    const n = el("input"), t = el("textarea");
    n.placeholder = "Name of the text";
    n.maxLength = 120;
    n.setAttribute("aria-label", "Name of the text");
    t.rows = 4;
    t.placeholder = "Paste text here";
    t.setAttribute("aria-label", "Text to add");
    n.dataset.keep = `n${i.id}`;
    t.dataset.keep = `t${i.id}`;
    m.append(fold("t" + i.id, "Paste text", !i.docs.length, n, t, act("Add text", async () => {
                    if (!t.value.trim())
                      throw Error("Paste some text first.");
                    await api("text", {kb: i.id, name: n.value, text: t.value});
                    n.value = t.value = ""
                  })));
    if (i.docs.length) {
      const q = [], w = el("input");
      w.placeholder = "Words to look for";
      w.setAttribute("aria-label", "Words to look for");
      w.dataset.keep = `q${i.id}`;
      const go = async () => {
        hits[i.id] = (await api("search", {kb: i.id, q: w.value})).hits;
        last = ""
      };
      w.onkeydown = e => {
        if (e.key === "Enter")
          go().then(draw).catch(() => 0)
      };
      q.push(w, act("Search", go));
      if (hits[i.id]) {
        const u = el("ul", "docs");
        hits[i.id].forEach(h => {
          const l = el("li", "", h.bit);
          l.append(el("small", "", h.name));
          u.append(l)
        });
        q.push(hits[i.id].length ? u : el("p", "hint", "Nothing found."))
      }
      m.append(fold("q" + i.id, "Search the documents", false, ...q))
    }
  }
  const N = notes[i.id] || [];
  if (N.length) {
    const s = el("section"), fresh = N.filter(n => n.state === "new").map(n => n.id);
    s.append(
        el("h3", "", "Notes"),
        el("p", "hint",
           "Kept notes become facts your other models are given. The rest stays out of their way." +
               (i.dropped ? ` ${num(i.dropped, "note")} dropped because the quote was not in the text.` : "")));
    if (fresh.length > 1) {
      const a = el("div", "acts");
      a.append(
          act(`Keep all ${fresh.length} new`, () => api("review", {ids: fresh, state: "keep"})),
          act(`Bin all ${fresh.length} new`, () => api("review", {ids: fresh, state: "bin"})));
      s.append(a)
    }
    N.forEach(n => {
      const r = el("div", "note " + n.state), b = el("div"), c = el("div");
      b.append(el("p", "", n.claim), el("q", "", n.quote), el("small", "", `${n.who}, ${n.doc || "deleted document"}`));
      const set = v => () => api("review", {ids: [n.id], state: n.state === v ? "new" : v});
      const k = act(n.state === "keep" ? "Kept" : "Keep", set("keep"), n.state === "keep" ? "on" : ""),
            z = act(n.state === "bin" ? "Binned" : "Bin", set("bin"), n.state === "bin" ? "on" : "");
      k.setAttribute("aria-pressed", n.state === "keep");
      z.setAttribute("aria-pressed", n.state === "bin");
      c.append(k, z);
      r.append(b, c);
      s.append(r)
    });
    m.append(s)
  }
  return m
}
let reelKey = "";
function reel(r) {
  const d = el("article", "item"), t = el("div", "top"), h = el("div"), v = el("video", "film");
  v.controls = true;
  v.preload = "none";
  v.playsInline = true;
  v.src = `/reels/${r.id}.mp4`;
  h.append(
      el("h2", "", r.title),
      el("p", "",
         `${r.source}, ${new Date(r.at * 1000).toLocaleString([], {dateStyle: "medium", timeStyle: "short"})}. ${
             r.verdict === "keep" ? "The heroes would keep it." : "The heroes think it needs work."}`));
  t.append(h);
  d.append(t, v);
  const m = el("div", "more"), s = el("section");
  s.append(el("h3", "", r.flags.length ? "Lines to look at" : "Check against the article"));
  if (r.flags.length) {
    const u = el("ul", "docs");
    r.flags.forEach(f => u.append(el("li", "", f)));
    s.append(u)
  } else
    s.append(el("p", "hint", "No line stood out."));
  m.append(s);
  const n = el("ul", "docs");
  (r.notes || []).forEach(x => {
    const l = el("li", "", x.claim);
    l.append(el("small", "", `${x.by}: “${x.quote}”`));
    n.append(l)
  });
  m.append(
      fold("rs" + r.id, "What it says", false, el("div", "paper", r.script)),
      fold("rn" + r.id, "What the heroes noted", false, n));
  if (/^https?:\/\//i.test(r.url || "")) {
    const p = el("p"), a = el("a", "", "Open the article");
    a.href = r.url;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    p.append(a);
    m.append(p)
  }
  d.append(m);
  return d
}
function reels() {
  const R = A.reels || [], k = JSON.stringify(R);
  $("reels").hidden = !R.length;
  if (k === reelKey || [...document.querySelectorAll("#reel-list video")].some(v => !v.paused))
    return;
  reelKey = k;
  $("reel-list").replaceChildren(...R.map(reel))
}
/* ---- what they learn on the farm: the card, its page, and what each of them wrote down ---- */
let schoolKey = "";
function school() {
  const F = A.farm, k = JSON.stringify(F || 0);
  $("school").hidden = !F || !F.lessons.length || F.stage === "village";
  if (k === schoolKey)
    return;
  schoolKey = k;
  if (!F)
    return;
  const cap = t => t[0].toUpperCase() + t.slice(1);
  $("school-t").textContent =
      `Each hero reads a card, writes a line about it, and answers a question from that line alone. After a third try they move on. Good days with the animals they have: ${
          F.done} of ${F.of}.`;
  const kinds = [...new Set(F.lessons.map(l => l.kind))].reverse();
  $("school-list").replaceChildren(...kinds.map((q, n) => {
    const L = F.lessons.filter(l => l.kind === q),
          done = L.reduce((s, l) => s + Object.values(l.heroes).filter(x => x && x.ok).length, 0), u = el("ul", "docs");
    L.forEach(l => {
      const i = el("li"), p = el("p", ""), a = el("a", "", l.source);
      i.append(el("b", "", l.title), el("p", "", l.card));
      a.href = l.url;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      p.append("From ", a);
      i.append(p, el("small", "", `${l.question} Answer: ${l.answer}.`));
      for (const h in l.heroes) {
        const x = l.heroes[h];
        i.append(el("p", "", x ? `${h} wrote: ${x.note}` : `${h} has not read this yet.`));
        if (x)
          i.append(
              el("small", "",
                 !x.ok             ? "Wrong answer, will read it again" :
                     x.tries === 1 ? "Right the first time" :
                                     `Learned after ${x.tries} tries`))
      }
      u.append(i)
    });
    return fold("sc" + q, `${cap(q)}: ${done} of ${2 * L.length} lessons learned`, false, u)
  }))
}
function draw() {
  if (!A)
    return;
  bases();
  reels();
  school();
  work();
  heroes();
  health();
  gauges();
  inventory();
  village();
  drills();
  $("no-reels").hidden = !$("reels").hidden || !$("school").hidden;
  $("empty").hidden = A.items.length > 0;
  if ($("trouble").dataset.stay)
    delete $("trouble").dataset.stay;
  else {
    $("trouble").hidden = !A.trouble;
    $("trouble").textContent = A.trouble
  }
  const now = JSON.stringify([A.items, A.elder, notes, [...open], [...busy], hits]);
  if (now === last)
    return;
  const box = $("items"), f = document.activeElement, typing = f && f.dataset && f.dataset.keep;
  if (f && f.tagName === "SELECT" && box.contains(f))
    return;
  last = now;  // do not close a menu under the user's hand
  const kept = {};
  box.querySelectorAll("[data-keep]").forEach(e => kept[e.dataset.keep] = [e.value, e.selectionStart, e.selectionEnd]);
  const y = scrollY;
  const S = new Set(A.items.filter(i => i.kind === "study").map(i => i.id));
  box.replaceChildren(...A.items.filter(i => !S.has(i.study)).map(item));
  box.querySelectorAll("[data-keep]").forEach(e => {
    const k = kept[e.dataset.keep];
    if (!k)
      return;
    e.value = k[0];
    if (typing === e.dataset.keep) {
      e.focus({preventScroll: true});
      e.setSelectionRange(k[1], k[2])
    }
  });
  scrollTo(0, y)
}
/* ---- the parts of the Desk; the last one, the dev box, is there only when the game has one ---- */
const VIEWS = ["work", "desk", "reels", "health", "inventory", "village", "settings", "drills"];
let view = VIEWS.includes(location.hash.slice(1)) ? location.hash.slice(1) : "work";
function show(v) {
  view = v;
  if (location.hash.slice(1) !== v)
    history.replaceState(null, "", "#" + v);
  document.querySelectorAll("[data-view]")
      .forEach(b => b.dataset.view === v ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current"));
  document.querySelectorAll("[data-v]").forEach(x => x.hidden = x.dataset.v !== v);
  if (A)
    drills()
}
function drills() {
  $("drills-b").hidden = !A.drills;
  if (!A.drills && view === "drills")
    return show("work");
  Drills.beat(view === "drills");
  Settings.beat(view === "settings")
}
document.querySelectorAll("[data-view]").forEach(b => b.onclick = () => show(b.dataset.view));
addEventListener("hashchange", () => {
  const v = location.hash.slice(1);
  if (VIEWS.includes(v))
    show(v)
});
const size = n => n >= 1048576 ? (n / 1048576).toFixed(1) + " MB" : Math.max(1, Math.round(n / 1024)) + " KB",
      when = t => new Date(t * 1000).toLocaleString([], {dateStyle: "medium", timeStyle: "short"}), say = (id, x) => {
        $(id).textContent = x && x.message || x || ""
      };
/* ---- work directories: the prompt, its settings and links ---- */
let cur = null, inForm, dirty = false;
const NUM = ["rest_minutes", "max_mb", "max_tokens", "max_words"], YES = ["same_words", "one_line", "copied"],
      dir = () => A.work.dirs.find(d => d.name === cur);
function pick(n) {
  if (dirty && !confirm("Leave this prompt without saving what you changed?"))
    return;
  cur = n;
  inForm = undefined;
  dirty = false;
  last2 = "";
  work()
}
function chips() {
  const W = A.work.dirs;
  if (cur !== "+" && !W.some(d => d.name === cur))
    cur = W.length ? W[0].name : "+";
  const one = (n, t, tip) => {
    const b = el("button", n === cur ? "on" : "", t);
    b.type = "button";
    b.setAttribute("role", "tab");
    b.setAttribute("aria-selected", n === cur);
    if (tip)
      b.title = tip;
    b.onclick = () => pick(n);
    return b
  };
  $("dirs").replaceChildren(
      ...W.map(d => one(d.name, d.title + (d.off ? " (off)" : ""), "tasks/in/" + d.name + "/")),
      one("+", "+ New directory"))
}
function kinds2() {
  const d = dir(), sort = (d ? d.kind : $("p-kind").value) === "sort", doc = !!(d && d.documents);
  $("p-sort").hidden = !sort;
  $("p-write").hidden = sort;
  document.querySelectorAll("#p-set [data-doc]").forEach(x => x.hidden = !doc);
  document.querySelectorAll("#p-set [data-plain]").forEach(x => x.hidden = doc || sort)
}
function fill() {
  const d = dir(), v = (i, x) => $(i).value = x == null ? "" : x;
  inForm = cur;
  $("p-new").hidden = !!d;
  v("p-name", "");
  $("p-kind").value = "write";
  v("p-title", d && d.title);
  v("p-ins", d && d.instruction);
  v("p-boxes", d && d.boxes.join("\n"));
  v("p-samples", d && d.samples.join("\n"));
  v("p-notes", d && d.notes);
  v("p-links", d && d.sources.map(s => s.kind === "kb" ? "kb: " + s.text : s.text).join("\n"));
  NUM.forEach(k => v("p-" + k, d && d.numbers[k]));
  YES.forEach(k => $("p-" + k).checked = !!d && d.yesno[k] === "yes");
  $("p-off").checked = !!d && d.off;
  $("p-go").textContent = d ? "Save" : "Make the directory";
  say("p-err");
  dirty = false;
  kinds2()
}
$("pform").oninput = () => {
  dirty = true
};
$("p-kind").onchange = kinds2;
$("pform").onsubmit = async e => {
  e.preventDefault();
  say("p-err");
  const d = dir(), b = {
    name: d ? d.name : $("p-name").value.trim(),
    new: !d,
    kind: $("p-kind").value,
    title: $("p-title").value,
    instruction: $("p-ins").value,
    boxes: $("p-boxes").value,
    samples: $("p-samples").value,
    notes: $("p-notes").value,
    sources: $("p-links").value,
    off: $("p-off").checked
  };
  NUM.forEach(k => {
    if (!$("p-" + k).closest("[hidden]"))
      b[k] = $("p-" + k).value
  });
  YES.forEach(k => {
    if (!$("p-" + k).closest("[hidden]"))
      b[k] = $("p-" + k).checked
  });
  $("p-go").disabled = true;
  try {
    const r = await api("prompt", b);
    cur = r.name;
    inForm = undefined;
    dirty = false;
    last2 = "";
    await load()
  } catch (x) {
    say("p-err", x)
  }
  $("p-go").disabled = false
};
$("p-back").onclick = async () => {
  const d = dir();
  if (!d ||
      !confirm(`Put your version of “${
          d.title}” away and use the prompt that came with the code? Yours stays in the history folder.`))
    return;
  try {
    await api("back", {name: d.name});
    inForm = undefined;
    dirty = false;
    last2 = "";
    await load()
  } catch (x) {
    say("p-err", x)
  }
};
function linked(d) {
  const K = A.items.filter(i => i.kind === "kb"), u = $("p-linked");
  u.replaceChildren(...(d ? d.sources : []).map(s => {
    const l = el("li");
    if (s.kind === "kb") {
      l.append(el("span", "", s.text));
      if (s.base) {
        const b = el("button", "", "Open");
        b.type = "button";
        b.onclick = () => {
          open.add(s.base);
          last = "";
          show("desk");
          draw()
        };
        l.append(b)
      }
      l.append(
          el("small", "",
             s.base ? "A knowledge base on this Desk." : "There is no knowledge base of this name on the Desk."))
    } else {
      const a = el("a", "", s.text);
      a.href = s.text;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      l.append(a);
      if (K.length) {
        const w = el("div", "acts"), c = el("select");
        c.setAttribute("aria-label", "Knowledge base to read it into");
        K.forEach(i => {
          const o = el("option", "", i.title);
          o.value = i.id;
          c.append(o)
        });
        w.append(c, act("Read into it", async () => {
                   await api("fetch", {url: s.text, kb: +c.value});
                   open.add(+c.value);
                   last = ""
                 }));
        l.append(w)
      }
      l.append(
          el("small", "",
             K.length ?
                 "Opened only when you press the button: the page is then read into that knowledge base, once." :
                 "Kept with the directory. With a knowledge base on the Desk, a page can be read into it from here."))
    }
    return l
  }))
}
/* ---- work directories: the documents ---- */
const mv = (how, file, to) =>
    act(how === "park"      ? "Park" :
            how === "again" ? "Try again" :
                              "Send",
        () => api("move", {dir: to || cur, how, file}));
function group(title, F, row, none) {
  const s = el("div"), u = el("ul", "docs");
  s.append(el("h3", "", `${title}${F.length ? " (" + F.length + ")" : ""}`));
  if (!F.length) {
    s.append(el("p", "hint", none));
    return s
  }
  F.forEach(f => {
    const l = el("li");
    row(l, f);
    u.append(l)
  });
  s.append(u);
  return s
}
function docs(d) {
  const D = $("d-lists");
  $("d-add").disabled = !d;
  if (!d) {
    $("d-hint").textContent = "Save the directory first; then files can be added to it.";
    D.replaceChildren();
    return
  }
  $("d-hint").textContent = d.documents ?
      `Drop PDF, Word, HTML or text files here, or put them into tasks/in/${d.name}/. Each becomes one Markdown file.` :
      `Drop files here, or put them into tasks/in/${d.name}/. They wait there.`;
  D.replaceChildren(
      group(
          "Waiting to be taken in", d.waiting,
          (l, f) => {l.append(el("span", "", f.name), mv("park", f.name), el("small", "", size(f.size)))},
          "Nothing waits."),
      group(
          "Being worked on", d.working,
          (l, f) => {l.append(
              el("span", "", f.name),
              act("Do again",
                  async () => {
                    if (confirm(`Start “${
                            f.name}” again from its first page? What was done so far is set aside in tasks/redone/.`))
                      await api("redoing", {dir: d.name, file: f.name})
                  }),
              el("small", "",
                 f.of ? `${f.done} of ${f.of} ${f.of === 1 ? "quest" : "quests"} done${
                            f.now ? ", one is with the heroes now" : ""}` :
                        size(f.size)))},
          d.held ? `${d.held} quests wait.` : "Nothing is being worked on."),
      group("Done", [...d.done].reverse(), (l, f) => {
        const a = el("a", "", f.name);
        a.href = `/desk/api/file/${d.name}/${encodeURIComponent(f.name)}`;
        a.download = f.name;
        const w = el("div", "acts");
        if (f.redo)
          w.append(act("Do again", async () => {
            if (confirm(`Have “${f.name}” made again from its document? This file stays; the new one gets a number.`))
              await api("redo", {dir: d.name, file: f.name})
          }));
        l.append(a, w, el("small", "", `${size(f.size)}, ${when(f.at)}`))
      }, "Nothing is done yet."))
}
async function drop(F) {
  const d = dir();
  if (!d)
    return;
  say("d-err");
  const bad = [];
  $("d-add").disabled = true;
  $("d-add").textContent = "Adding…";
  for (const f of F) {
    try {
      await api(
          "drop", f,
          {"Content-Type": "application/octet-stream", "X-Dir": d.name, "X-Name": encodeURIComponent(f.name)})
    } catch (x) {
      bad.push(`${f.name}: ${x.message}`)
    }
  }
  $("d-add").textContent = "Add files";
  $("d-add").disabled = false;
  last2 = "";
  await load();
  say("d-err", bad.join(" "))
}
$("d-add").onclick = () => $("d-file").click();
$("d-file").onchange = () => {
  drop([...$("d-file").files]);
  $("d-file").value = ""
};
{
  const z = $("pdocs");
  z.ondragover = e => {
    e.preventDefault();
    z.classList.add("drop")
  };
  z.ondragleave = () => z.classList.remove("drop");
  z.ondrop = e => {
    e.preventDefault();
    z.classList.remove("drop");
    drop([...e.dataTransfer.files])
  }
}
function side() {
  const W = A.work, to = () => {
    const c = el("select");
    c.setAttribute("aria-label", "Directory to send it to");
    W.dirs.forEach(d => {
      const o = el("option", "", d.title);
      o.value = d.name;
      o.selected = d.name === cur;
      c.append(o)
    });
    return c
  };
  const rows = (F, how, extra) => {
    if (!F.length)
      return [el("p", "hint", "Nothing here.")];
    const u = el("ul", "docs");
    F.forEach(f => {
      const l = el("li"), w = el("div", "acts"), c = to();
      w.append(c, act(how === "again" ? "Try again" : "Send", () => api("move", {dir: c.value, how, file: f.name})));
      l.append(el("span", "", f.name), w, el("small", "", size(f.size) + (extra ? extra(f) : "")));
      u.append(l)
    });
    return [u]
  };
  $("parked").replaceChildren(...rows(W.parked, "send"));
  $("rejected").replaceChildren(...rows(W.rejected, "again", f => f.why ? ". " + f.why : ""))
}
/* ---- the heroes' own prompts ---- */
let heroKey;
function heroes() {
  const H = A.heroes, k = JSON.stringify(H);
  if (k === heroKey || $("hform").contains(document.activeElement))
    return;
  heroKey = k;
  $("h-chars").replaceChildren(...H.chars.map(c => {
    const d = el("div"), l = el("label", "", `${c.name} is`), i = el("input");
    i.id = "hc-" + c.name;
    l.htmlFor = i.id;
    i.maxLength = 200;
    i.value = c.text;
    i.placeholder = c.came;
    d.append(l, i);
    if (c.text !== c.came)
      d.append(el("p", "hint", "Came with the code: " + c.came));
    return d
  }));
  $("h-texts").replaceChildren(...H.texts.map(t => {
    const x = el("textarea");
    x.id = "ht-" + t.key;
    x.rows = 7;
    x.maxLength = 3000;
    x.value = t.text;
    x.setAttribute("aria-label", t.title);
    return fold("ht" + t.key, t.title + (t.text !== t.came ? " (yours)" : ""), false, x)
  }))
}
$("hform").onsubmit = async e => {
  e.preventDefault();
  say("h-err");
  const b = {chars: {}};
  A.heroes.chars.forEach(c => b.chars[c.name] = $("hc-" + c.name).value);
  A.heroes.texts.forEach(t => b[t.key] = $("ht-" + t.key).value);
  try {
    await api("heroes", b);
    document.activeElement.blur();
    heroKey = "";
    await load()
  } catch (x) {
    say("h-err", x)
  }
};
let last2 = "";
const pkey = d => d ?
    JSON.stringify(
        [d.title, d.kind, d.off, d.numbers, d.yesno, d.instruction, d.boxes, d.samples, d.notes, d.sources]) :
    "";
let inKey = "";
function work() {
  chips();
  const d = dir();
  if (inForm !== cur || !dirty && pkey(d) !== inKey && !$("pform").contains(document.activeElement)) {
    fill();
    inKey = pkey(d)
  }
  $("p-back").hidden = !(d && d.mine && d.came);
  $("p-state").textContent = !d ?
      "A new directory: give it a name, say what is done with each item, and save." :
      d.off ?
      "This directory is off. Nothing is taken in from it." :
      d.runs ?
      (d.mine ? "The heroes work on what is dropped here, with your version of the prompt." :
                "The heroes work on what is dropped here, with the prompt that came with the code.") :
      "The prompt and the folders are kept. The heroes do not work on this directory yet: so far only documents into Markdown is built.";
  const k = JSON.stringify([A.work, cur, A.items.filter(i => i.kind === "kb").map(i => [i.id, i.title])]);
  if (k === last2)
    return;
  const f = document.activeElement;
  if (f && f.tagName === "SELECT" && $("desk").contains(f) && !$("pform").contains(f))
    return;
  last2 = k;
  linked(d);
  docs(d);
  side()
}
/* ---- health and inventory ---- */
const WORD = {
  ok: "Running",
  wait: "Waiting",
  warn: "Look at this",
  off: "Off"
};
function health() {
  $("health").replaceChildren(...(A.health || []).map(h => {
    const t = el("article", "tile " + h.state);
    t.append(el("b", "", WORD[h.state] || ""), el("h2", "", h.name), el("p", "", h.text));
    return t
  }))
}
const GAUGE = {
  fine: ["ok", "As usual"],
  watch: ["warn", "Keep an eye on it"],
  act: ["bad", "Needs a look"]
};
function gauges() {
  const G = A.gauges, on = !!(G && G.areas.length);
  $("g-h").hidden = $("g-t").hidden = !on;
  if (!on) {
    $("g-areas").replaceChildren();
    return
  }
  const ago = t => t ? Math.max(0, Math.round((Date.now() / 1e3 - t) / 60)) : null;
  $("g-h").textContent = "The gauges of " + (G.name || "your site");
  $("g-t").textContent = (G.why ? "The dashboard does not answer; these are the last figures it gave. " : "") +
      `Read from the dashboard ${ago(G.t)} minutes ago. ` +
      (G.read ? `The heroes last checked them ${
                    ago(G.read) < 90 ? ago(G.read) + " minutes" : Math.round(ago(G.read) / 60) + " hours"} ago.` :
                "The heroes have not checked them yet.");
  $("g-areas").replaceChildren(...G.areas.map(a => {
    const w = GAUGE[a.state] || GAUGE.watch, t = el("article", "tile " + w[0]);
    const u = el("ul", "figures");
    u.append(...a.figures.map(([k, v]) => {
      const l = el("li");
      l.append(el("span", "", k), el("b", "", v));
      return l
    }));
    t.append(
        el("b", "", w[1] + " · " + a.hero), el("h2", "", a.key[0].toUpperCase() + a.key.slice(1)), el("p", "", a.line),
        u);
    return t
  }))
}
function inventory() {
  const I = A.inventory;
  if (!I) {
    $("inv-t").textContent = "The game has not told the Desk what the heroes own.";
    return
  }
  const cap = t => t[0].toUpperCase() + t.slice(1);
  const have = (o, most) => {
    const u = el("ul", "have"), E = Object.entries(o);
    if (!E.length)
      u.append(el("li", "", "Empty"));
    E.forEach(([k, n]) => {
      const l = el("li", n >= most ? "full" : "");
      l.append(el("span", "", k), el("b", "", n >= most ? `${n}, full` : n));
      u.append(l)
    });
    return u
  }, card = (t, ...x) => {
    const c = el("section", "card");
    c.append(el("h2", "", t), ...x);
    return c
  };
  const aside =
      Object.entries(I.aside || {}).flatMap(([w, d]) => Object.entries(d).map(([k, n]) => `${n} ${k} (${w})`));
  $("inv-t").textContent =
      `A hero carries up to ${I.limit} of each thing. A storage place at home holds up to ${I.cap} of each.` +
      (aside.length ? ` Set aside, because the list of items does not know them: ${aside.join(", ")}.` : "");
  $("inv-packs").replaceChildren(...Object.entries(I.packs).map(([h, p]) => card(h + "’s pack", have(p, I.limit))));
  $("inv-stores").replaceChildren(...Object.entries(I.stores).map(([p, d]) => card(cap(p), have(d, I.cap))));
  const tools = card(
      "Tools and bedding",
      have(
          Object.fromEntries([
            ...I.tools.map(
                (t, i) =>
                    [t.kind + (I.tools.filter(x => x.kind === t.kind).length > 1 ? " " + (i + 1) : ""),
                     t.left == null ? "" : t.left + " uses left"]),
            ...(I.blanket ? [["wool blanket", "with the bedding"]] : [])
          ]),
          1 / 0));
  /* three of a kind in a row: the tools, and what stands in each cottage */
  $("inv-homes").replaceChildren(tools, ...Object.keys(I.packs).map(h => {
    const f = (I.furniture || {})[h];
    return card(
        h + "’s furniture",
        f ? have(
                Object.fromEntries([
                  ...Object.entries(f.placed).map(([s, w]) => [w, s]), ...f.chest.map(w => [w, "in the chest"]),
                  ...(f.keeps || []).map(w => [w, "a keepsake"])
                ]),
                1 / 0) :
            el("p", "hint", "No cottage yet."))
  }));
  /* the shelf fills with every find, so it has the whole width and as many columns as fit */
  const shelf = have(I.shelf, 1 / 0);
  shelf.classList.add("many");
  $("inv-more").replaceChildren(card("On the camp shelf", shelf));
  const T = $("inv-items"), h = el("tr");
  ["Thing", "There is", "Kind", "Kept in the", "Comes from", "Is for"].forEach(x => h.append(el("th", "", x)));
  T.replaceChildren(h, ...I.items.map(i => {
    const r = el("tr", i.n ? "" : "none");
    [i.name, i.n, i.kind, i.kept, i.source, i.use].forEach(x => r.append(el("td", "", x)));
    return r
  }))
}
/* ---- the village: its coins, the merchant, the fights and the age. Reading only. ---- */
const DEED = {
  news: "News reels",
  desk: "Work for the Desk",
  boss: "Bosses",
  sweep: "Old news swept away",
  build: "Buildings",
  great: "The great work",
  small: "Small things",
  gauges: "Gauges checked"
};
let endKey = "", endKind = "";
function village() {
  const V = A.village;
  if (!V) {
    $("vil-t").textContent = "The game has not told the Desk about the village.";
    return
  }
  const card = (t, ...x) => {
    const c = el("section", "card");
    c.append(el("h2", "", t), ...x.filter(Boolean));
    return c
  }, list = rows => {
    const u = el("ul", "have");
    rows.forEach(([k, v]) => {
      const l = el("li");
      l.append(el("span", "", k), el("b", "", v));
      u.append(l)
    });
    return u
  }, table = (head, rows, none) => {
    if (!rows.length)
      return el("p", "hint", none);
    const T = el("table", "things"), h = el("tr");
    head.forEach(x => h.append(el("th", "", x)));
    T.append(h, ...rows.map(r => {
      const tr = el("tr");
      r.forEach(x => tr.append(el("td", "", x)));
      return tr
    }));
    return T
  };
  const coins = n => `${n} ${Math.abs(n) === 1 ? "coin" : "coins"}`,
        things = n => `${n} ${n === 1 ? "thing" : "things"}`;
  const when = t =>
      new Date(t * 1e3).toLocaleString([], {month: "short", day: "numeric", hour: "2-digit", minute: "2-digit"});
  const span = s => s < 90 ? s + " s" : s < 5400 ? Math.round(s / 60) + " min" : Math.round(s / 3600) + " h";
  const cap = t => t ? t[0].toUpperCase() + t.slice(1) : t;
  const C = V.coins, M = V.merchant, F = V.fights, G = V.age;
  $("vil-t").textContent = "What the village has earned, sold, fought and built, read from the game’s own records. " +
      "Nothing here can be changed.";
  $("vil-purses")
      .replaceChildren(...C.purses.map(
          p => card(
              p.who === "The village" ? "The village’s purse" : p.who + "’s purse", list([
                ["Coins", p.coins], ["Saving for", p.goal ? `${p.goal.name}, ${coins(p.goal.price)}` : "nothing yet"],
                ["Bought so far", things(p.owns)]
              ]))));
  $("vil-coins")
      .replaceChildren(
          card(
              "Where the coins came from",
              table(
                  ["For", "Times", "Coins", "Today"], C.earned.map(e => [cap(e.why), e.times, e.coins, e.today]),
                  "Nothing has been earned yet."),
              el("p", "hint", `Spent so far: ${coins(C.spent)} on ${things(C.bought)}.`)),
          card(
              "The coin book, latest first",
              table(
                  ["When", "What", "Coins"],
                  C.last.map(
                      x =>
                          [when(x.t), cap(x.why) + (x.who ? ` (${x.who === "fund" ? "the village" : x.who})` : ""),
                           x.coins]),
                  "The book is empty.")));
  const more = M.kinds - M.heaps.length, H = M.held;
  $("vil-merchant")
      .replaceChildren(card(
          "The merchant and the leftovers",
          el("p", "",
             (M.pieces ? `The merchant would take ${things(M.pieces)} for ${coins(M.worth)}` +
                      (M.today < M.worth ? `, ${M.today} of them today. ` : ". ") :
                                           "Nothing is left over now. ") +
                 `The merchant pays up to ${coins(M.a_day)} a day and has ${M.room} left today. ` +
                 `Sold so far: ${M.sold.times} ${M.sold.times === 1 ? "time" : "times"} for ${coins(M.sold.coins)}.`),
          table(
              ["Left over", "How many", "Coins each", "What it is", "Lies in the"],
              M.heaps.map(
                  h => [h.thing, h.n, (h.each / 10).toFixed(1), h.what, h.where === "shelf" ? "camp shelf" : "stores"]),
              "The stores hold nothing above the reserve, and the camp shelf no more than two of a kind."),
          more > 0 && el("p", "hint", `And ${more} more ${more === 1 ? "kind" : "kinds"}, smaller heaps.`),
          el("p", "hint",
             `Staying whatever is offered: ${things(H.pairs)} as the two of each kind, ` +
                 `${H.trophies} ${H.trophies === 1 ? "trophy" : "trophies"}, and ${
                     things(H.marked)} that are never sold.`)));
  $("vil-fights")
      .replaceChildren(
          card(
              "Fights",
              el("p", "",
                 `Bosses beaten: ${F.beaten}, practice fights included. Real fights: ${F.real}, ${F.won} of them won.` +
                     (F.on ? " A fight is on now." : "")),
              table(
                  ["Ended", "What was down", "Kind", "How it ended", "Tries", "Lasted"],
                  F.book.map(r => [when(r.t), r.ward, r.kind, r.end, r.tries, span(r.took)]),
                  "No real fight has been fought yet.")),
          card(
              "Buildings",
              table(
                  ["Building", "State", "May be repaired", "Struck over"],
                  F.broken.map(b => [cap(b.kind), b.level, b.free ? "yes" : "not yet, the fight is not settled", b.by]),
                  "Nothing is broken."),
              el("p", "hint", `Rebuilt by hand so far: ${F.rebuilt}.`)));
  $("vil-age").replaceChildren(
      G ? card(
              "The age of " + G.name, list([
                ["Deeds", `${G.deeds} points, ${G.need} needed; ${G.today} today`],
                ["Land", `${G.areas} of ${G.of} areas`], ["Buildings", `${G.stand} stand, ${G.builds} needed`],
                [cap(G.great), `${G.stones} of ${G.parts} parts`],
                ...G.skills.map(s => [cap(s.name), `${s.n} of ${s.of} lessons`]),
                ["Settled at the", G.place || "nowhere yet"], ["Began", when(G.began)],
                ...(G.feast || G.ended ? [["Now", G.ended ? "the age has ended" : "the feast is on"]] : [])
              ]),
              table(
                  ["Deeds in this age", "Times", "Points"],
                  G.by.map(b => [DEED[b.kind] || cap(b.kind), b.times, b.points]),
                  "No deed has been counted in this age yet."),
              G.past.length &&
                  el("p", "hint",
                     "Before it: " +
                         G.past.map(q => `${q.name}, settled at the ${q.place} (began ${when(q.began)})`).join("; ") +
                         ".")) :
          card("The age", el("p", "hint", "No age has begun yet.")));
  // the end of this world: the one thing in this part that changes anything
  const E = V.end, key = JSON.stringify(E);
  if (key === endKey)
    return;
  endKey = key;
  if (!E || !E.on) {
    $("vil-end").replaceChildren();
    return
  }
  const ask = async b => {
    try {
      A.village.end = (await api("cataclysm", b)).end;
      village()
    } catch (e) {
      alert(e.message)
    }
  }, kind = E.kinds.find(k => k.key === E.kind), button = (t, f, c) => {
    const b = el("button", c || "", t);
    b.type = "button";
    b.onclick = f;
    return b
  }, parts = [];
  parts.push(
      el("p", "",
         `This is world ${
             E.world}. A cataclysm ends it: Fern and Moss warn everyone, write down what they have learnt and ` +
             `take shelter, and then the world is gone. They wake in a new land and still know what they knew, so ` +
             `every age asks for ${E.next} percent fewer points` +
             (E.quicker && E.quicker !== E.next ? ` (now ${E.quicker})` :
                  E.quicker ? " (as now)" :
                              "") +
             ` and a skill they had mastered takes one lesson fewer.`));
  parts.push(
      el("p", "hint",
         `Nothing is deleted: the world's files are moved into the folder "worlds" in the game's folder. ` +
             `The Desk, the dreams and the ledger stay. The game starts anew when it strikes.`));
  if (E.state === "idle") {
    const s = el("select");
    s.append(new Option("Whatever comes", ""), ...E.kinds.map(k => new Option(cap(k.name) + ": " + k.shelter, k.key)));
    s.value = endKind;
    s.onchange = () => {
      endKind = s.value
    };
    const row = el("p", "");
    row.append(
        s, " ", button("Begin the cataclysm", () => {
          const k = E.kinds.find(x => x.key === s.value);
          confirm(
              `End world ${E.world} with ${k ? k.name : "whatever comes"}? The warning lasts at least ${E.warn} ` +
              `minutes, and until it strikes you can call it off here.`) &&
              ask({sure: true, kind: s.value})
        }, "go"));
    parts.push(row);
    E.note && parts.push(el("p", "hint", E.note))
  } else {
    const say = {
      waiting: `Asked for: ${kind.name}. It begins at the next calm moment` + (E.why ? ` (now ${E.why}).` : "."),
      warn: `${kind.coming}. Fern and Moss are warning everyone; the shelter is ${kind.shelter}. ` +
          `It strikes no sooner than ${when(E.until)}.`,
      shelter: `Everyone is in ${kind.shelter}. It strikes in a moment.`,
      strike: `It strikes: ${kind.name}. This world is ending.`,
      over: `World ${E.world - 1} is gone. The game is starting anew.`
    }[E.state];
    parts.push(el("p", "", say));
    ["waiting", "warn", "shelter"].includes(E.state) && parts.push(button("Call it off", () => ask({off: true})))
  }
  E.worlds.length &&
      parts.push(table(
          ["World", "Ended with", "On", "They had reached", "Skills carried out", "Copy on the Desk"],
          E.worlds.map(
              w =>
                  [w.n, cap(w.name), when(w.t), w.age || "no age", w.skills.join(", ") || "none",
                   w.sent ? "yes" : "not yet"]),
          ""));
  $("vil-end").replaceChildren(card("The end of this world", ...parts))
}
show(view);
load();
