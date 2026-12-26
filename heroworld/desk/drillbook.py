"""The Desk's look at the drills of the dev box: the list, one drill step by step, your mark, and the marked ones as a file.
Talks to the drills' own database through psql, like the writer in drills.py. Nothing here goes back to the heroes."""

import json, os, re, secrets, subprocess, uuid
from heroworld.outside.drills import FILES, MOVES, SETTINGS, ask_detail, ask_move

KINDS = ("all good", "wrong turn", "not usable")
FILES_OUT = ("good", "better", "everything")
NEWEST = 500  # so many drills in the list; the files hold all


class No(Exception):
    """Said to the one at the Desk."""


class Book:
    def __init__(self, database="", passfile="", command=None):
        self.command = command or ["psql", "-X", "-q", "-At", "-v", "ON_ERROR_STOP=1", database]
        self.env = dict(os.environ, PGCONNECT_TIMEOUT="5", **({"PGPASSFILE": str(passfile)} if passfile else {}))

    def sql(self, text, **values):
        """One statement, one JSON value back. Values go in as one JSON text, q, never into the statement itself."""
        tag = "$j" + secrets.token_hex(8) + "$"
        given = json.dumps(values).replace("\\u0000", "")
        try:
            p = subprocess.run(
                self.command,
                input=f"with q as (select {tag}{given}{tag}::json as q) {text};",
                capture_output=True,
                text=True,
                timeout=20,
                env=self.env,
            )
        except (OSError, subprocess.SubprocessError) as e:
            raise No("The drills' store does not answer.") from e
        if p.returncode:
            print("drills' store:", p.stderr.strip()[:300], flush=True)
            raise No("The drills' store does not answer.")
        return json.loads(p.stdout.strip() or "null")

    # --- looking ---------------------------------------------------------------------------------------------
    def overview(self):
        rows = self.sql(
            "select json_agg(x) from (select d.id, d.run, d.fault, d.seen, d.box, d.model, d.result, d.steps,"
            " extract(epoch from d.alerted) as t, r.kind, r.n from drill d left join review r on r.drill = d.id"
            f" order by d.alerted desc limit {NEWEST}) x"
        )
        return dict(drills=rows or [], moves=list(MOVES), settings=list(SETTINGS), files=list(FILES))

    def one(self, i):
        d = self.sql(
            "select row_to_json(x) from (select d.*, extract(epoch from d.alerted) as t,"
            " (select json_agg(s order by s.n) from (select n, hero, why, say, action, detail, answer, page, seconds"
            " from step where drill = d.id) s) as did,"
            " (select row_to_json(r) from review r where r.drill = d.id) as mark"
            " from drill d, q where d.id = (q->>'id')::uuid) x",
            id=known(i),
        )
        if not d:
            raise No("That drill is not there.")
        d["did"] = again(d["did"] or [])
        return d

    # --- marking ----------------------------------------------------------------------------------------------
    def mark(self, b):
        """One mark for each drill; a new one takes the place of the old. kind "" takes it away."""
        i, kind, note = known(b.get("id")), b.get("kind"), str(b.get("note") or "").strip()[:600]
        if kind == "":
            self.sql(
                ", gone as (delete from review using q where drill = (q->>'id')::uuid returning 1) select count(*) from gone",
                id=i,
            )
            return {}
        if kind not in KINDS:
            raise No("There is no such mark.")
        n = better = detail = None
        if kind == "wrong turn":
            n = b.get("n")
            if type(n) is not int:
                raise No("Say at which step it went wrong.")
            better = b.get("better") or None
            detail = checked(better, b.get("detail")) if better else None
        done = self.sql(
            ", put as (insert into review (drill, kind, n, better, detail, note)"
            " select d.id, q->>'kind', (q->>'n')::int, q->>'better', nullif((q->'detail')::jsonb, 'null'::jsonb), q->>'note'"
            " from q join drill d on d.id = (q->>'id')::uuid and d.ended is not null"
            " where q->>'n' is null or exists (select from step s where s.drill = d.id and s.n = (q->>'n')::int)"
            " on conflict (drill) do update set kind = excluded.kind, n = excluded.n, better = excluded.better,"
            " detail = excluded.detail, note = excluded.note, at = now() returning 1) select count(*) from put",
            id=i,
            kind=kind,
            n=n,
            better=better,
            detail=detail,
            note=note or None,
        )
        if not done:
            raise No("That drill or that step is not there, or the drill is still going on.")
        return {}

    # --- taking them out ----------------------------------------------------------------------------------------
    def lines(self, run, what):
        """The file, one JSON object on a line. good and better: what a hero was asked and the right answer. everything: whole drills."""
        if what not in FILES_OUT or run not in ("live", "trial"):
            raise No("There is no such file.")
        rows = self.sql(
            "select json_agg(x) from (select d.*,"
            " (select json_agg(s order by s.n) from step s where s.drill = d.id) as did,"
            " (select row_to_json(r) from review r where r.drill = d.id) as mark"
            " from drill d, q where d.run = q->>'run' and d.ended is not null order by d.alerted) x",
            run=run,
        )
        out = []
        for d in rows or []:
            if what == "everything":
                out.append(d)
            elif d["mark"]:
                out += examples(d, what)
        return "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out)


