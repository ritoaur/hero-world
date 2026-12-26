"""Drills at the dev box: an alert on purpose, two heroes who look and repair, and every step kept. Knows nothing of the game: the box, the model and the
clock are handed in. A drill touches nothing but the box; real outages are the affair of wards.py and boss.py."""

import datetime, json, os, secrets, subprocess, time, uuid
from pathlib import Path

VERSION = "1"
STEPS, MINUTES, GOOD = 15, 10, 3
RUNS = ("live", "trial", "test")
SAME = ("port", "disk", "certificate", "hang")
FAULTS = ("stopped", "spelling", "address", "password", *SAME, "rights", "two")
PROGRAMS = ("page", "app", "store", "worker")
FILES = tuple(f"{n}.conf" for n in PROGRAMS) + ("page.crt", "page.key")
KEYS = {
    "page": ("port", "app_port"),
    "app": ("port", "store_host", "store_port", "store_password"),
    "store": ("port", "password"),
    "worker": ("store_host", "store_port", "store_password"),
}
SETTINGS = tuple(f"{k} in {n}.conf" for n, ks in KEYS.items() for k in ks)
MOVES = {
    "look which programs run": ("look", "status"),
    "read the keeper's note": ("look", "note"),
    "look who sits on which port": ("look", "ports"),
    "look how full the data folder is": ("look", "disk"),
    "look which files can be read": ("look", "files"),
    "look at the certificate": ("look", "certificate"),
    "open the page like a visitor": ("look", "page"),
    **{f"read the log of {n}": ("look", "log", n) for n in PROGRAMS},
    **{f"read the settings of {n}": ("look", "settings", n) for n in PROGRAMS},
    **{f"restart {n}": ("act", "restart", n) for n in PROGRAMS},
    "change a setting": ("act", "set"),
    "send a stranger off the port": ("act", "free the port"),
    "delete the old logs": ("act", "clear old logs"),
    "make a file readable again": ("act", "give the right to read"),
    "make a new certificate": ("act", "new certificate"),
}
SYSTEM = """You are {h}, {c}. You and your partner {o} keep a little shop computer running. It is a dev box: a practice machine, broken on purpose, so you can learn.
Four programs: page (what visitors see) asks app, app asks store, worker asks store and packs the orders.
Find the cause before you repair. Logs and settings tell you why something fails. A program reads its settings, its files and its certificate only when it starts, so restart it after a repair. There can be two causes. Do not repeat a look that told you nothing new."""
CHARS = {"Fern": "bold and quick, a little cheeky", "Moss": "calm and careful, with dry humor"}


def view(seen, steps, most=9):
    """What the heroes know: the alert, and what they did so far. The latest answers in full, older ones short."""
    t = [f"ALERT from the dev box. A visitor sees: {seen}"]
    for i, s in enumerate(steps):
        late = i >= len(steps) - most
        a = s["answer"] if late else s["answer"][:90]
        t.append(
            f"Step {s['n']}, {s['hero']}: {s['action']}{' ' + json.dumps(s['detail']) if s['detail'] else ''}\n{a[-700:]}"
            + (f"\nA visitor now sees: {s['page']}" if s["page"] else "")
        )
    return "\n\n".join(t) + ("" if steps else "\n\nNothing has been done yet.")


def form(**k):
    return {"type": "object", "properties": k, "required": list(k), "additionalProperties": False}


def text(n):
    return {"type": "string", "maxLength": n}


def system(h, o):
    return SYSTEM.format(h=h, o=o, c=CHARS.get(h, "a hero"))


def ask_move(h, o, shown):
    """The question for one move: (system, user, longest answer, form)."""
    return (
        system(h, o),
        f"{shown}\n\nYour moves: {json.dumps(list(MOVES))}\nReply as JSON with why (what you conclude from the answers so far), say (one short line to {o}) and move.",
        260,
        form(why=text(220), say=text(90), move={"type": "string", "enum": list(MOVES)}),
    )


