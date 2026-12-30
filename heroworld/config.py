"""Every setting there is, with its value when config.json does not name it: whatever reaches beyond the game's folder
is off. MANUAL.md says what each one does; the Desk's part "Settings" (desk/settings.py) shows and changes them."""

import copy, json

DEFAULTS = dict(
    speed=1,
    farm={},
    tidy={},
    growth={},
    works={},
    eras={},
    cataclysm={},
    night=None,
    coins={},
    sites="",
    sites_gate={},
    sweep="",
    sweep_move=False,
    news_a_day=0,
    news_gap_hours=2,
    news_patience_minutes=30,
    news_card="own",
    news_pictures="",
    big_card="",
    news_output="",
    news_vault="",
    news_mount="",
    news_url="",
    wards="",
    wards_repair=False,
    disks=["/"],
    ntfy="",
    practice_boss_hours=0,
    datasets="",
    gatekeeper="",
    chat_asks_a_day=5,
    chat_quiet_minutes=10,
    chat_off=[],
    arxiv="",
    arxiv_live=False,
    helper={},
    desk_dir="desk",
    store="",
    backup_dir="",
    host="127.0.0.1",
    port=8330,
    model="",
    mind={},
    clips={},
    pdf_python="",
    ocr={},
    gauges={},
    drills={},
    errands={},
    ledger={},
    run_unwatched=True,
    explore_unwatched=False,
    roam_minutes=10,
    max_viewers=30,
    viewers_each=10,
    names=[],
    local_links=False,
    desk_settings="edit",
)


def load(root):
    """The settings the game runs with: config.json in the game's folder over the values above. A name that is not
    known stops the start: a slip of the pen there would otherwise go unnoticed."""
    f = root / "config.json"
    given = json.loads(f.read_text()) if f.exists() else {}
    if set(given) - set(DEFAULTS):
        raise SystemExit(
            f"config.json: {', '.join(sorted(set(given) - set(DEFAULTS)))} is not known. MANUAL.md lists the settings."
        )
    return dict(copy.deepcopy(DEFAULTS), **given)
