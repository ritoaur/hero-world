#!/usr/bin/env bash
# Puts this copy live:  tools/deploy.sh user@host backup-name [folder]
# Waits for a calm moment, backs the live folder up under backup_dir, copies the code, restarts, looks whether it came back.
# The lived world, the settings, the keys and hooks.py are never overwritten. Code that this copy no longer has is taken away there, but
# only files that git tracks there. Run tools/test.sh first.
# DRY=1 before it only shows what would change.
set -eu
[ $# -ge 2 ] || { sed -n 2,7p "$0"; exit 1; }
host=$1; name=$2; dir=${3:-hero-world}; cd "$(dirname "$0")/.."
[ -f server.py ] && [ -d heroworld ] || { echo "this is not a whole copy of the game; nothing done"; exit 1; }
case "$name" in *[!a-z0-9-]*) echo "backup name: small letters, digits and - only"; exit 1;; esac
# a leading / means the game's own folder only: the code has folders of the same names, such as heroworld/desk
keep=(/atlas.json /journal.json /lore.json /worlds /coins.jsonl /deeds.jsonl /dreams.jsonl /made.jsonl /discoveries.jsonl /news.json /sweep.json /gauges.json /devbox.json /drills-waiting.jsonl /repairs.jsonl /sieges.jsonl /ledger /quests /results /tasks/in /tasks/working /tasks/done /tasks/rejected /tasks/waiting /tasks/redone /tasks/mine /secrets /desk /errands /config.json '/config.json.before-*' /wards.json /sites.md /hooks.py /hero-world.service __pycache__ '*.log' '._*' .DS_Store .ruff_cache .git)
far() { ssh -n -o BatchMode=yes "$host" "cd ~/$dir && $1"; }
state='import json,urllib.request as u; c=json.load(open("config.json")); s=json.load(u.urlopen("http://%s:%s/state" % (c["host"], c["port"]), timeout=8))'

# hooks.py is yours and is kept as it is on every deploy, so it may differ from the repository's (if only in its layout)
changed=$(far "git status --porcelain | grep -vE ' (atlas|config)\.json$| hooks\.py$|^\?\? tasks/$' || true")
[ -z "$changed" ] || { echo "the live folder has changes that are not in git; nothing done:"; echo "$changed"; exit 1; }
for i in $(seq 240); do
  now=$(far "python3 -c '$state; c=json.load(open(\"news.json\"))[\"cur\"] or {}; n=None if c.get(\"held\") else c.get(\"stage\"); print(\"calm\" if s[\"phase\"]==\"roam\" and not s.get(\"boss\") and n in (None,\"check\",\"judge\",\"choose\") else \"busy\")'" 2>/dev/null || true)
  [ "$now" = calm ] && break; [ "$i" = 1 ] && echo "waiting for a calm moment"; sleep 10
done
[ "$now" = calm ] || { echo "never calm; nothing done"; exit 1; }
# code that this copy no longer has (a file that moved leaves its old self behind): only what git tracks there, so never the lived world
# (docs/ is left alone: a copy may come without the design notes)
gone=$(far "git ls-files" | sort | comm -23 - <(find . -type f -not -path './.git/*' | sed 's|^\./||' | sort) | grep -vE '^(hooks\.py|hero-world\.service|docs/.*)$' || true)
if [ -n "${DRY:-}" ]; then echo "calm; these files would change:"; rsync -rcni "${keep[@]/#/--exclude=}" ./ "$host:$dir/" | grep '^<f' || echo none; [ -z "$gone" ] || { echo "and these, which this copy no longer has, would be removed:"; echo "$gone"; }; exit 0; fi
far "b=\$(python3 -c 'import json; print(json.load(open(\"config.json\"))[\"backup_dir\"])')/$name; test ! -e \$b || { echo \"\$b exists already; nothing done\"; exit 1; }; rsync -a --exclude=/tasks/in --exclude=/tasks/working --exclude=/tasks/done --exclude=/tasks/rejected --exclude=/tasks/waiting --exclude=/tasks/redone ./ \$b/ && echo \"backup: \$b\""
rsync -rc "${keep[@]/#/--exclude=}" ./ "$host:$dir/"
[ -z "$gone" ] || { printf '%s\n' "$gone" | tr '\n' '\0' | ssh -o BatchMode=yes "$host" "cd ~/$dir && xargs -0 rm -f --" && echo "removed: $(printf '%s\n' "$gone" | wc -l | tr -d ' ') files this copy no longer has"; }
far "systemctl --user restart hero-world; for i in \$(seq 20); do sleep 2; python3 -c '$state; print(\"live:\", s[\"phase\"], {h: v[\"doing\"] for h, v in s[\"heroes\"].items()})' 2>/dev/null && exit 0; done; echo 'it does not answer: see journalctl --user -u hero-world'; exit 1"
