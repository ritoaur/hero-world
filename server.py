"""Hero World: the start.    python3 server.py [--scripted]

Puts the game together (heroworld/app.py), starts what runs beside it, serves the watch page and the Desk
(heroworld/page.py) and ends it all in order. See README.md and MANUAL.md."""

import os, signal, sys, threading, time
from heroworld import ROOT
from heroworld.app import App
from heroworld.desk import scrolls
from heroworld.game.world import HEROES
from heroworld.page import Page, Server


def main():
    app = App(ROOT, "--scripted" in sys.argv)
    cfg, game, mind, desk, web = app.cfg, app.game, app.mind, app.desk, app.web
    elder, wards, sites, reader = app.elder, app.wards, app.sites, app.reader
    for h in HEROES:
        threading.Thread(target=game.hero_loop, args=(h,), daemon=True).start()
    threading.Thread(target=game.hook_loop, daemon=True).start()
    threading.Thread(
        target=scrolls.watch,
        args=(app.root, lambda: game.stop, lambda: not (game.night_due() or game.evening() or game.alarm())),
        kwargs=dict(reader=reader),
        daemon=True,
    ).start()  # documents wait while the heroes sleep or fight
    if elder:
        threading.Thread(target=elder.watch, daemon=True).start()
    if wards:
        threading.Thread(target=wards.watch, daemon=True).start()
    if sites:
        threading.Thread(target=sites.watch, daemon=True).start()
    if app.ledger:
        threading.Thread(target=app.ledger.watch, daemon=True).start()
    if game.dream_films:
        threading.Thread(target=game.dream_loop, daemon=True).start()
    if game.press:
        threading.Thread(target=game.news_loop, daemon=True).start()
    if app.helper:
        threading.Thread(target=desk.help_loop, args=(app.helper, app.helper.rest), daemon=True).start()
    st = threading.Thread(target=desk.sync_loop, daemon=True)
    st.start()
    threading.Thread(target=game.direct, args=(app.wanted,), daemon=True).start()
    mt = threading.Thread(target=mind.run, daemon=True)
    if not app.scripted:
        mt.start()
    Page.app = app
    srv = Server((cfg["host"], cfg["port"]), Page)

    def bye(*a):
        if a:  # asked from outside to stop: then it stops, whatever the Desk was waiting for
            web.restart.update(state="stop")
        threading.Thread(target=srv.shutdown, daemon=True).start()

    def again(since):
        """Asked for on the Desk: a new start with the settings as config.json has them now, at the next calm moment.
        `since`: the asking this one belongs to; called off and asked again, the earlier one ends."""
        time.sleep(1)  # the answer to the one who asked goes out first
        mine = lambda: web.restart["state"] == "waiting" and web.restart.get("since") == since and not game.stop
        while mine():
            why = app.busy()
            with app.vlock:
                if not mine():
                    return
                web.restart["why"] = why
                if not why:
                    web.restart["state"] = "now"
                    return bye()
            time.sleep(1 if cfg["speed"] > 1 else 5)

    web.again = lambda: threading.Thread(target=again, args=(web.restart.get("since"),), daemon=True).start()

    def anew():
        """A world has ended: the program starts anew, into the next one."""
        with app.vlock:
            web.restart.update(state="now")
        bye()

    game.anew = anew

    signal.signal(signal.SIGTERM, bye)
    signal.signal(signal.SIGINT, bye)
    print(f"Hero World on http://{cfg['host']}:{cfg['port']}", "(scripted)" if app.scripted else "", flush=True)
    srv.serve_forever()
    game.stop = mind.closing = desk.stop = True
    if elder:
        elder.stop = True
    if reader:
        reader.close()
    if wards:
        wards.stop = True
    if sites:
        sites.stop = True
    game.touch()
    st.join(3)
    if not app.scripted:
        mt.join(8)
    if web.restart["state"] == "now":
        srv.server_close()
        mind.halt("restart")  # no model server may outlive this program: the new one starts its own
        print("Starting anew, as asked on the Desk.", flush=True)
        os.execv(sys.executable, [sys.executable, *(getattr(sys, "orig_argv", None) or ["", *sys.argv])[1:]])


if __name__ == "__main__":
    main()
