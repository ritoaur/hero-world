"""The game put together: every part is made here from the settings and handed to the others. `server.py` makes one App
and serves it; nothing in this file listens on a port or starts a thread."""

import copy, json, threading, time
from pathlib import Path
from heroworld import config, days
from heroworld.desk import desk as desk_
from heroworld.desk import deskweb, pages
from heroworld.outside import wards as wards_
from heroworld.atlas.land import SCREENS, FIND_AT, NODES
from heroworld.outside.sweep import Broom, News
from heroworld.outside.gauges import Meter
from heroworld.outside.news import Card, Press
from heroworld.dreams.dreamreel import CLIP_ROOM
from heroworld.game.world import Game, Script
from heroworld.game import eras as eras_
from heroworld.game.village import village
from heroworld.mind import Mind
from heroworld.desk.desk import Desk
from heroworld.desk.health import health
from heroworld.computer.helper import Helper
from heroworld.computer.papers import Papers
from heroworld.computer.data_sets import DataSets
from heroworld.computer.elder import Elder, card_busy
from heroworld.outside.wards import Wards
from heroworld.outside.sites import Gate as SiteGate, Sites
from heroworld.outside.ledger import Ledger
from heroworld.desk.deskweb import DeskWeb, load_key
from heroworld.outside.devbox import Gate
from heroworld.desk.drillbook import Book
from heroworld.outside.drills import Keeper
from heroworld.kept import Kept
from heroworld.desk.settings import Panel