def known(i):
    try:
        return str(uuid.UUID(str(i)))
    except ValueError:
        raise No("That drill is not there.") from None


def checked(move, detail):
    """The better move has to be one the heroes could have made."""
    if move not in MOVES:
        raise No("The heroes have no such move.")
    d = detail if isinstance(detail, dict) else {}
    if move == "change a setting":
        v = str(d.get("value") or "").strip()
        if d.get("setting") not in SETTINGS or not re.fullmatch(r"[A-Za-z0-9._-]{1,40}", v):
            raise No("Say which setting, and what it should be: letters, digits, dots and hyphens.")
        return dict(setting=d["setting"], value=v)
    if move == "make a file readable again":
        if d.get("file") not in FILES:
            raise No("Say which file.")
        return dict(file=d["file"])
    return {}


def again(steps):
    """Marks what was asked before and got the same answer: again = the step that already told them. A repair does not count."""
    first = {}
    for s in steps:
        k = (s["action"], json.dumps(s["detail"], sort_keys=True), s["answer"])
        if s["page"] is None and k in first:
            s["again"] = first[k]
        else:
            first[k] = s["n"]
    return steps


def examples(d, what):
    """What can be learned from one marked drill."""
    m, steps = d["mark"], d["did"] or []
    heroes = list(dict.fromkeys([*(s["hero"] for s in steps), "Fern", "Moss"]))[:2]
    out = []

    def add(s, part, question, answer):
        system, user = question[:2]
        talk = [dict(role="system", content=system), dict(role="user", content=user)]
        talk.append(dict(role="assistant", content=json.dumps(answer, ensure_ascii=False)))
        about = {k: d[k] for k in ("run", "box", "model", "fault")}
        out.append(dict(drill=d["id"], n=s["n"], **about, kind=what, part=part, messages=talk))

    for s in steps:
        o = next(x for x in heroes if x != s["hero"])
        if what == "good" and (m["kind"] == "all good" or m["kind"] == "wrong turn" and s["n"] < m["n"]):
            move, detail, why, first = (
                s["action"],
                s["detail"],
                s["why"],
                dict(why=s["why"], say=s["say"], move=s["action"]),
            )
        elif (
            what == "better" and m["better"] and s["n"] == m["n"]
        ):  # your words are the reason; without them there is only the move
            move, detail, why = m["better"], m["detail"], m["note"] or ""
            first = dict(**({"why": why} if why else {}), move=move)
        else:
            continue
        add(s, "move", ask_move(s["hero"], o, s["shown"]), first)
        if more := ask_detail(s["hero"], o, s["shown"], why, move):
            add(s, "detail", more, detail)
    return out
