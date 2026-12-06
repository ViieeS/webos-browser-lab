#!/usr/bin/env python3
"""Does patch 0070's purge latch 0064's MODERATE vote? Holds the TV in a MemAvailable band with pages/balloon.html and
reads how long each moderate-pressure window lasted (Memory.PressureWindowDuration.*, Browser.getHistograms).

0064 keeps a MODERATE vote while MemAvailable < CN_MEM_MODERATE_MB + 20 MB (run.sh: 50 + 20). 0070 votes MODERATE
for one check when the level is NONE and MemAvailable < 200 MB, at most every 180 s. A purge above 70 MB should end
its window at the next check (2 s), a purge inside 50-70 MB should leave a window open until MemAvailable rises.
The cn-mem lines of both patches are LOG(WARNING), which this build does not print, so the histograms stand in.

On a C1 that band is out of reach: webOS's memchute closed the app at about 100 MB MemAvailable in both tries, with
zram full (FINDINGS, "Memory-pressure kills"). To test the same code path there, raise the thresholds in the test
app's installed run.sh and restore it afterwards. Near the floor MemAvailable swings 20-40 MB between samples, so
use a calm level: CN_MEM_MODERATE_MB:-50 -> 300 and CN_MEM_PURGE_MB=400 (band 300-320 MB, 0070_latch_300.txt).
Limit: inside the band 0064's own hysteresis also holds every window it opens on a dip below the threshold, and the
control with the purge off (CN_MEM_PURGE_MB=1, 0070_latch_300_nopurge.txt) had long windows too. Window lengths
alone cannot tell which check opened a window.

usage: purge_latch.py <phase>...   phase = <name>:<low MB>:<high MB>:<seconds>[:video]
       e.g. purge_latch.py latch:304:316:900   (thresholds 300 and 400)
BALLOON_DENSE (default 0.25) is the random share of each balloon page.
Needs TV_HOST, tcprelay <TV LAN ip> 9226 -> 9225, lighttpd (bench/lighttpd.conf), keepawake.sh.
TRIM_APP picks the app as in trim_run.py (default cr151p here).
"""
import os
import sys
import time

import adblock_run
import bench
import uilat

APP_TAG = os.environ.get("TRIM_APP", "cr151p")
DENSE = float(os.environ.get("BALLOON_DENSE", "0.25"))
PAGE = f"{bench.HTTP}/pages/balloon.html"
VIDEO = f"{bench.HTTP}/media/h264aac-1080p30.mp4"   # with audio: 0049 counts it as a playing media session
STEP_S = 3


def sample():
    t, avail, swap, usable, playing = bench.tv(
        "date +%T; grep -E '^(MemAvailable|SwapFree):' /proc/meminfo; cat /sys/kernel/mm/low_mem_notify/usable_pages; "
        f"cat /tmp/{uilat.APPS[APP_TAG]}/playstate").split("\n")[:5]
    mb = lambda line: int(line.split()[1]) // 1024
    return t.strip(), mb(avail), mb(swap), int(usable) * 4 // 1024, playing.strip()


def windows(br):
    """Memory.PressureLevel2 (level 0/1/2 buckets) and Memory.PressureWindowDuration.* (one sample per window, in ms),
    raw: bucket low-high:count."""
    out = []
    for h in br.call("Browser.getHistograms", {"query": "Memory.Pressure"})["histograms"]:
        buckets = " ".join(f"{b['low']}-{b['high']}:{b['count']}" for b in h["buckets"])
        out.append(f"{h['name']} n={h['count']} sum={h['sum']} [{buckets}]")
    return "; ".join(out) or "none recorded"


def main():
    phases = [p.split(":") for p in sys.argv[1:]]
    br = uilat.start(APP_TAG, PAGE)
    balloon = adblock_run.page_target()["id"]
    held, last = 0, ""
    try:
        for name, low, high, seconds, *video in phases:
            low, high, end = int(low), int(high), time.time() + int(seconds)
            if video:
                print(f"{sample()[0]} {name}: {adblock_run.evaluate(balloon, f'play({VIDEO!r})', True, True)}",
                      flush=True)
            while time.time() < end:
                t, avail, swap, usable, playing = sample()
                mid = (low + high) // 2
                action = ""
                if avail > high:
                    mb = min(64, max(8, (avail - mid) // 2))
                    held = adblock_run.evaluate(balloon, f"grow({mb}, {DENSE})")
                    action = f" grow {mb}"
                elif avail < low:
                    mb = min(32, max(8, mid - avail))
                    held = adblock_run.evaluate(balloon, f"shrink({mb})")
                    action = f" shrink {mb}"
                print(f"{t} {name} avail={avail} swapfree={swap} usable={usable} playing={playing} held={held}{action}",
                      flush=True)
                for _ in range(STEP_S):   # once a second: a window's close time to about 1 s, its length from the bucket
                    w = windows(br)
                    if w != last:
                        print(f"{time.strftime('%T')} {name} histograms: {w}", flush=True)
                        last = w
                    time.sleep(1)
            print(f"{sample()[0]} {name} end: {windows(br)}", flush=True)
        held = adblock_run.evaluate(balloon, "shrink(1e6)")
        time.sleep(10)   # the last window closes once MemAvailable is back above 70 MB
        print(f"{sample()[0]} released: {windows(br)}", flush=True)
    finally:
        br.ws.sock.close()
        uilat.fire(uilat.close_all())
        print(f"{sample()[0]} closed", flush=True)


if __name__ == "__main__":
    main()
