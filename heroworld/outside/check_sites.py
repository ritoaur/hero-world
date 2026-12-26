#!/usr/bin/env python3
"""Run the rules in sites.md once and print pass or fail with the numbers behind it. Looks only: GET requests.
usage: check_sites.py sites.md      exit code 1 if any rule fails"""

import http.client, re, socket, ssl, subprocess, sys, time
from urllib.parse import urlsplit


def load(text):
    defaults, rules, cur = {}, [], None
    for line in text.splitlines():
        if line.startswith("## "):
            name = line[3:].strip()
            cur = defaults if name == "defaults" else {"name": name}
            if cur is not defaults:
                rules.append(cur)
        elif cur is not None and (m := re.match(r"(\w+):\s*(.+)$", line)):
            cur[m[1]] = m[2].strip()
    return [{**defaults, **r} for r in rules]


def public_ip(host):
    out = subprocess.run(
        ["dig", "+short", "+time=3", "+tries=2", host, "@1.1.1.1"], capture_output=True, text=True, timeout=20
    ).stdout
    return next((l for l in out.split() if re.fullmatch(r"[\d.]+", l)), None)


def tls(ip, host):
    sock = socket.create_connection((ip, 443), timeout=10)
    try:
        s = ssl.create_default_context().wrap_socket(sock, server_hostname=host)
    except Exception:
        sock.close()
        raise
    return s, int((ssl.cert_time_to_seconds(s.getpeercert()["notAfter"]) - time.time()) // 86400)


def why(e):
    return getattr(e, "verify_message", None) or str(e) or type(e).__name__


def check(r):
    """(list of what is wrong, the numbers)."""
    u = urlsplit(r["url"])
    bad, got = [], []
    ip = public_ip(u.hostname)
    if not ip:
        return ["the name has no public address"], got
    try:
        start = time.time()
        s, days = tls(ip, u.hostname)
        c = http.client.HTTPSConnection(u.hostname, timeout=10)
        c.sock = s
        c.request("GET", u.path or "/", headers={"User-Agent": "site-watch", "Connection": "close"})
        res = c.getresponse()
        body = res.read(2_000_000).decode("utf-8", "replace")
        secs = time.time() - start
        c.close()
    except Exception as e:
        return [f"no answer: {why(e)}"], got
    got = [f"{res.status}", f"{secs:.2f}s", f"cert {days}d"]
    if res.status != int(r["expect"]):
        bad.append(f"status {res.status}, expected {r['expect']}")
    if "goes_to" in r and res.getheader("Location") != r["goes_to"]:
        bad.append(f"redirects to {res.getheader('Location')}")
    if "contains" in r and r["contains"] not in body:
        bad.append(f"page does not contain {r['contains']!r}")
    if secs > float(r["max_seconds"]):
        bad.append(f"slow: {secs:.1f}s")
    if days < int(r["cert_days"]):
        bad.append(f"certificate has {days} days left")
    if r.get("server_ip"):
        try:
            s, own = tls(r["server_ip"], u.hostname)
            s.close()
            got.append(f"server cert {own}d")
            if own < int(r["cert_days"]):
                bad.append(f"server's certificate has {own} days left")
        except Exception as e:
            bad.append(f"server's certificate: {why(e)}")
    return bad, got


def main(text):
    rules, failed = load(text), []
    for r in rules:
        bad, got = check(r)
        print(f"{'FAIL' if bad else 'ok  '} {r['name']:36} {'  '.join(got)}{'  <- ' + '; '.join(bad) if bad else ''}")
        if bad:
            failed.append(r)
    for server in {r.get("server") for r in failed}:
        if (
            all(r in failed for r in rules if r.get("server") == server)
            and sum(r.get("server") == server for r in rules) > 1
        ):
            print(f"ALARM: every page on {server} fails, so this is one alarm for {server}")
    print(f"{len(rules) - len(failed)} of {len(rules)} rules pass")
    return 1 if failed else 0


if __name__ == "__main__":
    text = globals().get("RULES") or open(sys.argv[1]).read()
    sys.exit(main(text))
