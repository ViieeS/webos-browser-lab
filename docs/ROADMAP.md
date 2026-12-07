# Roadmap

Open work in priority order. The status of each item is current as of 2026-12-06.

## 1. Chromium TV: our WebOS-Chromium 151 build

Shipped as `com.viiees.chromiumtv` ("Chromium"), rebased onto WebOS-Chromium 1.1.0 (`6071897`) on 2026-11-23 and
installed with the owner's yes. Speedometer with the GPU on: 0.781–0.799 on 1.1.0 (`cr151/speedometer_110.txt`),
0.756–0.779 on 1.0.0, and 0.725–0.731 with the GPU off (`cr151/speedometer_gpu_on.txt`, `_off.txt`; the GPU costs ~80
MB more browser memory). After the 1.1.0 install: exits with the GPU on end with status 0, the GPU probe passes on a
normal start, autoconsent still rejects, omnibox key to screen 99–104 ms, and 1.1.0's V8 lite mode stays off on the C1
(747 MB free at start). The build history and numbers are in `cr151/RESULTS.md` and [FINDINGS.md](FINDINGS.md).

- **Audit, 2026-12-03/05** ([report](audit/2026-12-03-devin-cr151-verified.md), A/B in
  [audit/2026-12-04-ab-results.md](audit/2026-12-04-ab-results.md)). Installed 2026-12-05 with the owner's yes, on the
  same binary: B1, `--js-flags` without `--optimize-for-size` (Speedometer +2.9 %, Wikipedia load −8 %), and B3,
  autoconsent retry backoff and rule chunks (fewer long frames and lost wheel notches). Not taken: omnibox prerender
  pref, gwp_asan/SwiftShader trim, the 2026-12-04 PGO mix (Speedometer −1.6 %), B4's memory features (+30 MB in
  one run, −7 MB in the second).
