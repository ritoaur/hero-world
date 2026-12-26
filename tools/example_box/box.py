#!/usr/bin/env python3
"""An example of the dev box's command (MANUAL.md, "The dev box"): the gatehouse. One JSON question on stdin, one JSON answer on stdout.
Needs podman and, fetched once by you, the image named in IMAGE. Put  "box": ["/path/to/tools/example_box/box.py"]  into "drills" in
config.json, or a command of your own that reaches this file on another machine and can start nothing else there.
   {"do": "new"}   a fresh box, checked          {"do": "fault", "fault": "disk", "seed": 7}   break it
   {"do": "look", "what": "log", "name": "app"}  {"do": "act", "what": "restart", "name": "app"}
   {"do": "check"}  does it work?                {"do": "gone"}  throw it away                 {"do": "here"}  is there one?
The box: no network but its own, no rights, nothing of this machine but the two files in inside/, read only. All it writes is in memory."""

import json, os, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = os.environ.get("DEV_BOX", "hero-dev-box")
IMAGE = "docker.io/library/python:3.14-slim"
RUN = [
    "podman",
    "run",
    "-d",
    "--rm",
    "--name",
    NAME,
    "--pull",
    "never",
    "--init",
    "--network",
    "none",
    "--read-only",
    "--cap-drop",
    "all",
    "--security-opt",
    "no-new-privileges",
    "--user",
    "1000:1000",
    "--userns",
    "keep-id:uid=1000,gid=1000",
    "--memory",
    "256m",
    "--pids-limit",
    "96",
    "--cpus",
    "1",
    "--tmpfs",
    "/run/box:rw,size=4m,mode=0777,noexec,nosuid,nodev",
    "--tmpfs",
    "/run/box/data:rw,size=512k,mode=0777,noexec,nosuid,nodev",
    "--tmpfs",
    "/tmp:rw,size=4m,noexec,nosuid,nodev",
    "-v",
    f"{HERE}/inside:/box:ro",
    "-e",
    "PYTHONDONTWRITEBYTECODE=1",
    "-e",
    "BOX_ROOT=/run/box",
    IMAGE,
    "sleep",
    "7200",
]  # after two hours it goes by itself


def podman(*a, **k):
    return subprocess.run(["podman", *a], capture_output=True, text=True, timeout=60, **k)


def inside(q):
    r = podman("exec", "-i", NAME, "python3", "/box/inside.py", input=json.dumps(q))
    return (
        json.loads(r.stdout)
        if r.returncode == 0 and r.stdout.startswith("{")
        else dict(error="the box does not answer")
    )


def answer(q):
    do = q.get("do")
    if do == "here":
        return dict(here=podman("container", "exists", NAME).returncode == 0)
    if do in ("new", "gone"):
        podman("rm", "-f", "-t", "0", NAME)
    if do == "gone":
        return dict(ok=True)
    if do == "new":
        r = subprocess.run(RUN, capture_output=True, text=True, timeout=60)
        return inside(dict(do="setup")) if r.returncode == 0 else dict(error="no box: " + r.stderr.strip()[-200:])
    if do in ("fault", "look", "act", "check"):
        return inside({k: q[k] for k in ("do", "fault", "seed", "what", "name", "key", "value", "file") if k in q})
    return dict(error="that cannot be done here")


if __name__ == "__main__":
    try:
        a = answer(json.loads(sys.stdin.read(4000)))
    except Exception as e:
        a = dict(error=f"{type(e).__name__}"[:300])
    print(json.dumps(a))
