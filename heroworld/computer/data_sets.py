"""Hugging Face datasets you have fetched: finds passages for a question in the keyword indexes the chat page made
("datasets" in config.json). Only reads. Each dataset has a time limit, because a large one on a slow disk can take minutes."""

import html, json, re, sqlite3, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from heroworld.computer.papers import SMALL

SECS, EACH = 15, 6


def searches(question, phrases):
    """Word lists to search with, best first: the words the question and its phrasings share, then the phrases whole, then the two most shared words."""
    lists = [
        [x for x in dict.fromkeys(re.findall(r"\w{2,}", p.lower())) if x not in SMALL] for p in [question, *phrases]
    ]
    n, first = {}, {}
    for l in lists:
        for k in dict.fromkeys(x[:5] for x in l):
            n[k] = n.get(k, 0) + 1
            first.setdefault(k, next(x for x in l if x[:5] == k))  # deadlock and deadlocks count as one word
    core = [first[k] for k in sorted(n, key=lambda k: -n[k]) if n[k] > 1]
    out = []
    for w in [core[:3], *(l for l in lists[1:] if len(l) <= 5), core[:2], *(l for l in lists[:1] if len(l) <= 5)]:
        if w and sorted(w) not in map(sorted, out):
            out.append(w)
    return out[:7]


class DataSets:
    def __init__(self, registry, rank=None):
        self.registry, self.rank = Path(registry), rank

    def names(self):
        """{name: index file} of the datasets that are there and searchable."""
        try:
            d = json.loads(self.registry.read_text())
        except (OSError, ValueError) as e:
            print("datasets:", repr(e)[:200], flush=True)
            return {}
        return {
            x["name"]: x["db"]
            for x in d.values()
            if x.get("name") and x.get("db") and x.get("chunks", 1000) >= 500 and Path(x["db"]).exists()
        }

    def one(self, name, db, lists):
        """(passages, whether every search was finished) from one dataset. Enough is enough: it stops at 12."""
        end, out, seen, whole = time.time() + SECS, [], set(), True
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=5)
        try:
            c.set_progress_handler(lambda: time.time() > end, 20000)
            for w in lists:
                if len(out) >= 2 * EACH:
                    break
                try:
                    rows = c.execute(
                        "select text, source, ref from chunks where chunks match ? order by bm25(chunks) limit ?",
                        (" AND ".join(f'"{x}"' for x in w), EACH),
                    ).fetchall()
                except sqlite3.OperationalError as e:
                    if "interrupt" not in str(e):
                        raise
                    whole = False
                    break
                for t, s, r in rows:
                    if t[:200] not in seen:
                        seen.add(t[:200])
                        out.append(dict(dataset=name, name=f"{name}, {s} {r}", text=html.unescape(t)))
        finally:
            c.close()
        return out, whole

    def find(self, question, phrases, names, n=6):
        """(passages, a remark for the user or ""). Best first."""
        have = self.names()
        names = [x for x in dict.fromkeys(names) if x in have][:4]
        S = searches(question, phrases)
        if not names or not S:
            return [], ""

        def go(x):
            try:
                return self.one(x, have[x], S)
            except sqlite3.Error as e:
                print("dataset", x, repr(e)[:200], flush=True)
                return [], False

        with ThreadPoolExecutor(2) as ex:
            got = list(ex.map(go, names))
        late = [x for x, (_, whole) in zip(names, got) if not whole]
        remark = f"Not searched to the end: {', '.join(late)}." if late else ""
        ps = [g[i] for i in range(40) for g, _ in got if i < len(g)][:12]
        if ps and self.rank:
            try:
                r = self.rank(
                    "rank",
                    question=question,
                    papers=[dict(id=str(i), title=p["dataset"], abstract=p["text"][:900]) for i, p in enumerate(ps)],
                )
                if r["ranked"]:
                    ps = [
                        ps[int(x["id"])]
                        for x in sorted(r["papers"], key=lambda x: -x["relevance"])
                        if x["relevance"] >= 0.3
                    ]
                else:
                    print("reranker:", r["why"], flush=True)
            except Exception as e:
                print("reranker:", repr(e)[:200], flush=True)
        return ps[:n], remark
