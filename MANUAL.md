# Hero World: the manual

How each part works and how to set it. For a first start see `README.md`.

## Settings
Everything is in `config.json`, a file of your own beside `server.py` that git leaves alone (`config.example.json` is a start; without the
file everything has its delivered value). Restart after a change. A name the game does not know stops it at the start, so a typing mistake cannot pass
unnoticed. Whatever reaches beyond the game's own folder is off until you set it. Most of it can also be changed on the Desk, see
"Settings on the Desk" below.

| setting | as delivered | what it does |
|---|---|---|
| `host`, `port` | `127.0.0.1`, `8330` | Where the page is served. Only this machine can open it; `0.0.0.0` lets your whole network. The watch page has no login. |
| `model` | empty | Path of a GGUF model for the heroes. Empty, and no `mind.url`: scripted heroes. |
| `mind` | `{}` | How the model is run, see below. |
| `run_unwatched` | `true` | A real quest is played with nobody watching. |
| `explore_unwatched` | `false` | Free time is lived with nobody watching too. |
| `roam_minutes` | `10` | Free time between two practice quests. 0 = never roam. |
| `max_viewers` | `30` | Open pages at once. |
| `viewers_each` | `10` | Open pages at once from one address. Behind a proxy every viewer comes from the proxy's address: set it as high as `max_viewers` there. |
| `names` | `[]` | The names the game is reached by, for example `["hero.example.org"]`. By an address (`192.168.1.20:8330`) or as `localhost` it always answers; by any other name only when it is listed here, and a proxy in front has to pass the name on (`Host`). This keeps a page elsewhere from reading the game through a name that was pointed at your machine. |
| `desk_settings` | `edit` | What the Desk's part "Settings" may do: `view`, `edit` or `all`. See "Settings on the Desk". Changed in the file only. |
| `speed` | `1` | How fast the game's waits pass. More than 1 is for trials. |
| `local_links` | `false` | May "Read into it" on the Desk open an address inside your own network or on this machine? As delivered only addresses outside are opened. |
| `desk_dir` | `desk` | Where the Desk keeps its texts, films and database. |
| `backup_dir` | empty | A folder, best on another disk, for the backups. Empty = none. |
| `night` | none | `{"timezone": "Europe/Lisbon"}` turns nights and dreams on. |
| `clips` | `{}` | Programs and models for the dream clips, see below. |
| `pdf_python` | empty | A Python that has `pypdf`, for PDFs on the Desk. Empty = the one the game runs on. |
| `ocr` | off | An OCR model that reads PDF pages from their pictures for the Markdown folder. See "Reading the pages with an OCR model". |
| `gauges` | off | `{"url": "http://.../api/state"}`: the figures of a traffic dashboard of yours, read by the heroes. See "The gauges". |
| `drills` | off | `{"database": "postgresql://user@host/name", "passfile": "..."}`: the store of the dev box's drills. The Desk then has a part "Dev box", where you play a drill back and mark it. The tables are in `drills.sql`; it needs `psql`. With `box` as well, drills come up in the game: see "The dev box". |
| `cataclysm` | `{}` | `{"warn_minutes": 10, "quicker": 10, "most": 30}`: the end of a world, begun on the Desk. See "The end of a world". `{"off": true}` takes it away. |
| `errands` | `{}` | `{"kinds": {...}, "patience": 45}`: errands that another program on this machine may ask of the heroes, see "Errands from outside". |
| `wards`, `wards_repair`, `disks`, `ntfy`, `sites`, `sites_gate`, `practice_boss_hours` | off | Bosses, see there. `disks`: the folders whose free space a report names. |
| `ledger` | `{}` | `{"every_minutes": 15}`: a page of what the heroes finished, see "The ledger". |
| `coins`, `farm`, `tidy`, `growth`, `works`, `eras` | `{}` | The game's own rules; each section below names its keys. |
| `helper` | `{}` | `{"url": "http://host:11434"}`: a bigger model on another machine of yours that takes the reading and writing of studies while it is free, see "A helper for studies". |
| `store`, `arxiv`, `arxiv_live`, `datasets`, `gatekeeper`, `chat_asks_a_day`, `chat_quiet_minutes`, `chat_off`, `big_card`, `news_*`, `sweep`, `sweep_move` | off | Parts that need services of your own, at the end. |

**`mind`**, all optional:

| key | what it does |
|---|---|
| `server` | The `llama-server` program of llama.cpp: a path, or a name on your PATH. As delivered `llama-server`. |
| `url` | Use a llama-server that already runs, such as `http://127.0.0.1:8080`. Nothing is started or stopped then. Start yours with `-np 3 --jinja`. |
| `name` | What the page calls the model, such as `Qwen`. |
| `args` | More arguments for the server, as a list. |
| `env` | Environment for the server, such as the variables that pick a card. |
| `port` | The port of the game's own server, 11479. |
| `card` | PCI device id of an AMD card, such as `0x73ff`: its free memory is looked at before the model starts, and the page shows its watts and warmth. |
| `only_card`, `not_card` | Words that must, and must not, be in `llama-server --list-devices`. A wrong card then stops the start rather than crowding another program. |
| `needs_mb` | Card memory the model takes, 5300. |
| `yield_to` | systemd user units of stable-diffusion.cpp picture servers. The heroes rest while one of them makes a picture. |
| `host_file` | A file that says `host` while the card belongs to this machine, for a card that is sometimes handed to a virtual machine. |

The game starts the server with 3 slots, a context of 8192 each and the model's own chat template, without thinking. Example for an AMD card
picked through Vulkan:

    "model": "/models/qwen3.5-4b-q8.gguf",
    "mind": {"name": "Qwen", "server": "/opt/llama.cpp/llama-server", "card": "0x73ff", "only_card": "6600",
             "env": {"MESA_VK_DEVICE_SELECT": "1002:73ff", "MESA_VK_DEVICE_SELECT_FORCE_DEFAULT_DEVICE": "1", "GGML_VK_VISIBLE_DEVICES": "0"}}

**`clips`**, for the morning reel: `sd` (the `sd-cli` program of stable-diffusion.cpp), `model` (a Stable Diffusion 1.5 picture model as GGUF),
`motion` (an AnimateDiff motion module), and optionally `backend` (such as `vulkan0`) and `env`. Made with `MirageML/lowpoly-game-building`
and `mm_sd15_v3.safetensors`.

### Settings on the Desk
The Desk's part "Settings" (`settings.py`, `static/settings.js`) lists every setting with what it does, what `config.json` says and
whether the game already runs with it. A change is checked, the file as it was is kept beside it as `config.json.before-<date>-<time>`
(the last 10, readable by you only), and the new file is written. Nothing changes in the running game: "Restart at a calm moment"
waits for free time with no boss and no news reel in the making, ends the game as a stop would and starts it anew in the same
process, so a service manager sees no restart.

What it will not do, whoever holds the Desk's key:

- **Keys and passwords are not shown and not taken.** A setting whose value holds one shows only whether it is set, and is changed
  in the file: a name like `token`, `passfile`, `PGPASSWORD` or `api_key` anywhere inside it; an address with anything before an
  `@`, with a part like `?token=`, or with a long run of letters and digits; an argument like `--api-key`; `Bearer ...`; and `ntfy`
  always. This goes by names and shapes: a key under a name that tells nothing would be shown to whoever holds the Desk's key, so
  look at the page once after you put a key into `config.json`.
- **Settings that decide what the game runs, or which folders outside its own it writes to or clears, are "File only"** as delivered:
  `mind.server`, `mind.args`, `mind.env`, `clips`, `ocr`, `pdf_python`, `desk_dir`, `backup_dir`, `wards`, `wards_repair`, `sites`, `sites_gate` (commands), `ledger` (it copies to a server),
  `drills` (its `box` is a command), `arxiv`, `datasets`, `gatekeeper`, `sweep`, `sweep_move`, `news_output`, `news_vault`. Whoever can change those can do on your machine what the game's
  user can. `"desk_settings": "all"` opens them on the Desk; do that only where nobody else can reach the Desk.
