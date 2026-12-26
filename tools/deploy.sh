#!/usr/bin/env bash
# Puts this copy live:  tools/deploy.sh user@host backup-name [folder]
# Waits for a calm moment, backs the live folder up under backup_dir, copies the code, restarts, looks whether it came back.
# The lived world, the settings, the keys and hooks.py are never overwritten. Run tools/test.sh first.
# DRY=1 before it only shows what would change.
set -eu
[ $# -ge 2 ] || { sed -n 2,6p "$0"; exit 1; }
host=$1; name=$2; dir=${3:-hero-world}; cd "$(dirname "$0")/.."
case "$name" in *[!a-z0-9-]*) echo "backup name: small letters, digits and - only"; exit 1;; esac
keep=(atlas.json journal.json coins.jsonl deeds.jsonl dreams.jsonl made.jsonl discoveries.jsonl news.json sweep.json gauges.json devbox.json drills-waiting.jsonl quests results tasks/in tasks/working tasks/done tasks/rejected tasks/waiting tasks/redone tasks/mine secrets desk config.json wards.json sites.md hooks.py hero-world.service __pycache__ '*.log' '._*' .DS_Store .ruff_cache .git)
far() { ssh -n -o BatchMode=yes "$host" "cd ~/$dir && $1"; }
state='import json,urllib.request as u; c=json.load(open("config.json")); s=json.load(u.urlopen("http://%s:%s/state" % (c["host"], c["port"]), timeout=8))'

# hooks.py is yours and is kept as it is on every deploy, so it may differ from the repository's (if only in its layout)
changed=$(far "git status --porcelain | grep -vE ' (atlas|config)\.json$| hooks\.py$|^\?\? tasks/$' || true")
[ -z "$changed" ] || { echo "the live folder has changes that are not in git; nothing done:"; echo "$changed"; exit 1; }
for i in $(seq 240); do
  now=$(far "python3 -c '$state; n=(json.load(open(\"news.json\"))[\"cur\"] or {}).get(\"stage\"); print(\"calm\" if s[\"phase\"]==\"roam\" and not s.get(\"boss\") and n in (None,\"check\",\"judge\",\"choose\") else \"busy\")'" 2>/dev/null || true)
  [ "$now" = calm ] && break; [ "$i" = 1 ] && echo "waiting for a calm moment"; sleep 10
done
[ "$now" = calm ] || { echo "never calm; nothing done"; exit 1; }
if [ -n "${DRY:-}" ]; then echo "calm; these files would change:"; rsync -rcni "${keep[@]/#/--exclude=}" ./ "$host:$dir/" | grep '^<f' || echo none; exit 0; fi
far "b=\$(python3 -c 'import json; print(json.load(open(\"config.json\"))[\"backup_dir\"])')/$name; test ! -e \$b || { echo \"\$b exists already; nothing done\"; exit 1; }; rsync -a --exclude=/tasks/in --exclude=/tasks/working --exclude=/tasks/done --exclude=/tasks/rejected --exclude=/tasks/waiting --exclude=/tasks/redone ./ \$b/ && echo \"backup: \$b\""
rsync -rc "${keep[@]/#/--exclude=}" ./ "$host:$dir/"
far "systemctl --user restart hero-world; for i in \$(seq 20); do sleep 2; python3 -c '$state; print(\"live:\", s[\"phase\"], {h: v[\"doing\"] for h, v in s[\"heroes\"].items()})' 2>/dev/null && exit 0; done; echo 'it does not answer: see journalctl --user -u hero-world'; exit 1"