def ask_detail(h, o, shown, why, move):
    """Two moves need more. The question for that, or None."""
    if move == "change a setting":
        return (
            system(h, o),
            f"{shown}\n\n{h} decided to change a setting, because: {why}\nReply as JSON with setting (which one, in the file of which program) and value (what it should be, exactly).",
            80,
            form(setting={"type": "string", "enum": list(SETTINGS)}, value=text(40)),
        )
    if move == "make a file readable again":
        return (
            system(h, o),
            f"{shown}\n\n{h} decided to make a file readable again, because: {why}\nReply as JSON with file.",
            40,
            form(file={"type": "string", "enum": list(FILES)}),
        )


class Broken(Exception):
    """The box does not answer any more."""


class Drill:
    def __init__(
        self,
        box,
        model,
        write,
        run="live",
        name="",
        heroes=("Fern", "Moss"),
        stop=lambda: False,
        now=time.time,
        tell=lambda *a: None,
        wait=lambda: "",
    ):
        """`box` answers one question (box.py), `model(system, user, length, schema)` gives JSON text, `write(table, row)` keeps a row.
        `heroes`: who plays, or a function that says who is there now; they take turns. `stop` says that something real has come up.
        `wait` comes back when somebody takes the alert up, with "", or with the result when nobody does: "nobody came" or "called off"."""
        self.box, self.model, self.write, self.run, self.name, self.stop, self.now, self.tell, self.wait = (
            box,
            model,
            write,
            run,
            name,
            stop,
            now,
            tell,
            wait,
        )
        self.heroes = heroes if callable(heroes) else lambda: heroes

    def when(self):
        return datetime.datetime.fromtimestamp(self.now(), datetime.timezone.utc).isoformat()

    def ask(self, **q):
        a = self.box(q)
        if "error" in a:  # a wrong move is answered with "said": an error is the box or the way to it
            raise Broken(str(a["error"])[:200])
        return a

    def reply(self, question):
        """The model's answer. Now and then one is no whole JSON: asked again, twice."""
        for left in (2, 1, 0):
            try:
                return json.loads(self.model(*question))
            except ValueError:
                if not left:
                    raise

    def choose(self, h, shown):
        """One move, and what it needs: (move, detail, why, say)."""
        o = next(x for x in CHARS if x != h)
        j = self.reply(ask_move(h, o, shown))
        more = ask_detail(h, o, shown, j["why"], j["move"])
        return j["move"], self.reply(more) if more else {}, j["why"].strip(), j["say"].strip()

    def move(self, m, d):
        do, what, *name = MOVES[m]
        q = dict(do=do, what=what, **({"name": name[0]} if name else {}))
        if "setting" in d:
            k, n = d["setting"].split(" in ")
            q.update(name=n.removesuffix(".conf"), key=k, value=d["value"])
        return do == "act", str(
            self.ask(**q, **({"file": d["file"]} if "file" in d else {})).get("said") or "no answer"
        )

    def play(self, fault, seed):
        """The whole drill. Returns its row, or None when the box could not be made or broken: then there was no alert.
        Once there was an alert there is always a result, whatever breaks off on the way."""
        try:
            try:
                a = self.box(dict(do="new"))
                a = self.box(dict(do="fault", fault=fault, seed=seed)) if a.get("good") else a
            except Exception as e:
                a = dict(error=type(e).__name__)
            if "error" in a or a.get("good") is not False:
                print("no drill: the box could not be made or broken:", a.get("error", ""), flush=True)
                return None
            row = dict(
                id=str(uuid.uuid4()),
                run=self.run,
                fault=fault,
                seed=seed,
                box=VERSION,
                model=self.name,
                seen=a["seen"],
                cause=a.get("cause"),
                alerted=self.when(),
                ended=None,
                result=None,
                steps=0,
            )
            self.write("drill", row)
            self.tell("alert", a["seen"])
            try:
                result = self.wait() or self.steps(row)
            except Exception as e:  # their mind stepped aside, the box or the way to it is gone
                print("drill called off:", type(e).__name__, str(e)[:160], flush=True)
                result = "called off"
            row.update(ended=self.when(), result=result)
            self.write("drill", row)
            self.tell("end", {k: v for k, v in row.items() if k != "cause"})
            return row  # the cause stays out of the game
        finally:
            try:
                self.box(dict(do="gone"))
            except Exception:  # it goes by itself after two hours
                print("the box could not be thrown away", flush=True)

    def steps(self, row):
        steps, t0, h = [], self.now(), None
        while len(steps) < STEPS and self.now() - t0 < MINUTES * 60:
            here = list(self.heroes())
            if self.stop() or not here:
                return "called off"
            h = next((x for x in here if x != h), here[0])  # in turns, or one alone
            shown, t = view(row["seen"], steps), time.time()
            m, d, why, say = self.choose(h, shown)
            if self.stop():
                return "called off"
            self.tell("move", dict(hero=h, action=m, why=why, say=say))
            repair, said = self.move(m, d)
            c = self.ask(do="check") if repair else None
            s = dict(
                drill=row["id"],
                n=len(steps) + 1,
                at=self.when(),
                hero=h,
                shown=shown,
                why=why,
                say=say,
                action=m,
                detail=d,
                answer=said,
                page=c and str(c.get("seen")),
                seconds=round(time.time() - t, 2),
            )
            steps.append(s)
            row["steps"] = len(steps)
            self.write("step", s)
            self.tell("step", s)
            if c and c.get("good") and all(self.ask(do="check").get("good") for _ in range(GOOD - 1)):
                return "mended"
        return "not mended"


