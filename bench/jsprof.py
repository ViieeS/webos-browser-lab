#!/usr/bin/env python3
"""Which JavaScript runs while keys are pressed in a page: V8's sampling profiler over DevTools, per script and per
function (self time). The page and the extensions' content scripts share the renderer's main thread, so this names
the script behind JS-driven cost that perf shows only as Blink calls (SelectorQuery, style recalc).
Needs TV_HOST, tcprelay <TV LAN ip> 9226 -> 9225, evkeys, lighttpd for the local page.
usage: jsprof.py <tag, e.g. chromiumtv or chromiumtv+noac> [scenario: a uilat scenario or idle, default keyscroll] [url]
"""
import collections
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uilat  # noqa: E402
from uilat import CDP, WebSocket  # noqa: E402

tag = sys.argv[1]
scenario = sys.argv[2] if len(sys.argv) > 2 else "keyscroll"
url = sys.argv[3] if len(sys.argv) > 3 else uilat.PAGE

uilat.start(tag, url).ws.sock.close()
targets = json.load(urllib.request.urlopen(f"http://{CDP}/json/list", timeout=20))
page = next(t for t in targets if t["type"] == "page" and t["url"].startswith("http"))
ws = WebSocket(CDP, "/devtools/page/" + page["id"])
n = 0


def call(method, params=None):
    global n
    n += 1
    ws.send(json.dumps({"id": n, "method": method, "params": params or {}}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get("id") == n:
            if "error" in msg:
                raise RuntimeError(f"{method}: {msg['error']}")
            return msg["result"]


call("Profiler.enable")
call("Profiler.setSamplingInterval", {"interval": 500})
call("Profiler.start")
t0 = time.time()
uilat.press(["w6000"] if scenario == "idle" else uilat.SCENARIOS[scenario])   # idle: same span, no keys
keys_s = time.time() - t0
time.sleep(3)   # work the keys only defer (an idle wait) lands here
profile = call("Profiler.stop")["profile"]
ws.sock.close()
uilat.fire(uilat.close_all())

nodes = {nd["id"]: nd for nd in profile["nodes"]}
deltas = profile["timeDeltas"]
self_ms = collections.Counter()
for sid, dt in zip(profile["samples"], deltas[1:] + [0]):
    self_ms[sid] += dt / 1000
by_func, by_script = collections.Counter(), collections.Counter()
for sid, ms in self_ms.items():
    cf = nodes[sid]["callFrame"]
    script = cf["url"] or "(native)"
    by_script[script] += ms
    by_func[f"{cf['functionName'] or '(anonymous)'}  {os.path.basename(script) or script}:{cf['lineNumber'] + 1}"] += ms
total = sum(self_ms.values())
print(f"{tag} {scenario}: {total:.0f} ms profiled")
print("== by script (self ms)")
for s, ms in by_script.most_common(12):
    print(f"  {ms:8.1f}  {s}")
print("== by function (self ms)")
for f, ms in by_func.most_common(25):
    print(f"  {ms:8.1f}  {f}")
# A native DOM call (querySelectorAll) has no script of its own: charge its time to the script that called it.
parent = {c: nd["id"] for nd in profile["nodes"] for c in nd.get("children", ())}
native = [f.split("  ")[0] for f, _ in by_func.most_common(25) if f.endswith("(native):0")
          and not f.startswith("(")][:3]
for name in native:
    callers = collections.Counter()
    for sid, ms in self_ms.items():
        if nodes[sid]["callFrame"]["functionName"] == name and sid in parent:
            cf = nodes[parent[sid]]["callFrame"]
            callers[f"{cf['functionName'] or '(anonymous)'}  {cf['url'] or '(native)'}:{cf['lineNumber'] + 1}"] += ms
    print(f"== callers of {name} (ms)")
    for c, ms in callers.most_common(6):
        print(f"  {ms:8.1f}  {c[:160]}")
# When it ran: during the keys it adds to their latency, after them it does not.
if native:
    at = collections.Counter()
    t = profile["startTime"]
    for sid, dt in zip(profile["samples"], deltas):
        t += dt
        if nodes[sid]["callFrame"]["functionName"] == native[0]:
            at[int((t - profile["startTime"]) / 5e5)] += dt / 1000
    print(f"== {native[0]} per 0.5 s (keys end at {keys_s:.1f} s, includes the telnet round trip)")
    for b in sorted(at):
        print(f"  {b / 2:5.1f} s  {at[b]:7.1f} ms")
