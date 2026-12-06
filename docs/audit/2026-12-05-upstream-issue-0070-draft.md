Posted 2026-12-06 as https://github.com/sarahahzub/WebOS-Chromium/issues/48. It reports a code-reading finding, and
says so. The measurement could not confirm or refute it (notes below).

Title: 0070's purge can latch moderate pressure every 30 s, also during video

0070's timed purge votes MODERATE when the level is NONE and MemAvailable is under CN_MEM_PURGE_MB (200). The comment says the next check sends "none" again, but 0064's hysteresis keeps an existing MODERATE vote while MemAvailable is under CN_MEM_MODERATE_MB + 20 MB. With run.sh's CN_MEM_MODERATE_MB=50 that is 50–70 MB, which run.sh's own comment describes as the normal state of a 1.25 GB TV. A purge in that band leaves the vote at MODERATE, and 0064 then re-notifies every 30 s instead of 0070's 180 s. That path has no `MediaPlaying()` check, so the GC 0070 avoids during playback runs anyway.

Checked against v1.1.25 (`f8bdd1b`): 0064 `Check()`, 0070's purge branch, run.sh line 454. Found by reading the code, not reproduced: on our 2.6 GB C1 webOS's memory manager closes the app at about 100 MB MemAvailable, before the band is reached.

Possible fix: have the purge reset the vote to NONE on the next check (for example a `purged_` flag that 0064's hysteresis ignores), or apply the hysteresis only to votes that 0064 itself raised.

<!-- Notes for us, not for the issue:
- On the C1 (2.6 GB) the 50-70 MB band is out of reach: memchute closed the app at about 100 MB MemAvailable
  (0070_latch_try1.txt, try2.txt). Our own build can only test the code path with raised thresholds.
- The purge works on 1.1.25: once per 180 s, a 2.0 s MODERATE window when MemAvailable is above the band.
- Raised to 300/320 MB, purge under 400 MB (0070_latch_300.txt): MODERATE 644 of 893 s, windows of 62-248 s.
- Control, same band, purge off (0070_latch_300_nopurge.txt, 2026-12-06): MODERATE 510 of 873 s, windows of 4-182 s.
  Long windows happen without the purge too: holding MemAvailable inside the hysteresis band keeps every window 0064
  opens on a dip under 300 MB. So this setup cannot tell a purge latch from 0064's own windows, and one run each
  (72 % vs 58 % of the time) is not a difference to report.
- What would separate them: knowing which check opened each window. That needs the cn-mem lines, which this build
  does not print (LOG(WARNING)), or a VLOG/trace event in our own copy of 0064/0070.
-->