class Keeper:
    """Keeps every row: first in a file, then in Postgres. What cannot be sent waits in the file."""

    def __init__(self, folder, database="", passfile=""):
        self.file = Path(folder) / "drills-waiting.jsonl"
        self.db, self.passfile, self.trouble = database, passfile, ""

    def write(self, table, row):
        with open(self.file, "a") as f:
            f.write(json.dumps(dict(table=table, row=row)).replace("\\u0000", "") + "\n")
            f.flush()
            os.fsync(f.fileno())
        self.send()

    def send(self):
        """Everything that waits, in one go: all of it goes in, or none."""
        if not self.db or not self.file.exists():
            return
        rows = [json.loads(x) for x in self.file.read_text().splitlines() if x.strip()]
        sql = ["begin;"]
        for r in rows:
            tag = "$j" + secrets.token_hex(8) + "$"
            t = r["table"]
            assert t in ("drill", "step")
            sql.append(
                f"insert into {t} select * from json_populate_record(null::{t}, {tag}{json.dumps(r['row'])}{tag}) on conflict "
                + (
                    "(id) do update set ended = excluded.ended, result = excluded.result, steps = excluded.steps;"
                    if t == "drill"
                    else "do nothing;"
                )
            )
        if self.sql("\n".join(sql + ["commit;"])):
            self.file.unlink()

    def close(self, run):
        """Drills that were going on when the game was stopped get their end: called off. True when that is done."""
        self.send()
        return not self.db or self.sql(
            "update drill set ended = now(), result = 'called off', steps = (select count(*) from step where drill = id)"
            f" where run = '{run if run in RUNS else 'live'}' and result is null;"
        )

    def sql(self, text):
        try:
            p = subprocess.run(
                ["psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", self.db],
                input=text,
                capture_output=True,
                text=True,
                timeout=20,
                env=dict(
                    os.environ, PGCONNECT_TIMEOUT="5", **({"PGPASSFILE": str(self.passfile)} if self.passfile else {})
                ),
            )
            self.trouble = (p.stderr.strip()[-200:] or f"psql ended with {p.returncode}") if p.returncode else ""
        except (OSError, subprocess.SubprocessError) as e:
            self.trouble = type(e).__name__
        return not self.trouble


def chance(a_day=3, hours=9, gap=90):
    """How likely an alert is in one minute, once `gap` minutes have passed since the last. Only minutes in which one could come
    count, so what is asked is how many hours of a day that is so."""
    return 1 / max(10, hours * 60 / a_day - gap) if a_day else 0


def pick(rng, last=""):
    """Which fault comes next: never the last one again. Those that look the same every time come half as often."""
    left = [f for f in FAULTS if f != last]
    return rng.choices(left, [1 if f in SAME else 2 for f in left])[0]
