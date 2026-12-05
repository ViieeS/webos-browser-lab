#!/usr/bin/env python3
"""Records a PGO profile with the instrumented build (cr151/pgo-gen) installed as com.viiees.cr151p: one browser
session that goes through everyday use (live sites read with the wheel and the arrows, the omnibox, tabs, YouTube's
TV interface, local video), then a graceful close that writes the counters (pgo_tv.sh close).
Never closes the browser through SAM or kill: either cuts the 160 MB profile write short and leaves a corrupt file,
and the next session's merge then fails on it.
Pages kept out of the profile, for the A/B afterwards: the local Wikipedia "Television" page (uilat), Speedometer,
JetStream, MotionMark.
usage: pgo_record.py <session: sites|media|all>
Needs TV_HOST, tcprelay <TV LAN ip> 9226 -> 9225, lighttpd, evkeys, keepawake.sh, pgo_tv.sh in /media/developer/temp
(after `pgo_tv.sh prep`).
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench  # noqa: E402
import uilat  # noqa: E402
from inputlat import CENTER, WHEEL_DEV  # noqa: E402
from inspector import WebSocket  # noqa: E402

APP = uilat.APPS["cr151p"]
PGO_TV = "sh /media/developer/temp/pgo_tv.sh"
WHEEL = f"/media/developer/temp/evkeys {WHEEL_DEV} 120 {CENTER} w800 " + " ".join(
    ["r8:-1"] * 15 + ["w1500"] + ["r8:-1"] * 15 + ["w1500"] + ["r8:1"] * 8)
D, U, L, R, OK, BACK = "108", "103", "105", "106", "28", "1"
READ = ["w500"] + [D] * 12 + [U] * 4 + [R, L]
SITES = [
    "https://en.wikipedia.org/wiki/Organic_light-emitting_diode",
    "https://en.wikipedia.org/wiki/Main_Page",
    "https://www.bbc.com/news",
    "https://www.theguardian.com/international",
    "https://github.com/chromium/chromium",
    "https://news.ycombinator.com/",
    "https://www.reddit.com/r/television/",
    "https://www.imdb.com/chart/top/",
    "https://www.google.com/search?q=oled+burn+in",
    "https://www.amazon.co.uk/",
    f"{bench.HTTP}/pages/long.html",
    f"{bench.HTTP}/pages/spatnav.html",
]
SETTLE_S = 20   # the instrumented build runs at roughly half speed


def page_ws():
    targets = json.load(urllib.request.urlopen(f"http://{uilat.CDP}/json/list", timeout=30))
    page = next(t for t in targets if t["type"] == "page")
    return WebSocket(uilat.CDP, "/devtools/page/" + page["id"])


def navigate(url):
    ws = page_ws()
    ws.send(json.dumps({"id": 1, "method": "Page.navigate", "params": {"url": url}}))
    deadline = time.time() + 30
    while time.time() < deadline:
        if json.loads(ws.recv()).get("id") == 1:
            break
    ws.sock.close()
    time.sleep(SETTLE_S)


def step(name, fn):
    t = time.time()
    try:
        fn()
        print(f"{name}: ok {time.time() - t:.0f}s", flush=True)
    except Exception as e:   # a site that fails to load is lost coverage, not a reason to lose the session
        print(f"{name}: {type(e).__name__} {str(e)[:120]}", flush=True)


def sites():
    for url in SITES:
        step(url, lambda: (navigate(url), bench.tv(WHEEL, timeout=180), uilat.press(READ)))
    step("omnibox", lambda: uilat.press(uilat.SCENARIOS["omnibox"]))
    step("omnitypo", lambda: uilat.press(uilat.SCENARIOS["omnitypo"]))
    step("tabs", lambda: uilat.press(uilat.SCENARIOS["tabs"]))


def media():
    # YouTube TV: open, move through the shelves, play the first video for a minute, back out
    step("youtube/tv", lambda: (navigate("https://www.youtube.com/tv"), time.sleep(20),
                                uilat.press(["w500", D, D, R, R, R, L, U]),
                                uilat.press([OK, "w60000", BACK, "w3000", D, R, "w2000"])))
    # video.html plays nothing without ?file= (video_run.CLIPS has the clips and their MSE types)
    for query in ("file=h264aac-1080p30.mp4&mode=src", "file=av1-1080p30.mp4&mode=src",
                  "file=h264-1080p30-frag.mp4&mode=mse&mime=" + urllib.parse.quote('video/mp4; codecs="avc1.640028"'),
                  "file=vp9-1080p60.webm&mode=mse&mime=" + urllib.parse.quote('video/webm; codecs="vp9"')):
        step(f"video.html?{query[:30]}", lambda: (navigate(f"{bench.HTTP}/pages/video.html?{query}"), time.sleep(30)))


def main():
    session = sys.argv[1]
    print(bench.tv(f"{PGO_TV} ls"), flush=True)
    if "running" in bench.tv(f"pidof chrome >/dev/null && echo running || true"):
        sys.exit("a chrome is running: close it first (pgo_tv.sh close for cr151p), not with kill")
    flags = f"/tmp/{APP}/browser.flags"
    if "missing" in bench.tv(f"[ -d /tmp/{APP} ] && echo ok || echo missing"):
        sys.exit(f"/tmp/{APP} is missing: launch the app once from the TV so run.sh creates it as the jail user")
    bench.tv(f"echo --remote-debugging-port=9225 > {flags}")
    first = SITES[0] if session != "media" else f"{bench.HTTP}/pages/spatnav.html"
    uilat.fire(f"luna-send -n 1 luna://com.webos.applicationManager/launch "
               f"'{json.dumps({'id': APP, 'params': {'target': first}})}' >/dev/null")
    uilat.wait_cdp(120)
    time.sleep(30)
    try:
        if session in ("sites", "all"):
            sites()
        if session in ("media", "all"):
            media()
    finally:
        bench.tv(f": > {flags}")
        print(bench.tv(f"{PGO_TV} close", timeout=300), flush=True)
        print(bench.tv(f"{PGO_TV} ls"), flush=True)


if __name__ == "__main__":
    main()