- **`desk_settings` itself and `local_links`** (the Desk's own guard against links that lead inside) are changed in the file only. `"view"` makes the page read-only, restart included.

With `edit`, the holder of the Desk's key still decides a lot: the model's path and card, the address the page is served at, the
addresses the optional parts talk to. Keep the key as you would a password.

A change that the game cannot start with would leave you without a Desk to undo it on, so the page checks what it can: the kind of
each value, that the address and port can be served, that the time zone exists. It cannot know whether a model file loads or a rule
makes sense. If the game does not come back, its log says why; put the last copy back with
`cp config.json.before-<date>-<time> config.json` and start it.

Tests: `python3 tests/test_settings.py`, and the restart on a started game in `python3 tests/test_edges.py restart`.

### Which graphics cards you need
| your machine | you set | you get |
|---|---|---|
| no graphics card | nothing | the world with scripted heroes |
| a llama.cpp server that already runs, anywhere | `mind.url` | real heroes; the game manages no card |
| one card, 8 GB | `model`, `mind.server`; for an AMD card also `mind.card` | real heroes. Dream clips and news reels stay off. |
| a second card, 8 GB or more | `big_card`, `clips` and `"reel": true` in `night` | the morning reel as well (a clip needs 5.6 GB free) |
| a second card with 16 GB, and a news pipeline of your own | the `news_*` settings | news reels as well (a picture needs 7.5 GB free) |

- How much room a card has is read the way AMD cards on Linux report it. On another make leave `mind.card` and `big_card` empty: the model
  then starts without that check, and the page shows no watts or warmth. Choose the card with `mind.env` or `mind.args`, as your llama.cpp
  build wants it.
- **Only AMD cards through Vulkan have been tried.** NVIDIA and Intel should work for the heroes through `mind.url` or `mind.server`; the dream
  clips and news reels measure free room the AMD way and will wait for ever on another make.

### What it has been run with
The game itself needs only Python and its standard library. Everything else is a program or a model of its own that the game starts or asks.
Versions as of 2026-12-25; nothing here is pinned, so write down what you change.

| part | used for | version it runs with |
|---|---|---|
| Python | the game, the Desk, the tests | 3.14 where it runs; the tests also pass on 3.9 |
| `llama-server` (llama.cpp) | the heroes' model, the OCR model | the build that reports 0.8.0-dev, commit 39febd2ad |
| the heroes' model | every decision and every line they say | Qwen3.5-4B, GGUF, 8-bit |
| the OCR model | reading the pages of a document | DeepSeek-OCR 2, GGUF, 8-bit, with its projector file |
| `sd-cli` (stable-diffusion.cpp) | dream clips | commit f0aac52, with a low-poly SD 1.x model as 16-bit GGUF |
| `ffmpeg` | putting a reel together, the video test | 8.0 |
| `psql` (PostgreSQL client) | the Desk's Dev box page | 18 |
| `dig` | the site watch | any |
| a news pipeline of your own | news reels | the author's, private, at its commit cd78c18 |
| a card helper of your own | freeing the picture card for a reel | the author's, private, at its commit c879ee5 |

## Giving it a quest
Put a JSON file in `quests/inbox/` (write it elsewhere and move it in, so it is never read half-written):

    {"title": "Sort today's notes", "kind": "sort", "boxes": {"home": "chores at home", "work": "job tasks"}, "items": ["...", "..."]}
    {"title": "Short replies", "kind": "write", "instruction": "Write a polite two-sentence reply.", "items": ["...", "..."]}

1 to 40 items, each up to 4000 characters. Results appear in `results/<file name>.json`, item by item; the quest file then moves
to `quests/done/`. Files that cannot be used go to `quests/rejected/` with the reason. A restart carries on where it was.
`"sure": false` means it is left for you: in "sort" the model is asked twice with the boxes in opposite order and both answers
must agree; in "write" the draft was empty or cut off. "write" results are drafts, and `sure` says nothing about their quality.

Optional in a "write" quest: `"max_tokens"` (50 to 2000, how long a draft may get; 300 unless given), `"same_words": true` (a draft that loses,
changes or adds a word is dropped, and the item's own text is kept and marked as left for you) and `"private": true` (a sealed quest: its
title and texts stay off the watch page).

The model only ever returns text. It has no tools, runs no code, and touches no files.

## Documents into Markdown
`scrolls.py`, tests in `tests/test_scrolls.py`. Drop a PDF, a Word file (.docx), an HTML or a text file into `tasks/in/to-markdown/` and one `.md`
file appears in `tasks/done/to-markdown/`, with the document itself beside it in `originals/`.

    tasks/in/to-markdown/        drop documents here
    tasks/working/to-markdown/   where a document waits until its quests are played
    tasks/done/to-markdown/      the .md files, and originals/
    tasks/rejected/              what cannot be used, each with a .why.txt that says why
    tasks/waiting/               yours: park documents here that are not to be worked on yet

- **Code does the conversion, the model only adds the marks.** Code takes the text out (as the Desk does; a scanned PDF has no text and is
  refused), leaves out lines that are only a page number, and cuts the text between paragraphs into pieces of about 2,500 characters. The
  model gets one piece at a time and is asked to add headings, lists and paragraph breaks.
- **Every word is checked.** Code compares the letters and digits before and after, in their order. Joining a word that the page had broken
  in two is allowed. A piece that lost, changed, added or moved anything is asked for once more, and if it fails again it stays plain text,
  under a comment line that says so. The top of the `.md` says how many pieces were marked up, how many stayed plain, and how many page
  numbers were left out. It is a draft: tables and pages with two columns come out of a PDF jumbled, so check those by eye.
- **It is played as a sealed quest.** The heroes fetch the key and Pip does the pieces in the library, but neither the file's name nor any of
  its text shows on the watch page. The texts are in `results/` (and so in the backup); the folders under `tasks/` are not in the backup.
- A file is taken in once it has lain unchanged for 10 seconds, so a half-copied one is not read. 40 pieces make one quest; a longer document
  becomes up to 25 quests and still one `.md`. Over that (2.5 million characters), over `max_mb` (20, in the prompt file), empty, a link, of a kind that cannot be read,
  or a PDF that needs more than 3 GB or 3 minutes to read: rejected with the reason, never cut short.
- **A waiting quest takes the prompt of the day.** The instruction, `max_tokens` and `same_words` are read again when a quest is handed to the
  heroes, so a prompt you improved on the Desk reaches the quests that already wait. A quest of pages uses the `ocr` setting instead.
- **A full folder is worked off little by little.** Documents are taken in one at a time, in the order of their names. The heroes get one
  quest of ours at a time, then `rest_minutes` (10, in the prompt file) of their own time before the next, and none from the evening until
  the morning or during a boss fight, so they still roam, build, sleep and dream. With the model used here a piece takes 15 to 20 seconds:
  a quest of 40 pieces about 12 minutes, a book of 400 pages (300 pieces, 8 quests) about 6 hours of daytime. A document earns coins and era points once.
- The prompt is `tasks/to-markdown.md`: its Instruction, `max_tokens`, `rest_minutes` and `max_mb` are yours to change, and are read anew for every document. Change them on the Desk ("Work"): yours is then saved as `tasks/mine/to-markdown.md`, which goes first and stays through updates of the code. Without a prompt, or with `use: off`, this part is off.
- `git` leaves these folders alone, so nothing you drop reaches a repository.
- **On the page** a document quest has its own scene: the heroes brew an elixir in the library inside a ring of runes, one rune for each
  piece, and the world loses its colour while they work. A rune lights when its piece is done; the colour comes back with the last one.
  Nothing of the document is drawn.

### Reading the pages with an OCR model (`pages.py`)

The folder above works from the text a PDF carries, and the heroes' model has to guess what was a heading, a list or a command. A model that
looks at the page does not have to guess. With `"ocr"` in `config.json` a PDF goes that way; Word, HTML and text files, and every PDF when the
setting is absent, go the way described above.

    "ocr": {"python": "/path/to/venv/bin/python",
            "model": "/models/deepseek-ocr-2-q8_0.gguf", "mmproj": "/models/mmproj-deepseek-ocr-2-q8_0.gguf",
            "card": "0x7480", "yield_to": ["sd-flux"], "name": "DeepSeek-OCR 2"}

| key | as delivered | what it is |
|---|---|---|
| `python` | none, must be given | A Python that has `pypdfium2` and `pillow`: it makes the picture of each page, in a side process with limits on memory and time. |
| `model`, `mmproj` | none | The OCR model's two GGUF files. The game starts a llama.cpp server with them when a page is to be read and stops it two minutes after the last page, so the card is free again. |
| `url` | none | Instead of `model` and `mmproj`: a server of your own that is already running. Nothing is started or stopped. |
| `server`, `args`, `env`, `port` | the `server` of `mind`, none, none, 11497 | The llama.cpp server, further arguments, its environment (which card it sees) and its port. |
| `card`, `room_mb` | none, 6500 | The card's PCI id and the free memory in MB below which the model is not started. Without `card` it is started whenever asked. |
| `yield_to` | none | systemd user units of picture servers: when one of them starts a picture the OCR model is stopped at once, and no page is read for as long as the picture takes. |
| `idle`, `dots`, `prompt`, `max_tokens`, `name` | 120, 1280, "Convert the document to markdown.", 2048, "The OCR model" | Seconds without a page before it stops; the longer side of a page's picture; what the model is asked; its limit for one page; what the log calls it. |

- **A quest is up to 40 pages.** The heroes carry it as before (one quest at a time, their free time between, none at night), and on the page
  it looks the same: a sealed quest, the elixir, one rune a page. Their own model marks up nothing in such a quest. A document may have 1,000 pages.
- **Every page is checked against the PDF's own text**, where the PDF has any: the same letters in the same order, to within one letter in a
  hundred. A word broken at a line end may be joined, the line at the head or foot that is only the book's name and the page number may be
  gone, and a block may stand in another place as long as it is all there (a title page is often read in another order). A page where a
  sentence was lost, changed or added stays the PDF's plain text, under a comment that says so. The model is asked a second
  time only when it did not answer. The log says why a page failed, without its name or words: `scrolls: page 12 of a document stays plain text: of 1480 letters the model lost 96 and added 0`.
- **An empty page is not shown to the model**, which would make something up for it (in the test: an empty table).
- **A page without text of its own** (a scan, a drawing) cannot be checked. What the model wrote is kept, under a comment that says "not checked".
- **A page with a screenshot** gets the words in the picture too, which the PDF's text does not have. When all of the page's own text is
  there and the model wrote more besides, the page is kept, under a comment that says so: those extra words are not checked.
- **Code after the model:** the head or foot line with the page number is removed; a block that begins with a shell prompt (`$ `) is fenced
  as code; a link becomes its words again, because the model makes up where a link goes; and when a page breaks off in the middle of a word
  ("fea-"), what the model added to finish it is cut away. Nothing else is changed.
- **Each page is read by itself.** A paragraph that runs over a page break comes out in two parts, and a heading's level is that of its own page.
- **It waits for the card.** A quest of pages is handed out only when the model is up or there is room for it; in the middle of a quest a page
  waits up to 150 seconds for the card and then stays plain text.

**What was measured** with DeepSeek-OCR 2 as GGUF, 8-bit (`deepseek-ocr-2-q8_0.gguf`, 3.1 GB, with `mmproj-deepseek-ocr-2-q8_0.gguf`, 0.5 GB),
on an AMD RX 7600 XT (16 GB) through Vulkan, served by the llama.cpp build that ships with Ollama 0.40.13. Pages of a 160-page book set in
one column, rendered 1280 dots tall:

| | from the PDF's text, marked up by the heroes' 4B model | the page, read by the OCR model |
|---|---|---|
| time | about 15 seconds for a piece of 2,500 characters | 3 to 8 seconds a page |
| wording | 33 of 40 pieces kept every letter; the rest stay plain text | 99 to 100% of the letters as in the PDF's own text |
| contents page | every line became a heading | a list |
| commands and their output | became headings and lists | kept line by line (code fences are added afterwards) |

The whole book through the game, with scripted heroes and no rest between quests: 162 pages in 22 minutes, about 8 seconds a page with the
walking. 137 pages agreed with the PDF's text; 11 had a screenshot and are kept with the note; 8 were empty and 1 was only a picture; 5 stay
plain text (the two pages of the index, set in two columns, and three pages of command output).

It needs about 4 GB of the card at rest and 6 GB while it reads. Not tried: scanned books, body text in two columns, handwriting.

**By hand, without the game.** The same in a few lines, to try a model or a page of your own.

Start the model (the model file and the `mmproj` file both; without the second it cannot take a picture):

    llama-server -m deepseek-ocr-2-q8_0.gguf --mmproj mmproj-deepseek-ocr-2-q8_0.gguf \
        --chat-template deepseek-ocr --no-jinja --temp 0 --flash-attn off --no-warmup \
        -n 2048 -c 8192 -ngl 99 --host 127.0.0.1 --port 8090

Your llama.cpp has to know DeepSeek-OCR 2; an older one stops at once with an unknown architecture.

Ask for one page (`pip install pypdfium2 pillow` for the picture of the page):

```python
import base64, io, json, sys, urllib.request
import pypdfium2


def page_to_markdown(pdf, number, server="http://127.0.0.1:8090"):
    """One page of a PDF as Markdown, read by an OCR model behind a llama.cpp server."""
    page = pypdfium2.PdfDocument(pdf)[number - 1]
    width, height = page.get_size()
    picture = page.render(scale=1280 / max(width, height)).to_pil().convert("RGB")
    png = io.BytesIO()
    picture.save(png, "PNG")
    ask = {
        "temperature": 0,
        "max_tokens": 2048,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": "data:image/png;base64," + base64.b64encode(png.getvalue()).decode()},
                    },
                    {"type": "text", "text": "Convert the document to markdown."},
                ],
            }
        ],
    }
    request = urllib.request.Request(
        server + "/v1/chat/completions", json.dumps(ask).encode(), {"Content-Type": "application/json"}
    )
    return json.load(urllib.request.urlopen(request, timeout=600))["choices"][0]["message"]["content"]


if __name__ == "__main__":
    print(page_to_markdown(sys.argv[1], int(sys.argv[2]), *sys.argv[3:]))
```

**A page and what came back.** A made-up page: a title in large bold type, two headings in bold, a paragraph, three lines with bullet dots,
two lines in typewriter type, and the book's name with the page number at the foot. The text that the PDF itself carries, as the folder
above gets it:

    Allotment handbook
    2. Water
    Water comes from the six troughs along the main path. They are filled from the
    mains between March and October and are turned off in winter so the pipes do
    not burst. In a dry summer the committee may ask everyone to water by can only.
    Things that are not allowed on any plot:
    • Bonfires between 1 April and 30 September
    • Carpets used as weed cover
    • Hedges taller than 1.5 metres
    3. Booking the rotavator
    Members with a login can book the shared rotavator from the hut computer. Open
    a terminal and type:
    $ plot book --tool rotavator --day saturday
    Booked: rotavator, Saturday 9.30 to 12.00, plot 17
    Bring it back clean. A booking you do not use still counts as one of your two a year.
    Allotment handbook | 3

What the snippet printed, unchanged (1.4 seconds):

    # Allotment handbook

    ## 2. Water

    Water comes from the six troughs along the main path. They are filled from the mains between March and October and are turned off in winter so the pipes do not burst. In a dry summer the committee may ask everyone to water by can only.

    Things that are not allowed on any plot:  
    - Bonfires between 1 April and 30 September  
    - Carpets used as weed cover  
    - Hedges taller than 1.5 metres  

    ## 3. Booking the rotavator

    Members with a login can book the shared rotavator from the hut computer. Open a terminal and type:  

    $ plot book --tool rotavator --day saturday  
    Booked: rotavator, Saturday 9.30 to 12.00, plot 17  

    Bring it back clean. A booking you do not use still counts as one of your two a year.

    ---

    Allotment handbook | 3

Title, headings, the joined paragraph and the list are right. Two things are left, and in the game code does them: the command and its
answer are not fenced as code, and the line at the foot of the page is still there.

- **The other prompt is worse for this.** `<|grounding|>Convert the document to markdown.` also returns where each block sits on the page;
  in the test it took the output of a command for a table and ran the cells together.
- **Check it against the PDF's own text** where there is one (`pages.alike`). An OCR model can also write what is not there: in the test it
  finished a word that was cut off at the foot of a page and added one more.
- **Keep it off a card that is busy.** A picture model or a chat model on the same card has to fit beside it, or one of them must wait.

## The watch page
The window is in the middle. Left of it is the quest scroll and the reading table, right of it the tale; under it, in two equal columns,
everything else (the age, the world, the village, the stores, purses, dreams and so on). Under 1280 pixels the two sides move below the window,
side by side; on a phone everything is one column.

On a free day the scroll lists the camp shelf. With more than 12 kinds on it the scroll shows the count, the trophies and the four kinds
there is most of; the whole list folds out under "All ... kinds" and stays as you left it.

In the window's lower corners each hero has a plate, mirrored: face, what they are doing, food and energy, and what is in their pack, the most
of it first. A thing they can carry no more of is gold. The chip in the upper right corner says who plays them. What they think is in the two
strips right under the window. The page around the window wears the age of the area on screen: in a Prehistory area the colours turn to hide,
ochre and smoke and the corners go uneven; back in the village it is the storybook look again.

## When it runs
With a model: while someone has the page in view or a real quest waits, and the model's server is stopped whenever the heroes rest, so the
graphics card can sleep. `"explore_unwatched": true` lets them live around the clock, which keeps the card awake. Without a model they follow a
script, by the same rule: open the page and they get up.

    python3 server.py                                  # by hand; Ctrl-C ends it, and the next start carries on where it was
    systemctl --user enable --now hero-world           # as a service, after copying hero-world.service to ~/.config/systemd/user/
    journalctl --user -u hero-world -f

## Idle time
With no quest waiting they live out in the world: explore, pick up small finds, gather wood, stone, berries, herbs and mushrooms, hunt,
fish, cook, make camp and sleep. Pack, camps, discovered areas and the journal they write themselves are kept in `journal.json`. A quest dropped in the inbox calls them back to camp at once.
After `roam_minutes` (config.json) of roaming they play one practice quest, then roam again. 0 = never roam.
`"explore_unwatched": true` lets them explore with nobody watching too, which keeps the card awake
around the clock. Set it to false and restart to have them rest, and the card sleep, when the page is closed.

## The village: materials and making
Places hold a limited stock (`STOCK` in `craft.py`) that grows back slowly; stumps, rubble and bare bushes on the page show how much is left.
At the camp the heroes choose a plan, gather for it, make planks, bricks, glass and metal, and build: workbench, storehouse (the storage places hold 48
of each thing instead of 24), kiln, garden, two cottages, light tower. Once the storehouse stands they may also build one shelter per area and two bridges.
Tools wear out; ore needs a pick, crystals a metal one. Costs and rules are the tables at the top of `craft.py`.
Every tool and building carries a C235 record (`relics.py`, `c235.py`). All of them are listed in
`made.jsonl`; what stands is in `journal.json`. A damaged record is noticed at start and made again.

## What they own: packs and storage
Every thing that can be counted is listed once in `items.py`: its kind (food, raw food, material, good), its plural, where it is kept at home,
where it comes from and what it is for. A name in a cost or a harvest that is not in that list fails `tests/test_items.py`.

- **Each hero has a pack of their own**, 12 of each thing (24 with the satchel from the stall). What a hero gathers, hunts or cooks out in the
  world goes into their pack. What does not fit is not taken: it stays where it grew, and the feed says that the pack is full.
- **A full pack is carried home.** Gathering that thing is no longer offered, the camp becomes a place worth the walk, and the hero is told so.
  At home there is making, mending and building to do.
- **At home every thing has its place:** food in the larder, wood, reeds and planks on the woodpile, stone, clay, sand, bricks and flint in the
  stone yard, ore, crystals, metal and glass on the metal rack, wool and hides in the loft. A hero who comes home puts away everything above
  a small kit (3 meals, 4 berries, 2 wood and 1 stone: food for the road and one camp) and fills the kit up again. A storage place holds 24 of
  each thing, 48 once the storehouse stands; what does not fit stays in the pack.
- **Their own needs come out of their own pack:** eating, cooking, making a camp, a meal in a fight. A partner standing at the same place
  shares, and at home the larder is open. A hero far from home with an empty pack has to gather, or walk back.
- **The village's work is paid from storage first**, then from the packs: buildings, rooms, tools, pens, feed, inventions, what is sold at the
  stall. Plans and costs count everything there is, wherever it lies.
- **One place changes all of it:** `stores.py`, with four operations (count, add, take, move) that work the same for a pack and for a storage
  place. The page shows each pack and each storage place. A world saved before this is carried over at the first start: everything goes to its
  storage place and each hero takes their kit.
- **A save never loses goods:** a thing in the save that `items.py` does not know (a later era's goods read by older code, a renamed
  thing) is set aside, written back with every save under `aside`, named in the log and in the Desk's Inventory, and put back where it lay by
  the first start that knows the name. A known thing in the wrong storage place goes to its own.
- **What is kept one by one is in the same file**, as `Things`, with the same four operations: the tools with their wear on the tool rack,
  what was found on the way and the trophies on the camp shelf, the wool blanket with the bedding, and each hero's furniture, which stands
  at a place in their rooms or waits in their chest. A place in a room takes one piece; putting another there sends the first to the chest.
  The save keeps the shape it had, so an older save is read as it is.

## Inventions
At most once an hour a hero with energy to spare has an idea for the place they are at. `invent.py` picks what the place lacks (a long walk,
nowhere to rest, animals, dark, memory, quiet) and which things would answer it from what the stores can spare; the model picks one, a word for its
name, and says a line. Its partner may later add to it, also once an hour, six additions at most. Up to two inventions stand at a place, never for
the same lack, and never where they would block a way. What they do: half the strength for walks from there, double rest, faster regrowth, light to
read by, something new to notice sooner, or plain joy.
The C235 record of an invention says what it is (`relics.invention`), so the record alone is enough to draw it; no pictures are kept.
Only ever add at the end of the lists in `invent.py`. The page asks `/inventions` for them when there is something new.

## Runes (`runes.py`)
Every made thing bears a rune: one of 43 words (`RUNES`), picked by the thing's own record, so the same thing always bears the same one
and an improved invention keeps its own. A rune shard that is picked up bears one too.

- **What the heroes get:** after the turn in which a thing was made, its maker "found the rune OAK on the workbench", which both read among
  the recent events. Where an invention stands, their view says which rune it bears. That is all: a rune has no meaning in the code, opens
  no choice and asks nothing of them. What they make of a word such as DEATH is theirs.
- **On the page:** the word is in the tooltip of every tool, building and pen, and beside each invention.
- **Changing the list:** add at the end only. A changed list changes the runes of things that already exist.
- **Test:** `python3 tests/test_runes.py`

## Coins and the market stall (`purse.py`)
Coins are paid only for work the code can check: finished Desk items and quests, real bosses beaten or fully scouted, inventions, and leftovers
sold to the merchant at the stall. Practice pays nothing. A third goes to each hero and the rest to the village. `coins.jsonl` is the only record: append only,
one line per payment or purchase, each with an id made from the event, so a restart never pays or buys twice. Never overwrite it when updating.
Change pay and prices in `config.json`, for example `"coins": {"pay": {"boss": 60}, "price": {"hat": 90}}`. Tests: `python3 tests/test_purse.py`.

**The merchant buys the leftovers (`leftovers.py`).** At the camp a hero may "sell the leftovers to the merchant" at the market stall, once
what is left over is worth 5 coins. Two heaps count as left over:

- **goods** in the stores above a quarter of what a storage place holds and above what is put aside for the next building;
- **finds** on the camp shelf above two of each kind.

What is held for a reason is never sold: two of every find (the collection stays whole, and one can still go home as a keepsake), the
trophies, the rune shards (each bears a rune of its own), what a hero keeps at home, milk and honey, and the wool. The price goes by what a
thing is, in tenths of a coin for a piece:

| | |
|---|---|
| goods, by kind | material or raw food 3, food 5, a made good 8 |
| a find, by how rare it is in the land as it is now | common (found at 4 places or more) 2, uncommon (2 or 3 places) 4, rare (1 place) 6, lost (found nowhere any more) 10 |
| a find, by what it is made of, told from its name | precious (gold, silver, amber, quartz, prism, pearl, jewel) twice that; metal (brass, bronze, iron, copper, tin, coin, penny, bell, key, hook, dial, nugget) one and a half times |

The merchant takes the biggest heaps first, pays in whole coins, and has 100 coins a day (`PAY["sale"]`); what is left then waits for the next
day. The heroes are told what the leftovers would bring, and the market panel on the watch page says it too. It is an offer at the camp like
buying, never a must. Since the sort is told from the name, a silver fish scale counts as silver.

## The market (shops.py)
Sixteen pieces are always for sale. Beside them: four pieces that change every day, three for the season, a travelling merchant about two days in seven (rare things at 1.5 times the price), and a piece for regulars after 3, 6, 10 and 15 purchases. The shelves follow from the date and the world's seed, so a restart changes nothing. What a hero saves for stays for sale to them. New goods go at the END of the lists in purse.py: the records hold their numbers.
When nothing is planned the heroes keep a small stock (KEEP in craft.py): 4 planks, bricks, glass and metal, 3 crystals, and a metal pick.

## Inside the cottages (homes.py)
Materials build, coins buy. Rooms: hearth room, a second room of their own choice (study, workshop, trophy hall, greenhouse, kitchen: each does something, and the two homes differ), loft and yard.
One room per home every 20 hours at most (`ROOM_EVERY`), only when no village building is planned. Furniture, wall and floor colours and cottage fronts come from the market; what a hero owns is worked out from `coins.jsonl`,
where it stands is in `journal.json` under `homes`. A piece only fits places of its kind (`SLOTS`, `ZONE`); the rest waits in the chest, nothing is lost. `GIFTS` are not for sale: posters, trophies and finds from what they did.
New pieces go at the END of the lists in `homes.py`, with a drawing in `PIECE` (static/art.js); `python3 tests/test_homes.py lists` checks that every piece has one.

**Keepsakes.** At the camp a hero with a cottage may "take a keepsake home from the camp shelf": one spare find, at most every three hours
(`KEEP_EVERY`). They choose among up to four spares: the rarest, the most common and two by chance. The last of a kind and the trophies
never leave the shelf. A cottage holds six (`KEEP_MOST` in `items.py`); a seventh sends the oldest back to the shelf. A keepsake does
nothing: it is named in the words for their home, which a visitor reads too, on the page under the cottage and in the Desk's Inventory.
Kept in `journal.json` under `homes`, as `keeps`. Test: `python3 tests/test_homes.py keepsakes`.

## The farm in Barleydown (husbandry.py)
Once the village stands, Odo the miller teaches at the Barleydown windmill: hens, then bees, goats and sheep. For each kind both heroes learn three
lessons, then they gather for the pen and build it, then keep it. A hero reads the card, writes one line about it, and answers a question from that
line alone; code shuffles the answers and checks them. A miss means reading again, the third try passes. Every card names the page it was checked
against on 2026-12-23: change none without looking there. A round (feed, look, collect) is due every quarter of a day per pen; at most two rounds'
worth waits, animals that are not fed only pause, and nothing dies, falls ill or runs away. A good day is one on which every pen got a round; three
of them open the next kind, and three with all four make them Farmkeepers. Hives give no honey in their first rounds.
Eggs go into the cooking pot, warm milk gives strength, bread and honey fills, four wool make a blanket for better nights outdoors, and the garden
gives one more after a round with hens, goats or sheep. None of it is sold: the farm earns no coins. While a pen is planned, rooms at home wait.
Settings in `config.json`: `"farm": {"day_hours": 24, "good_days": 3}`; `{"off": true}` hides it and keeps what is saved. The state is in
`journal.json` under `farm`. The Desk shows every lesson with its source and what each hero wrote. Tests: `tests/test_husbandry.py`.
**To see it all in one sitting:** `python3 tools/try_farm.py` starts a separate copy on port 8331 with scripted heroes, days of six minutes and a full
pack; `python3 tools/try_farm.py 3` starts it with three pens standing. It uses no graphics card, touches nothing of the real world, and ends with Ctrl-C
or after two hours.

## Looking after the land (tidy.py)
A camp whose fire has gone out stays standing until somebody clears it away; before, it just vanished. Meals and some work outdoors now and then
leave a bit of litter, and every two hours the wind brings a piece; two pieces at most per place, 30 in all. The heroes pack up a camp nobody needs
before they walk on, pick up what lies where they stand, and carry it in a bag that is sorted at the camp: compost gives the garden one more for a
day, the rest becomes wood, reeds, sand or ore. Clearing a camp gives back one wood and one stone, and flowers grow there for a day. No coins.
Every four hours, when three or more places need it, they set up to 20 minutes aside: they are offered only tidying then, apart from the animals'
rounds; hunger, tiredness, Desk quests, bosses and the news go first.
Settings in `config.json`: `"tidy": {"every_hours": 4, "minutes": 20}`, `{"off": true}` for the old way. Kept in `journal.json` under `tidy`. Tests: `tests/test_tidy.py`.

## The mainland grows (growth.py)
Every 5 things built or invented (village buildings, animal pens, inventions; not shelters or bridges) earn one new area. A hero opens a trail at the
edge of the known land: in up to three directions, always the free spot nearest to home, so where the land grows is their choice. It costs only
energy. The next trail waits until somebody has set foot in the last area, and eight hours at least. After ten minutes of waiting the way there is
nearly all they are offered for ten minutes, apart from the animals, food and sleep; quests, bosses, the news and tidying time go first.
The mainland ends at 10 x 8 areas (`BOUNDS` in `worldgen.py`), 60 more than at first; the south is open sea. Every new area has two or three
places for the usual things and one for something rarer: crystals, ore, clay, sand or reeds. A new way goes around what the heroes have built, and if
there is none, nothing changes. It happens while the game runs: `land.extend()` takes the new area in, `atlas.json` is written first, and open pages
fetch the new land by themselves.
Settings in `config.json`: `"growth": {"points": 5, "rest_hours": 8}`, or `{"off": true}`. Tests: `tests/test_growth.py`.

## Work that takes time (`works.py`)
Buildings are paid for at once and then rise in five stages: marking out, frame, walls, roof, inside. One hero builds, the other carries. A turn takes 40 seconds and three turns make a spell; after that they choose again. Being called away loses nothing, and a site survives a restart (it is in `journal.json`).

- **What is built:** the village, shelters, bridges, and now one house for every area outside home. A house costs planks and stone or the like by biome, keeps a fire and a good bed, and things around it grow back half again as fast. New areas get one too.
- **At the bench:** tools, planks, inventions, rooms, pens and blankets also go through stages. New small jobs: mending the tools, playing a tune by the fire.
- **A calmer day:** they gather only what is needed, small jobs take three times as long, and they set out for a stroll to a far place about once every two hours. Ten minutes of free time and ten minutes of building take turns while there is something to build.
- **Settings:** `works` in `config.json`; `{"off": true}` brings the old quick days back, and a site under way is then simply finished.
- **Test:** `python3 tests/test_works.py [house crew restart village bench calm must play]`, no model needed.

## The eras (`eras.py`)
Land opened beyond the first 20 areas belongs to the era it was opened in, for good (`"era"` in `atlas.json`). In the first such area with room the
heroes settle: they learn the old skills by doing them, put up the era's buildings and raise its great work. Built: era 1, Prehistory, and era 2, the Ancient world, which begins with the feast that ends the first.
- **The era ends** when all four are reached: points for finished tasks (60), buildings (2), the great work (12 stones), areas (8). Then both hold a feast.
- **Points** are in `deeds.jsonl`, one line per finished thing, never twice. Values: `DEEDS`. Everything about an era is one entry in `ERAS`.
- **Look:** `static/era1.js`, only for areas of era 1. Its drawings stay as they are: a later era gets a file of its own. `art.js` must not change either; `tests/test_eras.py old_look` checks its fingerprint (of everything before the document scene, which stands at its end).
- **What an era calls its own** is in its entry in `ERAS`: the building that is the bed, the bench (one more of each good made there), the place of study and the place where the news is told (`bed`, `bench`, `study`, `news`), and the words for raising a part of the great work, telling the news, looking something up and the feast (`say`). `Eras.custom()` reads them. A bed of an earlier era stays a bed; study and news belong to the settlement they live in now.
- **The Ancient world** (`era2_table.py`): 80 points, 2 of 4 buildings, 12 parts of the aqueduct, 8 areas. Skills: mud bricks, pots, writing on clay, arches. The brick house is the bed, the pottery the bench, the tablet house the study (each kept note is a tablet), the herald stone tells the news. Two new goods, mud bricks and pots, are in `items.py`. Its numbers are first guesses.
- **Other peoples** (`neighbours.py`): in Ancient land one people settles in every other area before the heroes get there (ibis, cat, goat and bull folk). They and the page learn of a people when a hero sets foot there; the bell tells it once. Where a villager is follows from the clock alone, so they cost nothing. `"eras": {"neighbours": false}` leaves them out.
- **Villagers** (`villagers.py`): the heroes' own settlements have people too. One comes to live there with each building of the age that stands (the bell tells it), and one more when the great work is whole: five at most in a settlement, each with a trade that fits their building (`TRADES`, a row for every era; an era without one has plain villagers). They stay when the heroes move on to the next age. By day each is at work by their building, goes to the fire or to see another; at night and during a boss fight they are indoors. A hero at the settlement is told who lives there. Like the other peoples they have no trade, quests or thoughts, and where they are follows from the clock alone. `"eras": {"villagers": false}` leaves them out; with the ages off there are none. Drawn by `static/villagers.js` in the clothes of the settlement's age.
- **The Middle Ages** (`era3_table.py`): 100 points, 2 of 4 buildings, 12 parts of the towered bridge, 8 areas. Skills: framing with beams, forging iron, copying books, building a water wheel. The timber house is the bed, the smithy the bench, the scriptorium the study (each kept note is a book on its shelf), the bell tower rings out the news. Two new goods, beams and ironwork, are in `items.py`; the scriptorium's parchment is hides, a skill of Prehistory. Its numbers are first guesses. News reels are made on a market square (`studio.CRIER`); an outage is a dragon.
- **An era begins only when it is drawn:** `DRAWN` in `eras.py` names the last era the page has pictures for, now 3. After the feast of that era the world waits, and the page says that the next age is being prepared; no new land opens. When the next era's pictures are in, raise `DRAWN`: the game moves on at its next start.
- **Look of a later era:** a file of its own, `static/era2.js` with the low-poly buildings in `pieces.js`; the peoples in `folk.js` and `folk_pieces.js`. `game.js` picks by era from one table, `ERA_LOOK` (settlement, dress, boss, news scene, how a part of the great work rises); signs over their heads go into `ERA_SIGN`. The Middle Ages are `static/era3.js` with their four buildings in `pieces3.js`, low-poly like the Ancient ones (each made from a hand drawing of the game's, and the game still draws over them what changes: the books on the scriptorium's shelf); the great work, the ground and the people are drawn by hand in flat faces. It is the first era in which things cast shadows (all the same way), road and water have soft edges, and smoke rises; what moves in a settlement (smoke, the bell, the water wheel) is the look's `live`. A further era is a line in each table and a drawing file. A building much taller or narrower than its plot says so on its drawing (`THING.belltower.tall`, `.body`, `.top` in `era3.js`): its site rises to that height, a boss's cracks stay on its walls, and its upper part is drawn once more after whoever stands behind it. Where the low-poly look comes from is in the README's [Credits](README.md#credits).
- **Settings:** `eras` in `config.json`; `{"off": true}` hides the settlement and keeps everything saved. A building or a part of the great work that is under way then waits as it is (`aside` under `works` in `journal.json`) and goes on where it stood once the ages are back.
- **Test:** `python3 tests/test_eras.py [ground skills whole second deeds safe gates desk old_look play]`, no model needed; `second` plays both eras by script. `python3 tests/test_neighbours.py` for the peoples, `python3 tests/test_villagers.py` for the heroes' own villagers.

## The end of a world (`cataclysm.py`)
A world can end, and only you end it: on the Desk, in the part "Village", the card "The end of this world". The game never begins it by itself.
- **What comes** is your choice or left open: a great flood, a wall of fire, strangers from the sky, a horde of riders, a blast brighter than the sun, a winter without end (`KINDS`). Left open, it is never the same twice in a row.
- **The last hour.** At the next calm moment (no quest, no boss, not at night) the horn sounds. Fern and Moss ring the bell at the camp, then go round and warn everyone who lives in the land: the settlement, each neighbouring people, the old settlements. Then they write down what they have learnt, and all go to the shelter that fits what is coming: the ark, the wet cave, the burrow, the hill fort, the deep cellar, the snow house. It stands on the home screen, east of the camp. The warning lasts at least `warn_minutes`. No model is needed for any of it, and nobody has to be watching.
- **Calling it off** is possible on the Desk until it strikes. An alarm of the real house calls it off by itself: a real outage comes first.
- **The strike** takes the world. Its own files (`journal.json`, `atlas.json`, `coins.jsonl`, `deeds.jsonl`, `made.jsonl`, `discoveries.jsonl`) are moved whole into `worlds/<number>-<kind>/`; nothing is deleted. A new land is made from another seed around the same home, and the program starts anew by itself, the same way as a new start asked for in "Settings". The Desk with its tasks, notes and studies, the dreams, the record of real fights, the ledger and your settings stay as they are. To go back: stop the game, move the files of `worlds/<number>-<kind>/` back into the game's folder, and take the last entry out of `lore.json`.
- **What they carry** is in `lore.json`, one entry per world: the age they had reached, the ages finished, the skills of the ages they had mastered, what they had built and invented. A copy goes to the Desk as a report, and to your note store (`store`) as a fact tagged `lore`, if there is one; the game itself reads `lore.json` alone. If the copy cannot be sent, it is tried again every ten minutes.
- **The next world goes a little faster.** A skill of the ages they had mastered before takes one lesson fewer, and every age asks for `quicker` percent fewer points for each world lived through, `most` percent at the most (10 and 30). When the new world begins they climb out of the shelter and say what they still know, once.
- **Everyone walks to the shelter:** when a hero has warned a place, those who live there set out: the villagers of the heroes' settlements and the other peoples alike. The state's `doom.flee` holds, for each warned area, when it was warned and the way from its fire to the camp (`way_out()` in `villagers.py`); the page (`static/villagers.js`) lets each set out a moment after the one before and walk fast enough to be inside before it strikes. A place no way leads out of keeps its people at home until the door is shut. Called off, everyone is back at their work.
- **The page:** `static/doom.js` has, for each kind, its shelter, its signs in the sky and its strike; the state's `doom` says which kind and how far it is, and `world` counts the worlds. A new kind is an entry in `KINDS` and one in `DOOM` there; `tests/test_cataclysm.py rules` checks that both are whole.
- **Test:** `python3 tests/test_cataclysm.py [rules whole off desk page]`, no model needed; `desk` starts the real program, ends its world and waits for it to come back in world 2.

## Nights and dreams (`night.py`)

From 23:00 to 07:00 by your clock the heroes sleep in their cottages. From 22:00 they stay around home and begin no news reel. An alarm, a quest or a Desk question
"for right now" gets them up; after that they go back to bed. Watching the outages does not depend on this and goes on all night. The model rests as well: it is
started for a dream, every 15 minutes, and stopped again.

`"night": {"timezone": "Europe/Lisbon"}` in `config.json` turns it on; further keys: `from` 23, `to` 7, `evening` 22, `dream_minutes` 15, `off`. Without the entry there are no nights.

- Code picks what a dream is made of (a thing from the shelf or a building, a place they know, one odd thing about it) and refuses lines that do not end properly.
  Nothing from the Desk, a quest or the news goes in. After midnight dreams get stranger, a thing may come back, and an alarm in the night brings one bad dream.
- Dreams are for you to read. They change nothing, earn nothing and never enter what the heroes decide. `dreams.jsonl` keeps the last 14 nights and is part of the backup.
- The days of the coins, the market, the sweep and the news change at midnight in the same zone (`days.py`).

### The morning reel (`dreamreel.py`, `dreammaker.py`)

`"reel": true` inside `"night"`, together with `clips` (see Settings), makes about a minute of video from eight dreams, ready when they wake; the heroes watch it at the camp and the page plays it.

- **Pictures:** after every eighth of the night its best dream (bad, shared or returning first) becomes a clip of 16 frames: AnimateDiff through stable-diffusion.cpp,
  then cut down to 128 dots and 24 colours. About 2.5 minutes and 4.75 GB on an RX 7600 XT. It waits while a news reel is being made or, with a chat model on
  the same card, while somebody uses that. The rough look is wanted.
- **Sound:** every speech sound has its tone, folded into one octave per hero; captions appear with the tones. How a word sounds comes from `heroworld/dreams/voices.dict.gz`, the CMU
  Pronouncing Dictionary. The reel itself needs `ffmpeg` and the Python packages Pillow and numpy.
- With fewer than 4 clips there is no reel. Three hours after waking it is made of what there is. Files: `<desk_dir>/dreams`, 14 nights; the backup keeps a copy of every reel. Nothing is uploaded.
- By hand: `python3 heroworld/dreams/dreammaker.py clip job.json` and `python3 heroworld/dreams/dreammaker.py reel job.json`; the job fields are in `dream_tick`.

## The Desk
`/desk` on the game's address, with the key from `secrets/desk_key` (made at the first start): add knowledge bases (files or pasted text), questions and tasks, and review
the heroes' notes. "Now" sends both heroes to the library until it is read; "when free" is read in the library or by a fire while they roam,
and free tasks take the place of the hourly practice quest. Documents are kept as text in `desk_dir` (config.json), not as the original files.

A sign-in holds for 90 days in that browser and then asks for the key again. To end every sign-in at once, delete `secrets/desk_key` and
restart: a new key is made. The game speaks plain HTTP, so on anything wider than your own machine put a proxy with TLS in front and
give the game a name of its own there (`names`); the Desk's cookie is then marked for HTTPS only when the proxy sends
`X-Forwarded-Proto: https`.
A note is only kept if its quote really is in the text; whether the claim follows from the quote is for the reader to judge.
PDFs need the Python package `pypdf` (`pdf_python` names a Python that has it).
With `store` set to a note store of your own (see "The note store"; without one, notes simply stay on the Desk), notes go there as messages of source `hero-world` without an embedding, so other models are not given them. A note you
keep becomes a confirmed fact there, which they are given; binning it retracts the fact and blanks the message. Private items stay off the open
watch page, and out of the store unless kept. Backups go to `backup_dir`, see "Backup and restore".

The Desk has five parts, chosen at the top. Each one is laid out in equal columns.

| part | what is there |
|---|---|
| **Work** | The work directories: for each its prompt, settings and links on the left, its documents on the right. Below, what is parked and what could not be used, and the heroes' own prompts. |
| **Knowledge** | Knowledge bases, questions and tasks, as before. |
| **Reels** | News reels and what was learned on the farm. |
| **Health** | One tile for each part that runs beside the game: running, waiting, off, or "look at this". |
| **Inventory** | Each hero's pack, the storage places at home, tools, the camp shelf, the furniture, and the list of every thing there is. |
| **Village** | The three purses and where the coins came from, what the merchant would take, the real fights and what they broke, and how far the age has come. Reading only. |

### Studies
A question gets one answer. A **study** (the tab "Study" under Knowledge) is for a whole topic, such as "internet marketing: methods, how
results are measured, recent trends", and ends in files the heroes wrote:

1. From your topic the heroes draw up the number of questions you asked for (3 to 40, 12 as delivered). The questions come **from the topic
   alone**: nothing that is read later can add a question, so a text cannot send the heroes somewhere.
2. Each question is an ordinary question: looked up in the knowledge bases, the arXiv copy and the datasets you ticked, read piece by piece,
   with notes whose quotes are checked to be in the text. Your chat model is not asked: its few asks a day are yours.
3. Each answered question is written up as a **chapter**, a Markdown file: a short answer, what the sources say, what to do with it, what is
   left open, and below it the sources. The list of sources is put there by the code from the checked notes, not by the model.
4. From the chapters they draft an **agent file**, `AGENT.md`: role, what it knows, how it works, what to measure, open questions, each point
   with the number of the chapter it rests on.

The files are in `desk_dir/studies/<number>/` and can be downloaded from the opened study. The agent file is a draft for you: nothing uses
it by itself. What you want of it you put into the heroes' prompts yourself (see "The heroes' own prompts"). A question nothing was found
for, or whose chapter could not be written, gets none and is listed at the end of the agent file. "Now", "when free" and "not yet" pass on to a study's questions; deleting a
study deletes its questions, notes and files. A study that looks in a private knowledge base is private, as a question is.

Count on time: every question means look-ups at the camp's computer and up to some dozens of pieces to read. And read the result as what it
is: quotes that are really in the sources, put together by a small model whose conclusions nobody checked.

#### A helper for studies (`helper.py`)
With `helper` set in config.json, a bigger model on another machine of yours takes the long part, the reading and the writing, while it is
free. The heroes still do the look-ups at the camp's computer, and do all of it themselves while the helper is away. `{"url": "http://host:11434", "name": "the scribe"}` names an Ollama server (`/api/ps`, `/api/chat`). The helper is
used only:

- for studies, and never for a private one: what a private study reads stays on this machine. What other studies read (pieces of your
  knowledge bases, papers, dataset passages) is sent to that machine, so name only a machine of yours;
- with the model that is already loaded there (`model` to insist on one by name); nothing is loaded or swapped;
- one question at a time, with `rest_seconds` (2) between two;
- while it answers briskly. If it does not answer, has no model loaded, or an answer takes more than half of `slow_seconds` (120), because
  somebody else is using it or it is running hot, it is left alone for `away_minutes` (10) and the step goes back on the pile.

Of what the helper did, the tale tells the questions, each chapter and the agent file under its `name`, and the chapter says who wrote
it, with which model. The Health part has a tile
for it.

Tests: `tests/test_study.py` (the whole way from a topic to the agent file, what goes wrong on the way, what a helper may take, the helper
against a stand-in server, and the routes of a started game).

### Work directories (`workdirs.py`)
A work directory is a folder you fill and the prompt its files are worked with. `tasks/<name>.md` is a prompt that came with the code. What you
save on the Desk is written to `tasks/mine/<name>.md`, which goes first and which no update of the code touches; the version before each save
is kept in `tasks/mine/.history/` (the last 20). "Use the prompt that came with the code" puts yours into the history.

- **Prompt and settings.** Title, instruction (or boxes, for a directory that sorts), and the lines at the top of the prompt file as fields:
  rest between two quests, largest file, longest answer, same words, and off. They are read anew for every document.
- **Links.** One per line: a web address, or `kb:` and the name of a knowledge base on the Desk. They are kept in the prompt file under
  `## Sources`. A link with a name or password in it is refused. **Nothing opens a link by itself**, and the heroes are never shown one. Beside a
  web address is "Read into it": press it and the page is fetched once and added as a document to the knowledge base you chose (20 MB at
  most, and a link that sends on to another site is refused; so is one that leads into your own network, unless `local_links` is on).
- **Documents.** Drop files on the card or press "Add files" (up to the directory's largest file); it is the same as putting them into
  `tasks/in/<name>/`. The lists show what waits, what is being worked on and how far it is, and what is done, with a link to download each
  `.md`. "Park" moves a waiting file to `tasks/waiting/`; "Send" brings a parked one to a directory; "Try again" does so for a rejected one.
- **Do again.** On a finished or a half-done document. The quests and results of its first run are moved to `tasks/redone/<time>/`, the document
  goes back into the in folder, and the first `.md` stays (the new one gets a number). Refused while the heroes hold a quest of it.
- **A new directory.** Name, title, and whether each item gets something written for it or is sorted into boxes. Its prompt and folders are
  made. **The game works on `to-markdown` only, so far**: any other directory is kept and waits for its loader, and the page says so.

### The heroes' own prompts
Who each hero is (one line each) and the three texts they are told: on a quest, out in the world, in a fight. In braces `{h}` is the hero,
`{o}` the partner, `{c}` the character and `{sites}` the places of a quest; anything else in braces is refused, and so is a text without
`{h}`. What you change is kept in `tasks/mine/heroes.json` and used from the next turn on; empty a field and save to get back what `mind.py`
came with.

### Health and inventory
Health reads what the server already knows: since when it runs and which version, the heroes' model, the OCR model, the helper for studies, the documents, the age of
the last nightly backup (older than 26 hours is "look at this"), the shared store, the watch over services and sites, dream reels, news
reels. Inventory shows the packs and the storage places (see "What they own"); a number that has reached its limit is marked full. Below them
are the tools and the blanket, the camp shelf, and each hero's furniture with where every piece stands.

Village (`village.py`) reads the game's own records and changes nothing: each purse with what it saves for; the coins earned, by what
for, in all and today; the last twelve lines of the coin book; the leftovers the merchant would take, heap by heap with the price of a
piece and why (how rare, what it is made of), and what stays whatever is offered; the last twelve real fights from `sieges.jsonl` with
what was down, how each ended and how long it took; the buildings that stand broken; and the age: deeds, land, buildings, the great work,
lessons, and the ages before it. The Desk is behind its key, so the names of what was down are shown here; the watch page never gets them.
One card there does change something: "The end of this world" begins a cataclysm or calls it off, see "The end of a world".

Tests: `tests/test_workdirs.py` (prompts, files, doing again, the sign-in and every route without the key, the heroes' prompts). `tests/test_edges.py` starts a scripted game in a folder of its own and reads the Health tiles from it, and tries `paper_tool.py` and `check_sites.py` on stand-ins.

## Bosses: real outages
`wards.py` can watch services on this machine: Docker containers and systemd user units that you list in a file like `wards.example.json`
(`"wards": "wards.json"` in `config.json`; empty, as delivered, turns it off). It checks them every 30 s. Three bad checks in a row and a boss rises
at the ruins; the heroes drop what they do, except a running quest. Four scouting steps read the service's status, its log, the machine and what
depends on it. Every fight leaves a private report on the Desk, with anything that looks like a password or key blanked out.

**Nothing is restarted unless you say so twice:** `"wards_repair": true` in `config.json`, and `"repair": true` on that service in your file.
Only then is the heroes' blow a real `docker restart` or `systemctl --user restart`, and the boss falls when three checks in a row are good.
Even then never: what was stopped by hand, anything when 4 or more services fail at once, a web server marked `"nginx": true` whose own
`nginx -t` fails, a service whose check asks an address this machine does not have at that moment (the network link is down; restarted
then, it could stay deaf once the link is back; it gets a new look when the address returns), and anything after 2 tries per fight or 3 per day. Restarts are listed in `repairs.jsonl`. If the heroes are busy or asleep,
the "village bell" does each step after 150 s. To stop a service for longer, just stop it: it is reported once and left alone.

A fight that needs you can send a push message: `"ntfy": "http://127.0.0.1:8090/my-topic"`, the address of an ntfy topic. Empty = none.
The model picks among the steps on offer and writes one guess about the log for the report. It never sees or writes a command.

**What a boss breaks.** While a real boss stands it raids the village: every 12 s (8 s for a boss that harms more than one service) it
runs from the ruins to a building on the home screen, the nearest first, and strikes it: cracked walls, then smoke, then rubble, then on
to the next; three buildings at most, five for the bigger boss. So a short outage costs a few cracks and a long one leaves ruins. The
heroes' cottages and the garden are spared, and practice bosses break nothing. This is a sight and a record, not a rule: the buildings
keep working, nothing is a must for the heroes, and no repair of a service is slowed by it. The record is kept in `journal.json`
(`world.wreck`: the building's number, how bad, when, from which fight, and `free`: whether it can be repaired yet).

**Repairing it.** Nothing stands again by itself. After a win, everything from that fight can be repaired; what a boss broke before it
got away can be repaired once that service works. The village bell says so. From then on a hero at the camp finds "repair the kiln"
among the things to do, the worst building first: one step takes rubble to smoking, the next to cracked, the last makes it whole,
and a building that stands again counts as a small deed. Both may work on the same one. It costs a little energy and no goods, and
it is offered, never demanded: a village can stay in ruins for as long as the heroes have other things in mind. A building struck
again in a new fight waits until that fight is settled too. The code is `repair_*` in `heroworld/game/boss.py`.
The watch page gets only numbers (`wreck`, and the boss's `raid`), never the name of a service.

**Pages on other servers.** `sites.py` asks for public pages of yours every 5 minutes by the rules in a file like `sites.example.md`
(`"sites": "sites.md"`), which only you edit; a changed file is read at the next round, and one with a mistake in it leaves the last good rules
standing (the journal says why). `check_sites.py` decides pass or fail (`python3 heroworld/outside/check_sites.py sites.md` runs it once by hand; needs `dig`).
Three bad rounds in a row and a boss rises that can only be scouted: nothing is changed on another server, unless you set up the mending
below. Pages that begin to fail together are one boss; when all pages of a server fail, the boss is the server. This goes online: to your
pages, and to 1.1.1.1 and cloudflare.com to see whether this machine itself has a way out. Rounds without one do not count.

**Mending a page on another server.** Off as delivered, and it takes three things of yours to turn on. A page's rule says `mend: name`.
`"sites_gate": {"Fern": [...], "Moss": [...]}` gives each hero a command: best `ssh` with a key that may run one program on that server
and nothing else. And that program, the gate, is yours: it gets two words, one of `check`, `logs`, `start`, `restart`, `restore` and the
name, does what you wrote for them, and answers with one line of JSON, `{"ok": true, "say": "..."}`. `sites.example.md` says what each word
is meant to do. Then a fight over that one page goes on after the scouting: two of the looks also ask the gate (`check`, `logs`, words that
only read), the model picks the mending word that fits what was found (only one of the three can come out, and each is tried once at most
in a fight), the game checks the page again, and three good checks in a row win. `mends_a_day` in the rule (6 if it is not there) bounds the
tries in 24 hours; they are listed in `repairs.jsonl` with the restarts. Several pages failing at once, or a whole server, are only
looked at. The game sends nothing but those words, so what the heroes can do on your server is exactly what your gate lets them.

**The ledger.** `"ledger": {"every_minutes": 15}` writes a page of what the heroes really finished into the folder `ledger`
(`index.html`, and `ledger.json` with every entry), from the game's own books: buildings, great works and inventions by the names the game
made up; news reels, work from the Desk, gauge readings, sweeps and tidying as an entry with its time; and each fight that was won by
a repair as "Beat an outage" (`sieges.jsonl` lists how every fight ended). It never shows a text from the Desk, the name of a document,
of a service or of a page of yours, or what a reel said. `"source"` adds a link at the bottom. With `"to": "user@host:folder"` the two
files are also copied there with `rsync` over `ssh`, into `folder/good` always and into `folder/www` only while the page at `"url"` shows
the ledger. So a page you broke on purpose stays broken until it is mended, and `good` is what the gate's `restore` should put back.
Nothing else is sent and nothing there is removed.
`practice_boss_hours`: how often well-equipped, rested heroes fight a practice boss, which touches nothing (0 = never).

## Tying activities to something real
`hooks.py` has one empty function per activity (explore, gather, mine, dig, cut, pick, make, build, hunt, fish, cook, camp, sleep, read, lookup), called each time the heroes do it.
Text it returns is shown on the page as a discovery and kept in `discoveries.jsonl`. The model never sees it.

## Making the world bigger
The world is `atlas.json`: at first 20 screens of 40x24 tiles, four drawn by hand and the rest generated from the seed. Growing only adds screens
and opens ways to them; what is there stays. Keep `atlas.json`: without it the world starts again with the first 20. To add a whole row or
column by hand, stop the game first: `python3 -m heroworld.atlas.worldgen grow west` (or east, north).

## Backup and restore
With `backup_dir` set, at every start and every 6 hours two files are written to `backup_dir`, one pair per weekday: `desk-<day>.db` (the Desk) and
`world-<day>.tar.gz` (map, journal, coins, points of the era, things made, what the heroes carried out of earlier worlds and those worlds' files, news and sweep records, repairs, quests, results,
your settings (`config.json`, the service list, `sites.md`), `hooks.py`, the chapters and agent files of studies). A copy is read back before it replaces the last one. If the backup disk is missing, nothing is written and
the log says "backup failed". Dream reels are copied to `dreams/` in there, each once, and stay
after the game has dropped its own after 14 nights. Not in it: the Desk key, the news films (they are in the news archive) and the code.

To restore, with `thu` as the day: `systemctl --user stop hero-world`, then
`tar -xzf <backup_dir>/world-thu.tar.gz -C ~/hero-world`. For the Desk, move `desk.db`, `desk.db-wal` and
`desk.db-shm` out of `desk_dir`, then copy `desk-thu.db` there as `desk.db`. Then `systemctl --user start hero-world`.

## Backend work, acted out
`studio.py` holds the look of each era for making a reel (`LOOKS`); an era without an entry uses the modern studio. In Prehistory
the reel is made at the story fire, a service outage is a mammoth, and sweeping is done with a leafy branch (`static/era1.js`).
Research at the painted cave and drumming the news are in `eras.py`. The signals are the same in every era.

**Everything they do is to be seen.** Each activity (`doing` of a hero) has a picture on the page: a sign over the head (`SIGN` in
`static/art.js` and `static/era1.js`), a pose, or, when they are inside a cottage, their face at its window with the sign over the roof
(`within`). `signOf()` picks the sign: first by what is being made (`CRAFT_SIGN`: flint, hides), then the age's own version (`SIGN1`), then the
common one. A new activity without a picture fails `python3 tests/test_world.py seen`; add its sign to `era1.js` or a file of its own, since `art.js` is
kept as it was for the old areas.

## Files

`server.py` starts everything and stays beside the lived world; the rest of the code is the package `heroworld/`, one folder to a
part of the game. What the game keeps (`config.json`, `atlas.json`, `journal.json`, `secrets/`, `tasks/`, the Desk's folder) lies in
the game's own folder beside `server.py`, never inside `heroworld/`. In the code a module is named with its folder:
`from heroworld.game import craft`.

| file | what it is |
|---|---|
| `server.py` | The start: puts the game together, starts what runs beside it, serves the pages and ends it all in order |
| `hooks.py` | What the heroes' activities mean outside the game |
| `heroworld/__init__.py` | Says where the game's folder is (`ROOT`) and lists the folders below |
| `heroworld/app.py` | The game put together: every part made from the settings and handed to the others; when the model is wanted, what a restart would cut short, the state and the map for the page |
| `heroworld/page.py` | The web side: the watch page with its files, state, map and films, and the door to the Desk |
| `heroworld/config.py` | Every setting with its value when `config.json` does not name it, and the reading of `config.json` |
| `heroworld/mind.py` | The heroes' mind |
| `heroworld/days.py` | One calendar for everything that counts by the day |
| `heroworld/kept.py` | The watch page's state and map are built once for each change of the game, for everyone who asks |

**`heroworld/atlas/`: the land**

| file | what it is |
|---|---|
| `land.py` | The land as the game uses it |
| `startmap.py` | For the tests: the starting map, however far the real one has grown |
| `worldgen.py` | Makes the land, screen by screen, and keeps it in atlas.json |

**`heroworld/things/`: what can be owned**

| file | what it is |
|---|---|
| `c235.py` | C235 little-endian burst storage and checked normalization |
| `items.py` | Every thing the heroes can carry or keep, listed once |
| `relics.py` | The record every made thing carries |
| `runes.py` | The rune every made thing bears |
| `stores.py` | Packs, storage and what is kept one by one: the four operations that change what they own |

**`heroworld/game/`: the rules of the world and the heroes' turns**

| file | what it is |
|---|---|
| `boss.py` | Boss fights, real and practice |
| `craft.py` | Materials and making |
| `era2_table.py` | The second era as the engine reads it |
| `era3_table.py` | The third era as the engine reads it |
| `eras.py` | The eras |
| `cataclysm.py` | The end of a world, begun on the Desk, and what the heroes carry into the next |
| `growth.py` | The mainland grows with the village |
| `homes.py` | Inside the cottages |
| `husbandry.py` | The farm in Barleydown |
| `invent.py` | Inventing |
| `neighbours.py` | The other peoples of the Ancient era |
| `villagers.py` | The people of the heroes' own settlements, and everyone's way to the shelter when a world ends |
| `purse.py` | Coins |
| `leftovers.py` | What the merchant buys, and for how much |
| `village.py` | The village's records in one look, for the Desk's part "Village" |
| `shops.py` | What is on the shelves of the market today |
| `tidy.py` | Looking after the land |
| `wild.py` | Living out in the world |
| `works.py` | Work that takes time and can be watched |
| `world.py` | The world: rules, quests and the heroes' turns |

**`heroworld/dreams/`: nights, dreams and the morning reel**

| file | what it is |
|---|---|
| `dreammaker.py` | Turns dreams into clips and a morning reel |
| `dreamreel.py` | The morning reel |
| `night.py` | Night and dreams |
| `voices.dict.gz`, `voices.LICENSE` | How a word sounds, for the beep voices: the CMU Pronouncing Dictionary and its licence |

**`heroworld/outside/`: where the game meets something real outside it**

| file | what it is |
|---|---|
| `check_sites.py` | Run the rules in sites.md once and print pass or fail with the numbers behind it |
| `devbox.py` | The dev box in the game: when its imps come out, who goes, what is shown |
| `drills.py` | One drill at the dev box: the moves, the questions to the model, the rows that are kept |
| `errands.py` | Errands from outside: the asks in the folder `errands`, the offer on a hero's turn |
| `gauges.py` | The gauges: a traffic dashboard's figures, read in six areas |
| `ledger.py` | The ledger: a page for anyone to read of what the heroes really finished |
| `news.py` | The daily news quests |
| `sites.py` | Watches public pages of yours on other servers, by the rules in a file like sites.example.md (only you edit it) |
| `studio.py` | The news studio |
| `sweep.py` | The sweep |
| `wards.py` | Watches services on this machine, listed in a file of yours (see wards.example.json) |

**`heroworld/desk/`: the Desk**

| file | what it is |
|---|---|
| `desk.py` | The Desk: storage and the reading steps |
| `deskweb.py` | The Desk's web side |
| `health.py` | The Desk's health tiles: how each part that runs beside the game is doing |
| `drillbook.py` | The drills on the Desk: the list, your marks, the files |
| `pages.py` | Pages read from their picture |
| `scrolls.py` | Documents into Markdown: a folder you fill |
| `settings.py` | The Desk's part "Settings": the list of settings, what is hidden or locked, the checked change of `config.json` |
| `workdirs.py` | The Desk's work directories: prompts, links, documents; and the heroes' own prompts |

**`heroworld/computer/`: the camp's computer**

| file | what it is |
|---|---|
| `data_sets.py` | Hugging Face datasets you have fetched |
| `elder.py` | Asking your own bigger chat model, a few times a day and only while nobody else needs it |
| `helper.py` | A bigger model on another machine of yours that takes the reading and writing of studies while it is free |
| `paper_tool.py` | Asks the local arXiv copy ("arxiv" in config.json, its own library arxivdb and reranker) |
| `papers.py` | The world computer |

**Beside the code**

| file | what it is |
|---|---|
| `static/` | the page: `art.js` draws the first lands, `era1.js` Prehistory, `era2.js` with `pieces.js` the Ancient world, `era3.js` with `pieces3.js` the Middle Ages, `folk.js` with `folk_pieces.js` its other peoples, `imps.js` the dev box, `doom.js` the end of a world, `villagers.js` the people of the heroes' settlements and the walk to the shelter, `game.js` everything that moves |
| `tests/`, `tools/test.sh` | the tests; no model, card or network needed. `tests/root.py` is imported first by each: it opens the way to the code and knows the game's folder. On a machine busy with other work the tests wait longer (`patience()` in `root.py`, from the load for each processor, at most 6 times), and so does the limit of 110 seconds for a group |
| `tools/try_farm.py` | A separate copy of the world to watch the farm grow in one sitting |
| `tools/errand.py` | The asker's side of an errand, for a program of yours |
| `tools/format.sh` | lays all the code out the same way after a change, lines up to 120 characters: the Python with `ruff` (`ruff.toml`), the page's scripts with `clang-format` (`.clang-format`), the style sheets with `tools/format_css.py`, the two pages with `tools/format_html.py`. A page's layout leans on its sheet (what is a block, flex or grid there), so run it again after changing `display` in a sheet |
| `tools/same_code.py` | says whether a script or style sheet is still the same code after its layout changed (only spaces and line breaks may differ), and whether a page is still drawn the same (only spaces a browser does not draw may differ); `tools/format.sh` replaces a file only then. The tests read the page's scripts through it, without their layout (`tests/test_layout.py` tests both tools) |
| `tools/deploy.sh` | puts a tested copy on another machine of yours |
| `practice.json` | quests for when the inbox is empty |
| `tasks/to-markdown.md` | the prompt for documents into Markdown |
| `tasks/mine/` | what you changed on the Desk: prompts of the work directories, the heroes' prompts, and the versions before (kept by the backup, never overwritten by a deploy) |

# Parts that need services of your own
These were written against programs of the author's that are **not in this repository**: a local copy of arXiv with its search library, a list
of fetched datasets with keyword indexes, a gatekeeper that shares a second graphics card with a chat page, a news video pipeline and a note
store. All of them are off as delivered. The sections say what each part expects, and the code that talks to them is short; take them as
examples for services of your own.

## The camp's computer (arXiv)

A question on the Desk with "arXiv" ticked is looked up at the computer in the camp, by one hero at a time (`papers.py`):

1. Qwen turns the question into 3 or 4 searches. Those words come from the question alone, never from a text that was read.
2. `paper_tool.py` searches the local copy (the folder named in `arxiv`) through that copy's own library and Python. It only reads.
3. For papers newer than the copy, the same few words go to arxiv.org. A **private** question skips this step and stays on this machine.
4. The copy's own reranker sorts the finds. Up to 5 papers are kept; one below 0.7 is left out.
5. The heroes read the start of each paper and the 5 pieces that fit best, by the camp fire, any other fire or in the library.

Settings in `config.json`: `arxiv` (folder of the copy, empty = no computer) and `arxiv_live` (`false` = never ask arxiv.org).
`hooks.lookup(event)` is called after each search.

**What it expects.** `arxiv` names a folder that holds a file `arxiv.db` and a Python of its own, `venv/bin/python`. Everything the game
asks of the copy goes through `paper_tool.py`, started with that Python: one JSON question on stdin, one JSON answer on stdout. The file
as it is leans on the author's own library. To put a copy of yours behind the Desk, replace that one file and keep its three answers
(a paper is `{"id", "title", "abstract", "date", "authors", "relevance"}`):

    {"do": "local", "ids": [...], "phrases": [...], "since": a date or null, "root": the folder}
        -> {"named": [the papers of those ids], "papers": [up to 26 finds, best first], "until": the newest paper's date}
    {"do": "rank", "question": "...", "papers": [...]}
        -> {"papers": [the same, each with "relevance" from 0 to 1], "ranked": true}   or   {"papers": [...], "ranked": false, "why": "..."}
    {"do": "text", "id": "2401.01234"}
        -> {"text": the paper's full text as TeX or plain text, or null}

## The camp's computer (your datasets)
With "Your datasets" ticked, Qwen picks up to 3 of the Hugging Face datasets in `datasets` (config.json, a `datasets.json` list) by
their names; one that is named in the question is always used. `data_sets.py` searches their keyword indexes, read only, up to
15 seconds per dataset, and the reranker keeps the 6 passages that fit best. They are read like papers, with checked quotes. Nothing leaves
this machine.

**What it expects.** `datasets` names a JSON file: an object whose values are `{"name": "...", "db": "/path/to/index.sqlite", "chunks": 12000}`.
One with fewer than 500 chunks is left out. Each index is an SQLite file with a full-text table (FTS5) `chunks` that has the columns `text`,
`source` and `ref`. The reranker is the arXiv copy's (`"do": "rank"` above); without it the passages keep the order of the search.

## The camp's computer (your chat model)
With "Your chat model" ticked, a hero puts the question, and nothing else, to a bigger model on a second card (`big_card`, `elder.py`):

- through the chat page's API with code running, files, memory and all searches off. The page would keep the chat and copy it to the shared
  store, so the chat and the copies are deleted right after the answer. A **private** question goes to the gatekeeper's plain `/api/chat` instead.
- only the model that is already loaded; nothing is loaded or swapped. An answer from the gatekeeper's stand-in is refused.
- only when the card is free: nobody used the chat model for `chat_quiet_minutes` (10), and no program is doing work on the card. The card's
  own "busy" figure is not used, because it can stick at 100%. If you write on the chat page meanwhile, the heroes stop within seconds;
  another program may have to wait up to 2 minutes, the longest an answer may take.
- at most `chat_asks_a_day` (5) times in 24 hours, failed tries included. Set it to 0 to switch this off.

The answer is an opinion without sources: it shows on the Desk only, and never becomes a note or a fact. The rest of an answer does not wait for it.
`gatekeeper` in config.json is the gatekeeper's folder (for its key, log and chats, all only read); empty = off.

**What it expects.** Of the four parts this one is tied most closely to the author's programs, so read it as an example. `elder.py` asks:

- a gatekeeper on `127.0.0.1:11434` that takes Ollama's `/api/chat` with a key (`secrets/access_key` in its folder) and says in a header
  `X-Gatekeeper` when a stand-in answered; in its folder a log `requests.jsonl` (one JSON line for each request, with `ts` and `path`) and a
  folder `chats/` with one file for each chat on the page. From these two the game sees whether somebody used the model lately;
- the chat page's own API on the same address: `POST /ui/api/chats`, `/ui/api/send`, `/ui/api/stop`, and `GET` and `DELETE /ui/api/chats/<id>`;
- the model server on `127.0.0.1:11435`, whose `/api/ps` says which model is loaded;
- `big_card`: the card's PCI device number as Linux shows it in `/sys/class/drm/card*/device/device`. Whether a program is working on the
  card is read from the kernel's per-process figures (`fdinfo`), which the AMD and Intel drivers give.

The two addresses are written into `elder.py`.

## The note store (`store`)
`store` is the address of a store that other programs of yours read. The Desk sends it the heroes' notes and what you decide about them;
it never reads from it. Every call is JSON and answers with JSON:

    POST   /messages               a note: {"source": "hero-world", "external_id": "item-<n>", "title", "seq", "role": "assistant",
                                   "kind": "note", "model", "embed": false, "content", "meta": {...}}          -> {"id": ...}
    POST   /facts                  a note you kept: {"text", "kind": "fact", "status": "unconfirmed", "source", "written_by",
                                   "tags", "meta"}                                                             -> {"id": ...}
    POST   /facts/<id>/confirm     {"by": "user, on the Desk"}
    POST   /facts/<id>/retract     {"by": "..."}          when you bin a note you had kept
    DELETE /conversations/<id>     when an item is deleted on the Desk

A call that fails is tried again later; the note stays marked until it has gone through. Without `store`, notes simply stay on the Desk.

## News quests
**Off as delivered** (`news_a_day` is 0), and it stays an add-on: the game brings the heroes' side, you bring the pipeline that makes the
video. What yours has to offer is listed at the end of this section.

`news.py`, tests in `tests/test_news.py`. Up to `news_a_day` times a day the heroes ask the news pipeline (`news_url`) for fresh news, agree on a story, read it, have a reel made, check each line against the article, judge it and put it on the Desk (`desk/reels`). Nothing is published: every request says `upload: false`.
Settings in `config.json`: `news_a_day` (0 turns it off), `news_gap_hours`, `news_patience_minutes` (how long a step may wait before it is all they are offered), `news_card` (`"own"`: a unit `news-pictures.service` on `big_card`, up only while a reel is made; `"shared"`: a picture server that is always there), `news_pictures` (passed to the pipeline as it is). Restart `hero-world` after a change.
Room on `big_card` is measured first. If the pictures do not fit beside the chat model, the gatekeeper's `/gk/card` takes it off and puts it back when the reel is done, or when this program stops for any reason.
State: `news.json`. It is safe to restart in the middle of a reel.

**Reels and outages.** With the watch over services or pages on (see "Bosses"), a reel is not begun while something watched is down:
during a fight, and after it for as long as the service or page still fails, for at most an hour per outage (`HOLD` in `news.py`; what
you stop on purpose for longer does not stop the news). The feed says that the reel waits and when it is picked up again. Heroes at work in
the studio set it aside when a boss rises and sit down again afterwards; picking, checking and judging wait in the same way. A run the
pipeline is already making is not stopped, it goes on by itself. If it breaks while something is down, that try does not count against
the story (twice at most, `SPARED`), and the same story is made again once all is well.

**What your pipeline has to offer**, at `news_url`, all as JSON:

| request | what the game expects |
|---|---|
| `POST /news/api/collect` | starts collecting news |
| `GET /news/api/collect` | `state` (`running` while it collects) and `articles`, each with `id`, `title`, `text` (1,000 characters or more), `source`, `url` and, if any, `image` |
| `POST /api/preprocess`, then `GET /api/preprocess/<article id>` | optional preparation: `status` (`completed` or `failed`) and a `result` that is handed back with the next request. If it fails the reel is made without it. |
| `POST /api/generate` | starts one video from the article and answers with a `run_id`. The game always sends `upload: false`. |
| `GET /api/runs/<run id>` | `status`, at the end `completed` or `failed` |

In the folder `news_output/<run id>/` the game reads `final.mp4`, `state.json` (its `script`, and the step for the studio scene),
`subtitles.srt` and `images/`. For the pictures: with `news_card` `"own"` a systemd user unit `news-pictures` (a stable-diffusion.cpp server on
port 7862) is started on `big_card` for each reel and stopped after it; with `"shared"` the game starts nothing and leaves the pictures to
your pipeline. Moving a chat model off the card to make room needs a gatekeeper of the author's kind (`gatekeeper`), which is not included:
without one, give the pictures a card with 7.5 GB free.

### The news studio
`studio.py`, tests in `tests/test_studio.py`. While a reel is made both heroes are in the studio: one anchors, one works the camera, and they swap with each reel. The step on screen comes from the run's own `state.json` and `images/` (a picture has its final name only after the pipeline's checks), so nothing is shown that has not happened. No model is asked in there, it costs no food or energy, and the heroes' lines are fixed ones about the craft, never about the story. The reel's words go to the page only. A siege, a Desk quest or hunger pulls a hero away; practice fights wait. If the picture card is busy for more than two minutes they go out again. An error in the scene is logged as `studio:` and cannot touch the reel. The page gets the pictures shrunk to 48x84 from `/backdrop/<run>/<n>.png`, only while that run is on; this needs Pillow, without it the backdrops are plain.

## The gauges (`gauges.py`)
The figures of a traffic dashboard of yours, in six areas, three for each hero. `config.json`:

    "gauges": {"url": "http://127.0.0.1:8787/api/state", "every_hours": 6, "patience_minutes": 30, "ignore": ["logpush", "logpull"], "limits": {"slow_ms": 3000}}

`url` is where the dashboard gives its state as JSON (a Cloudflare zone poller: hourly and daily requests, origin timing, status codes,
firewall events, token, certificates). The game only asks that one address (GET, no key, no cookie) every quarter of an hour, and nothing
is sent anywhere else. Empty or absent turns the part off.

| Area | Hero | What turns it to "watch" | What turns it to "act" |
|---|---|---|---|
| traffic | Fern | the last whole hour brought over 3 times the usual hour (the middle of the three days before) and at least 50 more; or nothing for three hours on a road that usually has 5 an hour | over 10 times the usual hour, and at least 500 |
| speed | Fern | the slowest tenth of the origin's answers in the last hour took over 2 seconds | the middle answer took over 5 seconds |
| threats | Fern | 20 firewall events in a day, or any request counted as a threat | 200 events |
| errors | Moss | 2% of a day's answers were 500 and up (at least 5) | 10% (at least 20) |
| cache | Moss | never: share from the cache, bandwidth, encrypted share | never |
| upkeep | Moss | the last reading is three intervals late; the token or a certificate runs out within 14 days; one of the dashboard's own readings fails | no reading for an hour, or no answer; the token is not active or runs out within 4 days; the zone is paused |

Code decides all of this (`read`); the heroes and the model see the area and one of three words, never a figure. `limits` changes the
numbers (the names are in `LIMITS`), `ignore` names readings of the dashboard that are allowed to fail, for example what its token was
never permitted to read.

**What the dashboard must answer.** No dashboard is included: write a small poller of your own that keeps its last readings and gives
them as one JSON object. The names are those of Cloudflare's own API and GraphQL fields, so a poller can pass most of it on as it comes.
Times are ISO 8601. A part that is missing costs only its own area, which then says that it has nothing to show.

    summary        {"finished": time of the last reading, "zone_name": "...", "steps": {"<reading>": {"ok": true}, ...}}
    poller         {"interval_s": 300}
    token_verify   {"result": {"status": "active", "expires_on": time}}
    zone           {"result": {"status": "active", "paused": false}}
    ssl            {"result": anything; every "expires_on" inside it counts as a certificate's end}
    analytics_1h   {"zone": {"series":   [{"sum": {"requests": n}}, ...]  one for each hour, oldest first, three days of them,
                             "totals24": [{"sum": {"requests", "pageViews", "threats", "cachedRequests", "bytes", "cachedBytes",
                                                   "encryptedRequests"}}]}}
    analytics_1d   {"zone": {"series": [...]}}  one for each day; the last is today
    origin         {"zone": {"origin_series": [{"dimensions": {"datetimeFifteenMinutes": time}, "count": n,
                             "quantiles": {"originResponseDurationMsP50": ms, "originResponseDurationMsP90": ms}}, ...]}}
    firewall       {"zone": {"events": [one for each event of the day], "by_action": [{"dimensions": {"action": "block"}, "count": n}]}}
    dimensions     {"zone": {"edge_status":   [{"dimensions": {"edgeResponseStatus": 200}, "count": n}, ...],
                             "origin_status": [{"dimensions": {"originResponseStatus": 200}, "count": n}, ...]}}
    dns_analytics  {"zone": {"by_hour": [{"count": n}, ...]}}

`board()` in `tests/test_gauges.py` builds a whole one for an ordinary day, and `python3 tests/test_gauges.py judged` shows what each figure does.

Every `every_hours` (6), outside evening and night, the village bell calls the two to the camp. Each checks their own three areas
("check the traffic gauge"), and when the last is done one report goes to the Desk, always private: every area with its word, who checked
it and its figures. A quiet reading is filed once a day; one that found something, every time. When an area turns to "act" in between, the
bell says so at once (once a day for each area) and a reading opens straight away. A dashboard that does not answer is upkeep's "act"; the
last figures stay on the Desk and are marked as old.

An alarm does not wait: from the bell on, a hero who is fit (food and energy over 25) is offered nothing but the check, or the way to the
camp, at any hour of the day except the night. An ordinary reading becomes as pressing once it has waited `patience_minutes` (30), but
not in the evening. A news step that has waited its time and a feast still come first.

The watch page shows the six areas with their word and nothing else: no figure and not the site's name. The figures are on the Desk's
Health part, behind the key. Nothing is restarted, changed or sent because of a gauge; to have the dashboard itself watched as a service,
put its unit into `wards.json`. The first reading of a day earns 5 coins and one point of the era (`"coins": {"pay": {"gauges": 5}}`). The state is kept in `gauges.json`, with a reading that is open: after a restart it is still open, and an alarm is still an alarm. Tests: `python3 tests/test_gauges.py`.

## The dev box (`devbox.py`)
A practice computer beside the camp that is broken on purpose now and then. `config.json`:

    "drills": {"database": "postgresql://user@host/name", "passfile": "...", "box": ["/path/to/command"], "a_day": 3}

`box` is a command of yours. It is started for every question, gets one JSON object on stdin and answers with one on stdout:
`{"do": "here"}` (is it in reach?), `"new"` (a fresh, working box), `"fault"` with `fault` and `seed` (break it), `"look"` and `"act"` with
`what` and a few names (the moves in `drills.py`), `"check"` (does a visitor get what they came for?), `"gone"` (throw it away). Let it be
something with nothing real in it and no way out. It answers with `good`, `seen`, `said`, or `error` when it cannot answer at all. Without
`box`, with `"a_day": 0`, or without a model there is no dev box in the world.

**An example is included**, `tools/example_box/`: a small shop of four real programs (page, app, store, worker) with settings, logs and
ports, ten faults, and every look and repair of `drills.py`. `box.py` makes it as a podman container without network, without rights and
with nothing of your machine in it but the two files of `inside/`, read only; it is thrown away after each drill and by itself after two
hours. To use it:

    podman pull docker.io/library/python:3.14-slim
    echo '{"do": "new"}' | tools/example_box/box.py          # {"good": true, ...}, then {"do": "gone"}

and `"box": ["/path/to/tools/example_box/box.py"]`. On another machine, let the command be an `ssh` whose key may start only that file.

**When.** Every quarter of an hour the game asks whether the box is in reach; when it is not, a cloth lies over it and nothing happens.
Otherwise the clock runs in every minute in which the heroes roam and nothing real is on: at least `gap` (90) minutes after the last
drill, then by chance, so that about `a_day` come up when that is so for `hours` (9) hours a day. Never the same fault twice running, and
the four that always look the same come half as often.

**An invitation.** The imps pop out, the bell rings once, and for `wait` (30) minutes "look into the dev box" is one more thing to do at
the camp, also in the ten minutes that otherwise belong to building or tidying. No duty and no pull that grows. One hero can go alone, the other can join at any step, and then they take turns. Up to 15 steps
or 10 minutes. If nobody comes, the imps climb back in, and that is all.

**Real work first.** An outage, a quest, a Desk question for right now, a gauge that needs a look at once, the news studio and the evening
call a drill off, between two steps. It pays no coins and no points of the era, and costs neither food nor energy.

What was really broken is kept in the store for the Desk (`cause`). The heroes, the model and the watch page never get it; the page shows
the kind of imp, what a visitor sees and the last moves. Rows that cannot be sent wait in `drills-waiting.jsonl`; the time of the last
drill is in `devbox.json`. Tests: `python3 tests/test_devbox.py`.

## Errands from outside (`errands.py`)
Another program on the same machine can ask the heroes for a hand and wait a moment for one of them: a program that draws
pictures, say, asks before each picture, and whoever is free paints it. Off unless `config.json` names a kind:

    "errands": {"kinds": {"picture": {"action": "paint a picture for the neighbour",
                                      "doing":  "painting a picture for the neighbour",
                                      "done":   "painted a picture for the neighbour",
                                      "bell":   "A picture is wanted. Whoever is free may paint it"}},
                "patience": 45}

`action` is what the hero may pick, `doing` and `done` are what the watch page shows, `bell` is what the village bell says
when an ask arrives. `patience`: seconds after which an ask nobody took is cleared away.

It works through files in the folder `errands` beside the save, so nothing new listens on the network. The asker writes
`<id>.ask` with `{"kind": "picture"}`; a hero who takes it renames it to `<id>.taken`; the asker removes it when its work is
done, and the hero is busy until then. `tools/errand.py` does the asker's side, as a `with` block in Python or around a
command in a shell:

    python3 tools/errand.py /path/to/hero-world/errands picture 30 -- your-command

The asker's work is never stopped by this. It waits only while the game says that the heroes are up (the file `open`, touched
about once a second while they roam), and only as long as it was told to; then it goes on with or without a hero.

The heroes are free to leave an errand: it is one more thing they may do on their turn, offered first. A hero in the
middle of long work is called away from it once for each ask, so that the offer reaches them in time. The game learns the
kind only. What the errand is about never reaches it, so it can neither steer the heroes nor show on the watch page.
Tests: `python3 tests/test_errands.py`.

## The sweep (`sweep.py`)
Once a day the heroes may clear out the news pipeline's old video files, one step at a time, in the library. `config.json`: `"sweep": "report"`
only counts and writes the list to the Desk, `"on"` does it (your decision), empty turns it off. Deleted: run folders over 7 days old whose
video is byte for byte the saved copy. Never touched: only copies, videos waiting for review or publishing, failed runs, pictures, settings.
`"sweep_move": true` also moves saved videos over 30 days old to `news_vault`; the news page only plays those once the pipeline's video folder follows symlinks. If a video does not play after a move, it is put back. Tests: `python3 tests/test_sweep.py`.
