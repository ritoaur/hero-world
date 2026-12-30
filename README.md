# Hero World

Two tiny heroes, Fern and Moss, live in a storybook world that you watch in your browser. One small language model on a
spare graphics card plays them both. They explore, gather, build a village, keep animals, sleep and dream. Give them
real work, such as a list to sort or a question to read up on, and it becomes a quest.

Everything runs on your own machine. As delivered, nothing goes online and nothing outside the game's folder is touched.

![The watch page: the village by the river, both heroes with food, energy and pack, the tale so far, the age and the map](watch-page.png)

*The watch page of a trial world with scripted heroes (`python3 tools/try_farm.py 3`).*

## Start

You need Python 3.9 or newer, and nothing else.

```sh
git clone https://github.com/ritoaur/hero-world.git
cd hero-world
python3 server.py
```

Then open <http://127.0.0.1:8330>.

- Without a model the heroes follow a simple script: enough to see the world, the village and the page.
- They rest while nobody has the page open.
- The world is made on the first start and kept in the game's folder. Stop with Ctrl-C; the next start carries on
  where it was.

## Give them a mind

The heroes are played through `llama-server` from [llama.cpp](https://github.com/ggml-org/llama.cpp), with any small
instruction model in GGUF form. The game was made with Qwen3.5-4B at 8 bits: a 4.5 GB file that takes about 5.3 GB on
the card.

Settings live in a file `config.json` beside `server.py`. Git leaves it alone, and
[`config.example.json`](config.example.json) is a start:

```json
{"model": "/path/to/qwen3.5-4b-q8.gguf", "mind": {"server": "/path/to/llama-server", "name": "Qwen"}}
```

The game starts and stops that server by itself, so the card is free whenever the heroes rest. Or point it at a server
you run yourself (start it with `-np 3 --jinja`):

```json
{"mind": {"url": "http://127.0.0.1:8080", "name": "Qwen"}}
```

The model only ever returns text. It picks from lists of actions that the code offers and writes the heroes' lines; it
has no tools, runs no code and touches no files.

| your machine | you get |
|---|---|
| no graphics card | the world with scripted heroes |
| a llama.cpp server that already runs, anywhere | real heroes |
| one card with 8 GB | real heroes |
| a second card with 8 GB or more | the morning reel of their dreams as well |

[Which graphics cards you need](MANUAL.md#which-graphics-cards-you-need) in the manual has the settings for each row.

## What is in it

On from the first start:

- **The world:** exploring, a village, inventions, a market, homes, a farm, and eras that follow one another.
- **Quests and the Desk:** [quests from files](MANUAL.md#giving-it-a-quest), and [the Desk](MANUAL.md#the-desk) for
  tasks, questions and texts to read, and for [studies](MANUAL.md#studies): a topic worked through as many questions,
  each written up as a chapter in Markdown, with a draft of an agent file at the end. PDFs need `pypdf`.
- **Documents into Markdown:** [a folder](MANUAL.md#documents-into-markdown) that turns PDFs, Word and HTML files into
  Markdown. It needs a model, and `pypdf` for PDFs; with `ocr` set, an OCR model reads the pages from their pictures.

Off until you turn them on:

| part | what it needs |
|---|---|
| [Nights and dreams](MANUAL.md#nights-and-dreams-nightpy) | a time zone in `config.json` |
| [The morning reel](MANUAL.md#the-morning-reel-dreamreelpy-dreammakerpy) of the night's dreams, with beep voices | stable-diffusion.cpp, two picture models, ffmpeg, Pillow, numpy |
| [Bosses](MANUAL.md#bosses-real-outages): outages of your own services, as fights | a list of your services |
| Watching your public pages | a list of your pages; goes online to look at them |
| [Gauges](MANUAL.md#the-gauges-gaugespy): your site's traffic figures, checked by the heroes | a dashboard of your own that gives its readings as JSON |
| [The dev box](MANUAL.md#the-dev-box-devboxpy): practice outages on a throwaway machine | a command of yours that makes, breaks and checks such a machine; [`tools/example_box/`](tools/example_box) is one, with podman |
| [Errands](MANUAL.md#errands-from-outside-errandspy): another program of yours asks the heroes for a hand | a program that asks; [`tools/errand.py`](tools/errand.py) is the asker's side |
| arXiv look-ups, datasets, a bigger chat model, news reels | [services of your own](MANUAL.md#parts-that-need-services-of-your-own) that are not included |

[`MANUAL.md`](MANUAL.md) has every setting and how each part works.

## Before you open it to others

- **The watch page has no login.** Anyone who can reach the address sees the heroes, their journal and the quest on
  screen. As delivered only this machine can. Mark a quest or a Desk item private and its text stays off the page.
- **The Desk is behind a key.** The game makes the key at the first start, in `secrets/desk_key`; the Desk is at
  `/desk`.
- **The game speaks plain HTTP.** Beyond your own network, put a proxy with TLS in front and list the name it is
  reached by under `names` in `config.json`.
- **The Desk can change the settings**, but as delivered not the ones that decide which programs the game runs or which
  folders outside its own it changes, and never a key or a password. `desk_settings` in `config.json` sets how far it
  goes; see [Settings on the Desk](MANUAL.md#settings-on-the-desk).
- **Restarting services is off.** The boss fights only look and report unless you turn repairs on, service by service.
- **What can go online, only once you turn it on:**
  - the site watch: your pages, and 1.1.1.1 and cloudflare.com;
  - arXiv look-ups: a few search words to arxiv.org, never for a private question;
  - a helper for studies, if you name one: what a study reads goes to that machine of yours, never for a private study;
  - push messages to an ntfy address you give;
  - whatever your own services do.

## How the code is laid out

| where | what |
|---|---|
| `server.py` | the start: puts the game together, serves the watch page and the Desk, ends it all in order |
| `hooks.py` | yours: what the heroes' activities mean outside the game |
| [`heroworld/`](heroworld) | the game's code, one folder to a part: `atlas` (the land), `things`, `game` (the rules), `dreams`, `outside` (your services), `desk`, `computer` |
| [`static/`](static) | the pages and their drawings |
| [`tests/`](tests), [`tools/`](tools) | the tests, and the scripts that run, format and deploy |

What the game keeps (your settings, the map, the lived world, the keys) lies beside `server.py`, never inside
`heroworld/`. [Files](MANUAL.md#files) in the manual names every file.

## Tests

```sh
tools/test.sh
```

Runs every test group at once, in about a minute and a half. No model, graphics card or network is needed.

## Where it has run

Made and run on Ubuntu with AMD cards through Vulkan. The tests and the scripted world also run on macOS. The parts
that read a card's memory, watch services or make dream clips are for Linux.
[What it has been run with](MANUAL.md#what-it-has-been-run-with) lists the versions.

## Credits

The game's code and its hand drawings are its author's. It stands on the work of others:

- **The low-poly buildings.** The buildings of the Ancient world, of its four other peoples and of the Middle Ages
  (`static/pieces.js`, `folk_pieces.js`, `pieces3.js`) were made with the picture model
  [`MirageML/lowpoly-game-building`](https://huggingface.co/MirageML/lowpoly-game-building), a Stable Diffusion model
  taught the low-poly game building look with Dreambooth, each from a drawing of the game's own, then cut out and
  brought down to the game's dots. The model's card gives [behance.net/guutv](https://www.behance.net/guutv) as its
  image source: the look goes back to the work shown there. The dream clips of the morning reel use the same model.
- **The heroes' mind** is whatever model you give them. The game was made with Qwen3.5-4B, run by
  [llama.cpp](https://github.com/ggml-org/llama.cpp).
- **Reading documents** was made and measured with DeepSeek-OCR 2, also run by llama.cpp.
- **The morning reel** is made with [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp), an
  AnimateDiff motion module and `ffmpeg`.
- **The beep voices** take their sounds from the CMU Pronouncing Dictionary.

None of these models or programs is in this repository; each has a licence of its own, see below.

## Licence

Copyright (C) 2026 Rito Aur.

GPL-3.0, see [`LICENSE`](LICENSE).

- The word list behind the beep voices, `heroworld/dreams/voices.dict.gz`, is the CMU Pronouncing Dictionary under its
  own licence, see [`voices.LICENSE`](heroworld/dreams/voices.LICENSE).
- Models are not included and have licences of their own: Qwen3.5-4B is Apache-2.0, the AnimateDiff motion modules are
  Apache-2.0, and `MirageML/lowpoly-game-building` is CreativeML OpenRAIL-M.
