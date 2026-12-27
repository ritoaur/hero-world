# Site rules

Copy this file to `sites.md`, put your own pages in it and set `"sites": "sites.md"` in `config.json`. Only you edit it: the heroes and the
model never change a rule or decide a result. Try it by hand with `python3 check_sites.py sites.md` (needs `dig`).
One `## name` per page; `key: value` lines.

A rule passes only if all of these hold, asked the way a visitor asks (public DNS): the status is `expect`; a redirect goes to `goes_to`;
the page contains `contains`; it answers within `max_seconds`; its certificate has `cert_days` or more left, both as a visitor sees it and on
the server itself. A page is looked at every `every_minutes`; after `fails_before_alarm` failures in a row there is an alarm, and one alarm for
the whole server if every page on it fails.

A page with `mend: name` may also be mended by the heroes, if `config.json` has `sites_gate` (see MANUAL.md, "Mending a page on another
server"). The gate is a program of yours on that server. It gets two words and answers with one line like `{"ok": true, "say": "..."}`:
`check name` (is its service running, does the page answer; reads only), `logs name` (the last lines of its log, with secrets taken out;
reads only), `start name` (start its service if it is not running), `restart name` (stop it and start it again), `restore name` (put the
last good pages back). Refuse every other word there, never put a word into a command, and write every call down.

## defaults
every_minutes: 5
fails_before_alarm: 3
max_seconds: 3
cert_days: 14
server: webserver
server_ip: 192.0.2.10

## example.com
url: https://example.com/
expect: 200
contains: Example Domain

## shop.example.com
url: https://shop.example.com/
expect: 200
contains: Our shop
mend: shop
mends_a_day: 6