- **Our patches on 1.1.25:** 0102–0104, 0107 and 0113 (0112 is their 0071 since 1.1.25, and the launcher's GPU crash guard is their #40). On 1.1.6, installed until 2026-12-06: 0102–0104, 0107, 0112 and 0113. 0109 is their 0062 since 1.1.0, 0110 their 0066 since 1.1.1, and our fonts.conf is theirs since 1.1.5. The others went upstream: see the upstream table in
  [FINDINGS.md](FINDINGS.md#8-upstream-candidates).
- **Rebase recipe.** Replace `cr151/upstream/source` with `git archive <sha> source` of WebOS-Chromium, record the
  commit in `cr151/upstream/COMMIT`, then run the `incontainer.sh` steps `patch`, `gen`, `build chrome` and `package`.
  With the same Chromium version the rebuild is incremental. After a rebase, rerun the harness, the video test and
  the omnibox A/B (`bench/uilat.py`). Compare interleaved runs only: the TV's round-to-round spread is about 40 ms.
- **Rebase onto 1.1.1** (released 2026-11-24, tag `1b4d053`): done, installed 2026-11-25 with the owner's yes. GPU
  on (the probe passed, the new launcher build id reset `data/gpu.state`), Back and menu > Exit end with status 0
  (`cr151/gpuexit_111.txt`), autoconsent rejects on IKEA, Cookiebot, BBC and YouTube
  (`bench/results/consent/shipped_111.txt`), omnibox key to screen 101–108 ms, paint to present 35–36 ms
  (`cr151/uilat_omnibox_111.txt`). Their 0066 is our 0110 hunk for hunk, so our series is 0102–0104 and 0107. The rest of 1.1.1 is a launcher
  change for webOS 4 (LG's buffered player through ACB): on webOS 5+ it stays off unless `media.opts` has `smp=direct`,
  so the C1 runs the same code paths. IPK sha256 `6ad253c1…`, copy in `browser/build/ipk-1.1.1/`.
- **Rebase onto 1.1.6** (tag `0bc6bd2`): done, installed 2026-11-27 with the owner's yes. New from upstream: 0069
  (full screen no longer drops back by itself), 0070 (with no memory pressure but under 200 MB available, one moderate
  pressure signal every 3 minutes at most trims caches, not during video), TV Tools 2.5.0 ("Unload background tabs"
  Auto: after 30 minutes, and the least recently used one below 100 MB available; settings saved as "Never" move to
  Auto once), and our fonts.conf (#22). Our patches applied unchanged. `package.sh` lost its fonts.conf block, and its
  `pauseHidden` anchor follows their new comma. GPU on, Back and menu > Exit end with status 0
  (`cr151/gpuexit_116.txt`), autoconsent rejects on IKEA, Cookiebot, BBC and YouTube
  (`bench/results/consent/shipped_116.txt`), omnibox key to screen 82–84 ms, paint to present 25–26 ms
  (`cr151/uilat_omnibox_116.txt`, not interleaved with 1.1.1, so not proof of a speed-up). IPK sha256 `ad9785be…`, copy in
  `browser/build/ipk-1.1.6/`.
- **Rebase onto 1.1.25** (tag `f8bdd1b`): done, installed as `chromiumtv` on 2026-12-06 with the owner's yes (the same
  `out/tvmix` binary as the test app `com.viiees.cr151p`, chrome md5 `91c9941d…`). GPU on, Back and menu > Exit end
  with status 0 (`cr151/gpuexit_1125.txt`), autoconsent rejects on IKEA, Cookiebot, BBC and YouTube
  (`bench/results/consent/shipped_1125.txt`; IKEA moved from OneTrust to Ketch, its own cookie still holds category 1
  only). IPK sha256 `3baba418…`, copy in `browser/build/ipk-1.1.25/`. Against the installed 1.1.6 (both with B1/B3), A B B A on 2026-12-06: Speedometer 0.954 against
  0.961, Wikipedia load and heavy-page memory within noise (+23 MB available, +21 MB RSS,
  `bench/results/audit-ab/rebase_1125_ab.txt`). Omnibox key to screen 80–88 ms against 91–92 ms, faster in all three
  interleaved rounds (`cr151/uilat_omnibox_1125.txt`). Patch 0070's purge latch is a code-reading finding only: the C1
  cannot reach its band, and a raised-threshold control showed the same long windows without the purge
  (upstream issue WebOS-Chromium #48, [text and notes](audit/2026-12-05-upstream-issue-0070-draft.md)). `cr151p` held the same binary and was removed
  the same day with the owner's yes. Packaging trap: `package.sh` without `CR151_OUT=tvmix` packs `out/tv`, the 2026-11-28 build.
- **GPU crash guard.** Done 2026-11-25: only crash signals count, two in a row turn the GPU off with a toast, TV
  Tools "GPU" (Auto, On, Off) turns it back on (FINDINGS, "GPU turned off by a start that never touched it"). The
  launcher part is upstream PR WebOS-Chromium #40 (merged 2026-11-27, after 1.1.6; drop our copy on the next rebase); `gpu.forced` and the append-mode media.log stay ours.
- **Deferred:** a second build with their exact args for a byte-level trust check. The owner's call (2026-11-27):
  after upstream has merged all our open PRs (all merged, #41 last), on the release that contains them. v1.1.25
  contains #41, so this is unblocked.
- **PGO.** No arm32 Linux profile exists (FINDINGS, "PGO for the arm32 build"). ChromeOS's ARM AFDO profile measured
  within noise on 2026-11-27 (Speedometer +1.1 %, Wikipedia load −3.7 %, omnibox the same, `cr151/afdo_ab.txt`) and
  was installed with the owner's yes. Google's Android arm32 PGO profile pinned on our tag won on 2026-11-28 against
  AFDO: Speedometer 0.878 against 0.789 (+11 %, no overlap), Wikipedia load −4.9 %, omnibox and memory the same
  (`cr151/pgo_ab.txt`). Installed with the owner's yes, IPK sha256 `f36539b1…`, copy in `browser/build/ipk-1.1.6-pgo/`.
  Own profile, 2026-11-29: recorded on the TV with the instrumented build (`cr151/pgo-gen`, `bench/pgo_record.py`),
  merged with the Android one (ours x4). Against the Android profile alone, both with 0113: Speedometer 0.970 against
  0.915 (+6 %, no overlap), Wikipedia load not worse (`cr151/pgo_tv_ab.txt`). Installed with the owner's yes. Proposed upstream as issue #43 (2026-11-29).
  The maintainer asked there (2026-11-30) for their release args (`optimize_for_size = true`,
  `thin_lto_enable_optimizations = false`) against the same plus `chrome_pgo_phase = 2` with the Android profile:
  Speedometer, installed size, RSS. They would take the Android profile only, not the TV one. Measured 2026-12-07
  on their tree and args (`cr151/upstream_pgo_ab.txt`): Speedometer 0.795 against 0.687 (+16 %, no overlap),
  Wikipedia load -8 %, RSS +7 MB, chrome +10.8 MB stripped (+7 %), installed +10.4 MB. Reply to #43 drafted in
  [audit/2026-12-07-upstream-issue-43-reply-draft.md](audit/2026-12-07-upstream-issue-43-reply-draft.md), posted 2026-12-07 as https://github.com/sarahahzub/WebOS-Chromium/issues/43#issuecomment-7481260146 with the raw runs inline. PR [#49](https://github.com/sarahahzub/WebOS-Chromium/pull/49) opened the same day: the profile download in their `setup-source.sh`, the two args, a line in BUILDING.md (branch `android-arm32-pgo` in the fork).

- **TV Tools settings hold one start.** Found 2026-11-27: `run.sh` cannot read "Dark theme", "GPU" and upstream's
  "Lite mode" once Chrome moves them into a snappy-compressed LevelDB table, and falls back to the default (FINDINGS,
  "TV Tools settings lost after one start"). Fixed 2026-11-27 by patch 0112 (no compression in extension value stores) and the read order in
  `run.sh`, checked over five starts. Upstream has the same bug for Lite mode: PR WebOS-Chromium #41.

## 2. Input latency

Measured with Chromium's own histograms (`cr151/UI_LATENCY.md`, `cr151/INPUT_LATENCY.md`).

- **Omnibox.** Done. The trim (fewer providers and rows, suggest after a pause, no ML scoring or AI Mode) is on by
  default, and `omnibox=full` in `media.opts` turns it off. Patch 0109 removes the slowdown that upstream 0058 brought:
  key to screen 87–107 ms, paint to present 25–35 ms (was 160 ms on 0.0.66). Rechecked 2026-11-22 with the GPU on:
  105–108 ms and 34–36 ms; with the GPU off 168–173 ms and 135–136 ms (`cr151/uilat_omnibox_gpu.txt`).
- **Arrow keys in pages.** Patch 0103 takes Down from 167 to 115 ms. Left: about 80 ms per key inside the
  handler on a long page. Patch 0111 (skip offscreen locked sections) cut the visited elements by 30 % with the same
  focus, but the time only by about 4 ms, so it is shelved (`cr151/UI_LATENCY.md`). Sampled 2026-11-28 with perf: about
  85 ms of renderer CPU per Down key, spread over the walk (candidate rectangles 12 %, ancestor walks about 11 %, part
  of them from 0103's per-element display-lock lookup). autoconsent adds nothing to keys pressed in a row and about 8
  ms with pauses. A clear gain needs a walk that does not visit the whole page per key (a larger Blink patch).
  Patch 0113 (2026-11-29) does that: the walk skips subtrees that lie outside the viewport. Down 109 → 79 ms, with
  pauses 113 → 76 ms, same focus on three pages (`cr151/UI_LATENCY.md`). Installed with the PGO
  mix build on 2026-11-29.
- **GPU off by a crash.** Fixed 2026-11-22: every exit with the GPU on crashed (the Mali driver's destructor touches
  the already closed Wayland display in `exit()`), and the launcher then turned the GPU off for every later start
  (`data/gpu.state`). Patch 0110 exits with `_exit()`; installed (IPK sha256 `7b65d4d6…`), and Back and menu > Exit
  now end with status 0 (`cr151/gpuexit_0110.txt`). `data/gpu.state` deleted with the owner's yes: the GPU probe passed
  and a Back exit 50 s after start left no new file. Sent upstream as PR #30 (their 0066), 2026-11-22.
- **autoconsent while scrolling.** Done 2026-11-22: its CMP detection retries wait for 1 s without wheel, scroll or
  keys. rAF frames 26 ms against 53 ms during a Wikipedia scroll (no autoconsent: 18 ms). The installed build still
  rejects on IKEA, Cookiebot, YouTube and Google (`bench/results/consent/shipped_0110.txt`).
- **Wheel scrolling.** `--disable-smooth-scrolling` ships, rechecked with the GPU on (2026-11-22): no difference on
  Wikipedia, and better on reddit (first notch 18 against 193 ms) and YouTube (rAF 174 against 234 ms). On heavy sites
  the page's main thread is the limit.
- **Late frames.** Closed: the ~90 % was v4 reading late evdev timestamps, plus software mode. With the GPU on the
  compositor drops 0–4 % of frames.
- **YouTube.** Closed 2026-11-24: `youtube.com/tv` keeps its TV interface. Launched straight onto `/tv`, only a new
  profile's first starts went to the desktop site (3 of 4), then 12 of 12 TV (`cr151/ytua_launch_110*.txt`). No fix
  unless it shows up on the owner's profile; it would belong in TV Tools, not `--user-agent` in `run.sh`.
- **TV versions of other sites.** Checked 2026-11-25 on 20 sites (FINDINGS): only `youtube.com/tv` has one. Spotify
  turned into a mobile landing page with the TV user agent. Fixed 2026-11-25: `spotify.com` is in the default
  `desktopSites` (`package.sh`).
- **Dark theme.** On by default since 2026-11-25, switchable in TV Tools (FINDINGS, "Dark theme against OLED wear").
  Measured 2026-11-25: On and Off are the same for arrow scrolling, Tab focus and dropped frames
  (`cr151/darktheme_ab.txt`), but with the GPU off (`data/gpu.state`). Rechecked 2026-11-27 with the GPU on: still no cost,
  Down 119 ms on and off (`cr151/darktheme_ab_gpu.txt`).

## 3. Smaller gaps

- **HEVC.** Plays through NDL, 4K included (upstream 0055, our PR #20). HDR colours are not checked.
- **Cookie banners.** autoconsent (lean-frames) rejects 7 of 11 tested banners. Rechecked on the installed 1.1.0 over
  all 14 sites (2026-11-24, `bench/results/consent/shipped_110_all.txt`): every consent record matches the lean-frames
  run. Rejected: IKEA, Cookiebot, Booking, Usercentrics, BBC, YouTube, Google. The rest need no fix (screenshots of the
  2026-11-20 lean-frames run): Guardian, Mirror, Amazon and reddit show no banner, Independent shows a membership
  pop-up, not a cookie banner. Only 20minutes blocks the page: its Didomi banner is consent-or-pay ("Refuser et
  s'abonner"), and autoconsent's Sourcepoint rule likewise stands back when a subscribe button is there. No free
  reject exists, so nothing is clicked and no consent is stored. The owner chose to hide them (2026-11-25): our
  autoconsent rule hides Didomi's consent-or-pay banner and unlocks scrolling, checked on the TV from a temp folder
  ([FINDINGS.md](FINDINGS.md)). Installed 2026-11-25 (`bench/results/consent/shipped_110_cop.txt`). A Sourcepoint consent-or-pay rule waits for a site
  that shows one.
- **Upstream PRs:** none open. Merged: #41 (0112 as their 0071, TV Tools settings survive more than one start) after
  their v1.1.7 tag, #40 (launcher: only a crash signal counts against the GPU) on 2026-11-27, after their 1.1.6 tag,
  #27 (0109 as their 0062) into their 1.1.0, #30 (0110 as their 0066) into 1.1.1 (2026-11-24), #22 (fonts.conf) into 1.1.5. See [FINDINGS.md](FINDINGS.md#8-upstream-candidates).
- **WebKit fixes** ([FINDINGS.md](FINDINGS.md#8-upstream-candidates), checked against WebKit main 2026-11-27): 0010,
  0012 and 0015 cannot go upstream (2.54 removed the 32-bit JIT they fix), 0011 is fixed there already. 0014 (sticky
  relayout on every scroll): PR WebKit/WebKit#82406 on bug 165460, waiting for review (FINDINGS section 8). 0013 at most
  as a bug report.
- **DRM is not solvable.** Widevine is not available as a Chrome CDM on the TV. PlayReady is API-compatible but untested.
- **Tab memory ceiling.** Done 2026-11-19: `package.sh` sets TV Tools' tab limit to 8, so the oldest tab closes above
  8 ([TRIM_CANDIDATES.md](../cr151/TRIM_CANDIDATES.md#results-2026-11-19)).

## 4. Housekeeping

- The `cr120` volume and image were deleted on 2026-11-17. See [ARTIFACTS.md](ARTIFACTS.md).
- Keep [ARTIFACTS.md](ARTIFACTS.md) current: the bisect app `com.viiees.cr151p` was removed on 2026-11-21.
