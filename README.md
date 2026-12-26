# Hero World

Two tiny heroes, Fern and Moss, live in a storybook world that you watch in your browser. Both are played by one small language model on a
spare graphics card. They explore, gather, build a village, keep animals, sleep and dream. Give them real work, such as a list to sort or a
question to read up on, and it becomes a quest.

Everything runs on your own machine. As delivered, nothing goes online and nothing outside the game's folder is touched.

![The watch page: the village by the river, both heroes with food, energy and pack, the tale so far, the age and the map](watch-page.png)

*The watch page of a trial world with scripted heroes (`python3 try_farm.py 3`).*

## Start
You need Python 3.9 or newer, and nothing else.

    python3 server.py

Then open http://127.0.0.1:8330. Without a model the heroes follow a simple script: enough to see the world, the village and the page.
They rest while nobody has the page open.
The world is made on the first start and kept in the game's folder; stop with Ctrl-C and the next start carries on where it was.

## Give them a mind
The heroes are played through `llama-server` from [llama.cpp](https://github.com/ggml-org/llama.cpp), with any small instruction model in
GGUF form. The game was made with Qwen3.5-4B at 8 bits: a 4.5 GB file that takes about 5.3 GB on the card. In a file `config.json`
beside `server.py` (git leaves it alone; `config.example.json` is a start):

    {"model": "/path/to/qwen3.5-4b-q8.gguf", "mind": {"server": "/path/to/llama-server", "name": "Qwen"}}

The game starts and stops that server by itself, so the card is free whenever the heroes rest. Or point it at a server you run yourself
(start it with `-np 3 --jinja`):

    {"mind": {"url": "http://127.0.0.1:8080", "name": "Qwen"}}

The model only ever returns text. It picks from lists of actions that the code offers and writes the heroes' lines; it has no tools, runs
no code and touches no files.

## What is in it

| part | as delivered | needs |
|---|---|---|
| The world: exploring, village, inventions, market, homes, farm, eras | on | nothing |
| Quests from files, and the Desk for tasks, questions and texts to read | on | nothing; PDFs need `pypdf` |
| A folder that turns PDFs, Word and HTML files into Markdown | on | a model; PDFs need `pypdf`. With `ocr` set, an OCR model reads PDF pages from their pictures instead |
| Nights and dreams | off | a time zone in `config.json` |
| Morning reel of the night's dreams, with beep voices | off | stable-diffusion.cpp, two picture models, ffmpeg, Pillow, numpy |
| Bosses: outages of your own services, as fights | off | a list of your services |
| Watching your public pages | off | a list of your pages; goes online to look at them |
| Gauges: the figures of your site's traffic, checked by the heroes | off | a dashboard of your own that gives its readings as JSON |
| The dev box: practice outages on a throwaway machine | off | a command of yours that makes, breaks and checks such a machine; `tools/example_box/` is one, with podman |
| Errands: another program of yours asks the heroes for a hand and waits a moment for one of them | off | a program of yours that asks; `tools/errand.py` is the asker's side |
| arXiv look-ups, datasets, a bigger chat model, news reels | off | services of your own that are not included |

`MANUAL.md` has every setting and how each part works.

## Before you open it to others
- **The watch page has no login.** Anyone who can reach the address sees the heroes, their journal and the quest on screen. As delivered only
  this machine can. Mark a quest or a Desk item private and its text stays off the page.
- **The Desk** (`/desk`) is behind a key that the game makes at the first start, in `secrets/desk_key`. The game speaks plain HTTP:
  beyond your own network, put a proxy with TLS in front and list the name it is reached by under `names` in `config.json`.
- **The Desk can change the settings** (its part "Settings"), but as delivered not the ones that decide which programs the game runs
  or which folders outside its own it changes, and never a key or a password. `desk_settings` in `config.json` sets how far it goes;
  see "Settings on the Desk" in `MANUAL.md`.
- **Restarting services is off.** The boss fights only look and report unless you turn repairs on, service by service.
- **What can go online, only once you turn it on:** the site watch (your pages, and 1.1.1.1 and cloudflare.com), arXiv look-ups (a few
  search words to arxiv.org, never for a private question), push messages to an ntfy address you give, and whatever your own services do.

## Tests

    tools/test.sh

Runs every test group at once, in about a minute and a half. No model, graphics card or network is needed.

## Where it has run
Made and run on Ubuntu with AMD cards through Vulkan. The tests and the scripted world also run on macOS. The parts that read a card's
memory, watch services or make dream clips are for Linux.

## Licence
Copyright (C) 2026 Rito Aur.

GPL-3.0, see `LICENSE`. The word list behind the beep voices, `voices.dict.gz`, is the CMU Pronouncing Dictionary under its own licence, see
`voices.LICENSE`. Models are not included and have licences of their own: Qwen3.5-4B is Apache-2.0, the AnimateDiff motion modules are
Apache-2.0, and `MirageML/lowpoly-game-building` is CreativeML OpenRAIL-M.