class App:
    """`root`: the game's folder. `scripted`: asked for by hand; without a model in the settings it is so anyway."""

    def __init__(self, root, scripted=False):
        self.root = root
        cfg = self.cfg = config.load(root)
        asked, scripted = scripted, scripted or not (cfg["model"] or cfg["mind"].get("url"))
        self.scripted = scripted
        if scripted and not asked:
            print(
                'No model is set in config.json, so the heroes follow a simple script. See README.md, "Give them a mind".',
                flush=True,
            )
        self.names = {str(n).strip().lower() for n in cfg["names"]} | {"localhost"}
        deskweb.LOCAL_LINKS = cfg["local_links"] is True
        if cfg["pdf_python"]:
            desk_.PDF_PYTHON = cfg["pdf_python"]
        self.viewers, self.vlock, self.last_seen = set(), threading.Lock(), 0.0

        mind = Mind(cfg["model"], cfg["mind"], log=str(root / "llama.log"))
        papers = (
            Papers(cfg["arxiv"], cfg["arxiv_live"])
            if cfg["arxiv"] and Path(cfg["arxiv"], "arxiv.db").exists()
            else None
        )
        data = (
            DataSets(cfg["datasets"], papers and papers.tool)
            if cfg["datasets"] and Path(cfg["datasets"]).exists()
            else None
        )
        elder = (
            Elder(
                cfg["gatekeeper"],
                quiet=60 * cfg["chat_quiet_minutes"],
                busy=lambda: card_busy(cfg["big_card"]),
                off=cfg["chat_off"],
            )
            if cfg["gatekeeper"] and cfg["chat_asks_a_day"]
            else None
        )
        days.use((cfg["night"] or {}).get("timezone"))
        desk = Desk(
            root / cfg["desk_dir"],
            root,
            cfg["store"],
            cfg["backup_dir"] or None,
            papers,
            data,
            elder,
            cfg["chat_asks_a_day"],
        )
        desk.model = str(cfg["mind"].get("name", ""))
        # a bigger model on another machine of yours: takes the reading and writing of studies while it is free
        self.helper = Helper(cfg["helper"]) if cfg["helper"].get("url") else None
        web = DeskWeb(desk, load_key(root))
        web.reels = lambda: self.game.reel_list()
        web.farm = lambda: self.game.farm_school()
        web.work.heroes_apply()  # what you changed of the heroes' prompts on the Desk
        wards = (
            Wards(
                root,
                mind,
                desk,
                wards_.load(root / cfg["wards"]) if cfg["wards"] else (),
                ntfy=cfg["ntfy"],
                repairs=cfg["wards_repair"] is True,
                disks=cfg["disks"],
            )
            if cfg["wards"] or cfg["sites"]
            else None
        )
        sites = (
            Sites(root / cfg["sites"], wards, gate=SiteGate(cfg["sites_gate"]) if cfg["sites_gate"] else None)
            if wards and cfg["sites"]
            else None
        )
        game = Game(
            root,
            Script() if scripted else mind,
            Script(),
            roam_minutes=cfg["roam_minutes"],
            has_time=lambda: scripted or mind.state == "awake",
            desk=desk,
            wards=wards,
            practice_hours=cfg["practice_boss_hours"],
            coins=cfg["coins"],
            farm=cfg["farm"],
            tidy=cfg["tidy"],
            growth=cfg["growth"],
            works=cfg["works"],
            eras=cfg["eras"],
            cataclysm=cfg["cataclysm"],
            errands=cfg["errands"],
            night=cfg["night"],
            speed=cfg["speed"],
            broom=Broom(
                cfg["news_output"],
                cfg["news_vault"],
                News(cfg["news_url"]),
                cfg["sweep"],
                cfg["news_mount"],
                move=cfg["sweep_move"],
                films=root / cfg["desk_dir"] / "reels",
            )
            if cfg["sweep"] in ("report", "on")
            else None,
            news=dict(
                press=Press(cfg["news_url"], cfg["news_output"], cfg["news_pictures"]),
                card=Card(
                    cfg["news_card"],
                    lambda: Path(cfg["gatekeeper"], "secrets/access_key").read_text().strip(),
                    device=cfg["big_card"],
                ),
                films=root / cfg["desk_dir"] / "reels",
                gap=cfg["news_gap_hours"],
                a_day=cfg["news_a_day"],
                patience=cfg["news_patience_minutes"],
            )
            if cfg["news_a_day"]
            else None,
            gauges=dict(
                meter=Meter(cfg["gauges"]["url"], cfg["gauges"].get("limits"), cfg["gauges"].get("ignore", ())),
                every_hours=cfg["gauges"].get("every_hours", 6),
                patience_minutes=cfg["gauges"].get("patience_minutes", 30),
            )
            if cfg["gauges"].get("url")
            else None,
            devbox=dict(
                gate=Gate(cfg["drills"]["box"]),
                ask=lambda *question: mind.ask(*question)[0],
                keeper=Keeper(root, cfg["drills"].get("database", ""), cfg["drills"].get("passfile", "")),
                name=mind.setup["name"],
                **{k: cfg["drills"][k] for k in ("a_day", "hours", "gap", "wait", "run") if k in cfg["drills"]},
            )
            if cfg["drills"].get("box") and not scripted
            else None,
            reel=dict(
                films=root / cfg["desk_dir"] / "dreams",
                setup=cfg["clips"],
                free=lambda: (
                    (not cfg["big_card"] or Card(device=cfg["big_card"]).room() >= CLIP_ROOM << 20)
                    and not (elder and elder.recent())
                ),
            )
            if (cfg["night"] or {}).get("reel") and cfg["clips"]
            else None,
        )
        reader = (
            pages.Reader(
                dict(dict(server=cfg["mind"].get("server", "llama-server")), **cfg["ocr"]), log=str(root / "ocr.log")
            )
            if cfg["ocr"]
            else None
        )  # PDF pages read by an OCR model
        game.reader = reader
        self.mind, self.papers, self.data, self.elder, self.desk, self.web = mind, papers, data, elder, desk, web
        self.wards, self.sites, self.game, self.reader = wards, sites, game, reader
        self.ledger = (
            Ledger(root, {n: e["name"] for n, e in eras_.ERAS.items()}, **cfg["ledger"]) if cfg["ledger"] else None
        )  # the public page of what was finished
        mind.wanted, mind.changed = self.wanted, game.touch
        self.born = time.time()
        web.health = lambda: health(self)
        # the Desk's part "Settings": it changes config.json, never the running game
        web.settings = Panel(root, copy.deepcopy(config.DEFAULTS), cfg, self.born)
        web.inventory = lambda: game.inventory()
        web.village = lambda: village(game)
        web.doom = game  # the end of a world is begun and called off on the Desk
        web.gauges = lambda: game.gauges_desk()
        if cfg["drills"].get("database"):  # the dev box: its drills are looked at on the Desk
            web.drills = Book(cfg["drills"]["database"], cfg["drills"].get("passfile", ""))
        # Built once for each change of the game, for everyone who asks: see kept.py. The clock in the state is a
        # quarter of a second old at most.
        self.state_now = Kept(
            lambda: json.dumps(self.snapshot()).encode(),
            lambda: (game.ver, len(self.viewers), mind.state, mind.why, mind.card),
            age=0.25,
            least=0.04,
        )
        self.map_now = Kept(self.world_map, lambda: (game.ver, len(SCREENS)), least=0.5)

    def watched(self):
        return bool(self.viewers) or time.time() - self.last_seen < 20

    def real_work(self):
        q = self.game.quest
        return self.cfg["run_unwatched"] and (
            bool(q and not q["practice"] and self.game.phase == "quest")
            or bool(self.game.inbox())
            or self.game.urgent()
            or self.game.alarm()
        )

    def wanted(self):
        if self.game.phase == "night":
            return self.real_work() or self.game.dream_due() is not None  # the card sleeps too, except for a dream
        return self.watched() or self.real_work() or self.cfg["explore_unwatched"]

    def build(self):
        return max(
            int(f.stat().st_mtime) for f in [*(self.root / "static").iterdir()]
        )  # open pages reload when this changes; new land they fetch by themselves

    def busy(self):
        """What a new start would cut short, in a few words. Nothing: it is a calm moment, free time or rest with no boss and no news reel in the making."""
        s = self.game.state()
        stage = ((getattr(self.game, "paper", None) or {}).get("cur") or {}).get("stage")
        if s.get("boss") or s["phase"] == "boss":
            return "a boss is being fought"
        if s["phase"] not in ("roam", "rest"):
            return "the heroes sleep" if s["phase"] == "night" else "the heroes are on a quest"
        return "" if stage in (None, "check", "judge", "choose") else "a news reel is being made"

    def snapshot(self):
        s = self.game.state()
        s["build"] = self.build()
        s["mind"] = dict(
            name=self.mind.setup["name"],
            state="scripted" if self.scripted else self.mind.state,
            why=self.mind.why,
            card=self.mind.card,
        )
        s["viewers"] = len(self.viewers)
        return s

    def world_map(self):
        with self.game.cond:
            return json.dumps(
                dict(
                    areas=len(SCREENS),
                    screens=[
                        dict(at=cr, era=s.get("era", 0), **{k: s[k] for k in ("name", "biome", "rows", "objects")})
                        for cr, s in SCREENS.items()
                    ],
                    finds=FIND_AT,
                    nodes=NODES,
                )
            ).encode()
