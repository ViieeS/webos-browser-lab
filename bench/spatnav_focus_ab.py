#!/usr/bin/env python3
"""Spatial navigation A/B: the same keys on the same pages in two builds, the focused element after every key
(uilat.py focus), fresh throwaway profiles. Lines of the two builds must match.
usage: spatnav_focus_ab.py <out.txt> <tag A> <tag B>     e.g. chromiumtv+freshchromiumtv cr151p+freshcr151p
Needs TV_HOST and what uilat.py needs (tcprelay, evkeys, lighttpd).
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
P = "http://127.0.0.1:8099/pages"
D, U, L, R = "108", "103", "105", "106"
PAGES = [
    ("prune", f"{P}/spatnav_prune.html", [D] * 14 + [U] * 4),
    ("spatnav", f"{P}/spatnav.html", [D] * 3 + [R] * 2 + [D] * 11 + [L] + [U] * 3),
    ("wiki", f"{P}/wiki/en.wikipedia.org/wiki/Television.html",
     [D] * 11 + [R] * 3 + [D] * 31 + [U] * 6 + [R] * 2 + [L] * 2 + [D] * 4),
]

out, tags = sys.argv[1], sys.argv[2:4]
with open(out, "w") as f:
    for i, (name, url, keys) in enumerate(PAGES):
        for tag in (tags if i % 2 == 0 else tags[::-1]):   # alternate which build goes first
            # In a fresh profile about half of the launches lose the page after the first key (no page target with a
            # URL, uilat raises): such a run is not a result, so it is retried, and only a complete run is written.
            for attempt in range(1, 5):
                r = subprocess.run([sys.executable, os.path.join(HERE, "uilat.py"), "focus", tag, url, *keys],
                                   capture_output=True, text=True, check=False)
                if r.returncode == 0 and r.stdout.count(" key ") == len(keys):
                    break
            f.write(f"### {tag} {name} {url} (attempt {attempt})\n{r.stdout}{r.stderr[-300:] if r.returncode else ''}")
            f.flush()
print("done", out)
