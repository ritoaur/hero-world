"""The world computer: finds papers on arXiv for a question and gets their text.

The local copy comes first. Only for papers newer than that copy, and never for a private question, a few search words go to arxiv.org.
Those words are made from the question alone, never from anything that was read, so a text cannot make the computer send something out.
Nothing here has a model or a game in it; desk.py calls find() and text()."""

import json, re, subprocess, threading, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ID = r"\d{4}\.\d{4,5}|[a-z\-]+(?:\.[A-Z]{2})?/\d{7}"
NEWS = re.compile(
    r"\b(new|newest|newer|news|recent|recently|latest|current|currently|today|this year|state of the art)\b", re.I
)
ATOM = "{http://www.w3.org/2005/Atom}"
SMALL = set(
    "a an and are as at be but by can could did do does for from had has have how if in into is it its of on or so than that the their them then there these they this to was what when where which who why will with would you your".split()
)


def clean_tex(t):
    """LaTeX source as readable text: no preamble, comments, commands or bibliography; formulas stay as they are written."""
    t = t.replace("\r\n", "\n")
    t = re.sub(r"(?<!\\)%[^\n]*", "", t)
    own = {
        m[1]: m[2]
        for m in re.finditer(r"\\(?:re)?newcommand\*?\s*\{?\\([A-Za-z]+)\}?\s*\{([^{}\\]{1,60}?)(?:\\xspace)?\s*\}", t)
    }  # the authors' own short names
    t = re.sub(
        r"\\documentclass.*?\\begin\{document\}", "\n", t, flags=re.S
    )  # the copy puts included files behind the main file's end, so nothing is cut there
    t = re.sub(r"\\begin\{thebibliography\}.*?(?:\\end\{thebibliography\}|\Z)", "\n", t, flags=re.S)
    t = re.sub(r"\\(?:bibliography|bibdata|bibitem)\s*(?:\[[^\]]*\])?\{[^{}]*\}", " ", t)
    t = re.sub(r"(?m)^\s*@\w+\s*\{[^@]*?^\s*\}\s*$", "", t)
    if own:
        t = re.sub(r"\\([A-Za-z]+)(?:\{\}|\\xspace)?", lambda m: own.get(m[1], m[0]), t)
    for env in ("tikzpicture", "algorithm", "algorithmic", "lstlisting", "comment", "CCSXML", "pgfplots"):
        t = re.sub(r"\\begin\{%s\*?\}.*?\\end\{%s\*?\}" % (env, env), " ", t, flags=re.S)
    t = re.sub(
        r"\\(?:cite|citep|citet|citealp|citeauthor|citeyear|ref|cref|Cref|autoref|eqref|label|includegraphics|input|include|vspace|hspace|bibliographystyle|url|pagestyle|thispagestyle|setlength|affiliation|email|thanks|orcid|usepackage)\*?\s*(?:\[[^\]]*\]\s*){0,2}\{[^{}]*\}(?:\{[^{}]*\})?",
        " ",
        t,
    )
    t = re.sub(
        r"\\(?:chapter|section|subsection|subsubsection|paragraph)\*?\s*(?:\[[^\]]*\])?\{([^{}]*)\}", r"\n\n\1\n", t
    )
    t = re.sub(r"\\item\b\s*", "\n- ", t)
    t = re.sub(r"\\(?:begin|end)\s*\{[^{}]*\}(?:\[[^\]]*\])?", "\n", t)
    for a, b in (
        ("\\\\", "\n"),
        ("~", " "),
        ("``", '"'),
        ("''", '"'),
        ("\\%", "%"),
        ("\\&", "&"),
        ("\\$", "$"),
        ("\\_", "_"),
        ("\\#", "#"),
        ("\\ ", " "),
        ("\\,", " "),
        ("---", ", "),
        ("--", "-"),
    ):
        t = t.replace(a, b)
    keep = re.split(r"(\$\$.*?\$\$|\$[^$\n]{1,300}\$)", t, flags=re.S)  # leave formulas alone, tidy the rest
    for n in range(0, len(keep), 2):
        keep[n] = re.sub(r"[{}]", "", re.sub(r"\\[A-Za-z@]+\*?(?:\[[^\]]*\])?", " ", keep[n]))
    t = re.sub(r"[ \t]+", " ", "".join(keep))
    t = re.sub(r" ?\n ?", "\n", t)
    t = re.sub(r" +([,.;:)])", r"\1", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


class SameSite(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, new):
        u = urllib.parse.urlsplit(new)
        if u.scheme != "https" or u.hostname not in ("arxiv.org", "export.arxiv.org"):
            raise OSError("arxiv.org pointed somewhere else")
        return super().redirect_request(req, fp, code, msg, headers, new)


class Papers:
    API = "https://export.arxiv.org/api/query?"
    PDF = "https://export.arxiv.org/pdf/"

    def __init__(self, root, live=True):
        self.root, self.live = Path(root), live
        self.until = None
        self.web = threading.Lock()
        self.last = 0
        self.opener = urllib.request.build_opener(SameSite)

    def tool(self, do, limit=90, **ask):
        r = subprocess.run(
            [str(self.root / "venv/bin/python"), "-I", "-B", str(Path(__file__).with_name("paper_tool.py"))],
            input=json.dumps(dict(ask, do=do, root=str(self.root))).encode(),
            capture_output=True,
            timeout=limit,
        )
        if r.returncode:
            raise RuntimeError("local arXiv: " + r.stderr.decode("utf-8", "replace").strip()[-300:])
        return json.loads(r.stdout)

    def get(self, url, most):
        """One request at a time and three seconds apart, as arXiv asks of programs."""
        with self.web:
            time.sleep(max(0, self.last + 3 - time.time()))
            try:
                with self.opener.open(
                    urllib.request.Request(url, headers={"User-Agent": "paper-reader/1.0"}), timeout=40
                ) as r:
                    d = r.read(most + 1)
            finally:
                self.last = time.time()
        if len(d) > most:
            raise OSError("too large")
        return d

    def ask_live(self, phrases, since, ids=()):
        if ids:
            q = dict(id_list=",".join(ids), max_results=len(ids))
        else:
            groups = [
                w
                for p in phrases
                if (w := [x for x in dict.fromkeys(re.findall(r"[a-z0-9]{2,}", p.lower())) if x not in SMALL][:6])
            ]
            if not groups:
                return []
            q = dict(
                search_query="("
                + " OR ".join("(" + " AND ".join("all:" + x for x in w) + ")" for w in groups)
                + f") AND submittedDate:[{since.replace('-', '')}0000 TO 209901010000]",
                max_results=8,
                sortBy="relevance",
            )
        out = []
        for e in ET.fromstring(self.get(self.API + urllib.parse.urlencode(q), 4_000_000)).iter(ATOM + "entry"):
            t = lambda k: " ".join((e.findtext(ATOM + k) or "").split())
            m = re.search(r"/abs/(" + ID + r")(?:v\d+)?$", t("id"))
            if m and t("title"):
                out.append(
                    dict(
                        id=m[1],
                        title=t("title"),
                        abstract=t("summary"),
                        date=t("published")[:10],
                        authors=", ".join(
                            " ".join((a.findtext(ATOM + "name") or "").split()) for a in e.iter(ATOM + "author")
                        ),
                        live=True,
                    )
                )
        return out

    def find(self, question, phrases, private=False, n=5):
        """(papers, a remark for the user or ""). Best first; none that the reranker finds beside the point."""
        ids = list(dict.fromkeys(re.findall(r"(?<![\w./])(" + ID + r")(?:v\d+)?(?![\w])", question)))[:n]
        recent = bool(NEWS.search(question))
        remark = ""
        phrases = [p for p in dict.fromkeys(" ".join(str(p).split())[:80] for p in phrases) if p][:5]
        year_ago = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 365 * 86400))
        r = self.tool(
            "local",
            question=question,
            phrases=phrases if recent else [question, *phrases],
            ids=ids,
            since=year_ago if recent else None,
        )
        self.until = r["until"]
        named, papers = r["named"], r["papers"]
        if self.live and not private:
            try:
                gone = [i for i in ids if i not in {p["id"] for p in named}]
                if gone:
                    named += self.ask_live([], "", gone)
                papers += [p for p in self.ask_live(phrases, self.until) if p["id"] not in {x["id"] for x in papers}]
            except (OSError, ET.ParseError) as e:
                print("arxiv.org:", repr(e)[:200], flush=True)
                remark = f"arxiv.org did not answer, so papers after {self.until} are missing."
        elif private and recent:
            remark = f"This question is private, so it stayed on this machine: papers after {self.until} are missing."
        have = {p["id"] for p in named}
        papers = [p for p in papers if p["id"] not in have]
        if papers:
            k = self.tool("rank", question=question, papers=papers)
            papers = k["papers"]
            if k["ranked"]:
                good = [p for p in papers if p["relevance"] >= 0.7]
                more = sorted((p for p in papers if 0.3 <= p["relevance"] < 0.7), key=lambda p: -p["relevance"])
                papers = sorted(
                    good + more[: max(0, 3 - len(good))],
                    key=lambda p: (round(p["relevance"], 1), p["date"] if recent else "", p["relevance"]),
                    reverse=True,
                )
            else:
                print("reranker:", k["why"], flush=True)
        return (named + papers)[:n], remark

    def text(self, p):
        """The paper's text, from the local copy or as a PDF from arxiv.org. The abstract alone if neither works."""
        body = ""
        try:
            if not re.fullmatch(ID, p["id"]):
                raise ValueError("not an arXiv id")
            if p.get("live"):
                from heroworld.desk.desk import extract, MAX_FILE

                body = extract("paper.pdf", self.get(self.PDF + p["id"], MAX_FILE))
            else:
                body = clean_tex(self.tool("text", id=p["id"])["text"] or "")
        except Exception as e:
            print("paper text", p["id"], repr(e)[:200], flush=True)
        a = p.get("authors") or ""
        return (
            f"{p['title']}\narXiv {p['id']}, {p['date']}\n{a[:200] + (' and others' if len(a) > 200 else '')}\n\nAbstract: {p.get('abstract') or ''}\n\n{body[:1_000_000]}".strip(),
            bool(body),
        )
