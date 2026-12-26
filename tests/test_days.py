"""When a day begins, and that the dream reels are kept. No model, no network."""

from root import CODE  # first: the way to the game's code
import calendar, io, contextlib, json, os, sys, tempfile, time
from pathlib import Path
from heroworld import days
from heroworld.desk import desk as D

at = lambda s: calendar.timegm(time.strptime(s, "%Y-%m-%d %H:%M"))


def zones():
    assert (
        days.day(at("2026-12-24 23:59")) == "2026-12-24" and days.day(at("2026-12-25 00:01")) == "2026-12-25"
    )  # UTC unless told otherwise
    days.use("America/Toronto")
    assert (
        days.day(at("2026-12-25 00:01")) == "2026-12-24"
        and days.day(at("2026-12-25 04:59")) == "2026-12-24"
        and days.day(at("2026-12-25 05:00")) == "2026-12-25"
    )
    assert (
        days.day(at("2027-07-01 03:59")) == "2027-06-30" and days.day(at("2027-07-01 04:00")) == "2027-07-01"
    )  # summer time
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        days.use("Moon/Crater")
    assert "unknown time zone" in out.getvalue() and days.day(at("2026-12-25 00:01")) == "2026-12-25"
    days.use(None)
    assert days.day() == time.strftime("%Y-%m-%d", time.gmtime())


def everywhere():
    """Coins, shelves and news go by the same day; nothing counts by UTC on its own any more."""
    from heroworld.game import purse, shops

    days.use("America/Toronto")
    t = at("2026-12-25 02:00")  # 9 pm on the 24th at home
    try:
        assert shops.day(t) == "2026-12-24"

        class Book(purse.Purse):
            pass

        g = Book.__new__(Book)
        real = purse.time
        purse.time = type("T", (), {"time": staticmethod(lambda: t)})
        try:
            g.lines = [
                dict(kind="desk", t=at("2026-12-24 15:00")),
                dict(kind="desk", t=at("2026-12-24 04:00")),
                dict(kind="news", t=t),
            ]
            assert g.today("desk") == g.lines[:1]
        finally:
            purse.time = real
    finally:
        days.use(None)
    for f in CODE:
        assert (
            'strftime("%F", time.gmtime' not in f.read_text() and "strftime('%F', time.gmtime" not in f.read_text()
        ), f.name


def films():
    root = Path(tempfile.mkdtemp())
    d = D.Desk(root / "desk", root, "", root / "bk")
    src = root / "desk/dreams"
    to = root / "bk/dreams"
    d.backup()
    assert not to.exists()  # no reels yet: nothing made
    (src / "2026-12-23").mkdir(parents=True)
    (src / "2026-12-23/6.webp").write_bytes(b"clip")
    (src / "2026-12-23.mp4").write_bytes(b"film")
    (src / "2026-12-23.json").write_text('{"seen": []}')
    (src / "2026-12-24.mp4").write_bytes(b"half a fi")
    d.backup()
    assert (
        sorted(f.name for f in to.iterdir()) == ["2026-12-23.json", "2026-12-23.mp4"]
        and (to / "2026-12-23.mp4").read_bytes() == b"film"
        and oct(to.stat().st_mode)[-3:] == "700"
    )
    was = (to / "2026-12-23.mp4").stat().st_mtime_ns
    (src / "2026-12-23.json").write_text('{"seen": ["Fern"]}')
    d.backup()
    assert (to / "2026-12-23.mp4").stat().st_mtime_ns == was and json.loads((to / "2026-12-23.json").read_text())[
        "seen"
    ] == ["Fern"]
    for f in src.glob("2026-12-23.*"):
        f.unlink()
    (src / "2026-12-25.json").write_text("{}")
    d.backup()
    assert (to / "2026-12-23.mp4").exists() and not (
        to / "2026-12-25.json"
    ).exists()  # kept for good; a record without its film is not copied
    (src / "x.mp4").symlink_to(root / "bk")
    (src / "x.json").write_text("{}")
    d.backup()
    assert not list(to.glob("x*")) and not list(to.glob("*.tmp"))


if __name__ == "__main__":
    for n in sys.argv[1:] or ("zones", "everywhere", "films"):
        globals()[n]()
        print("ok", n)
