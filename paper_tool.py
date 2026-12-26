"""Asks the local arXiv copy ("arxiv" in config.json, its own library arxivdb and reranker). Run by papers.py as a separate process with
the copy's own Python, because reading full texts needs pyarrow. One JSON request on stdin, one JSON answer on stdout. Reads only."""

import json, os, re, sys
from concurrent.futures import ThreadPoolExecutor

os.nice(5)
ask = json.load(sys.stdin)
sys.path.insert(0, ask["root"] + "/lib")
import arxivdb as A

row = lambda p: {k: p.get(k) for k in ("id", "title", "abstract", "date", "authors", "relevance")}


def words(t):
    return [w for w in dict.fromkeys(re.findall(r"[a-z0-9]{2,}", t.lower())) if w not in A.STOP and w not in A.ASK][:8]


def local():
    """Papers for a question and its search phrases. A failed search is counted, never hidden."""
    named = [p for p in map(A.paper, ask["ids"]) if p]
    found, bad = {}, []

    def one(t):
        try:
            w = words(t)
            since = ask.get("since")
            every = (
                A.search(" AND ".join(f'"{x}"' for x in w), 12 if since else 6, since=since) if 1 < len(w) < 7 else []
            )  # papers with all the words
            if since:
                return every
            have = {p["id"] for p in every}
            return every + [
                p for p in A._candidates(t, 8, -10.0, 0.0) if p["id"] not in have
            ]  # then by the rare words; rank() asks the reranker once for all
        except Exception as e:
            bad.append(repr(e)[:200])
            return []

    with ThreadPoolExecutor(3) as ex:
        lists = list(ex.map(one, ask["phrases"]))
    for n in range(14):  # every search's best first, then every search's second ...
        for ps in lists:
            if n < len(ps):
                found.setdefault(ps[n]["id"], ps[n])
    if bad and len(bad) == len(ask["phrases"]):
        raise SystemExit("every search failed: " + bad[0])
    with A._db() as db:
        until = db.execute("select max(first_date) from papers").fetchone()[0]
    return dict(named=[row(p) for p in named], papers=[row(p) for p in list(found.values())[:26]], until=until)


def rank():
    """The given papers with how well each fits the question; without the reranker they keep their order."""
    try:
        ps = A.rerank(ask["question"], ask["papers"])
        return dict(papers=ps, ranked=True)
    except Exception as e:
        return dict(papers=ask["papers"], ranked=False, why=repr(e)[:200])


def text():
    return dict(text=A.text(ask["id"]))


json.dump(dict(local=local, rank=rank, text=text)[ask["do"]](), sys.stdout)
