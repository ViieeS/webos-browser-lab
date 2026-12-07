# Reply to WebOS-Chromium issue #43

Answers the maintainer's question of 2026-11-30: release args against release args plus the Android PGO profile.
Raw runs: `cr151/upstream_pgo_ab.txt`. Posted 2026-12-07 as https://github.com/sarahahzub/WebOS-Chromium/issues/43#issuecomment-7481260146, edited the same day: the last sentence links this file at bc40755, the 60 raw lines follow in a <details> block.

---

@sarahahzub It holds up on the release args. Speedometer +16 %, RSS +7 MB, installed +10 MB.

Both builds are your tree at v1.1.25 (`f8bdd1b`) with `source/args.gn` as released (`optimize_for_size = true`, `thin_lto_enable_optimizations = false`, armv7-a). The second build adds only:

```gn
chrome_pgo_phase = 2
pgo_data_path = "<path>/chrome-android32-main-1782755966-….profdata"
```

LG OLED55C1, GPU on, same package and flags for both, reinstalled per round in the order A B B A B A:

| | Release args | + Android PGO |
|---|---|---|
| Speedometer 3.1 | 0.687 (0.677–0.694) | 0.795 (0.777–0.810), +16 % |
| Wikipedia load (local copy) | 4270 ms | 3935 ms, −8 % |
| RSS, all processes, during Speedometer | 507 MB | 514 MB, +7 MB |
| `chrome`, stripped | 154.9 MB | 165.7 MB, +10.8 MB |
| Installed app | 203.2 MB | 213.8 MB, +10.4 MB |

The ranges don't overlap on Speedometer. The first release-args round ran on a fresh profile before uBO Lite was active and scored 0.728–0.746, still below every PGO run. The release-args `chrome` matches your 0.0.66 one in size (154 MB), so the baseline is your build.

The profile comes from `gs://chromium-optimization-profiles/pgo_profiles/`, under the name in `chrome/build/android-arm32.pgo.txt`. `tools/update_pgo_profiles.py --target=android-arm32 update --gs-url-base=chromium-optimization-profiles/pgo_profiles` fetches it. Its name changes with each Chromium rebase.

I'll open the PR: the fetch step in `container/setup-source.sh` and the two args. Raw runs are in `cr151/upstream_pgo_ab.txt` in https://github.com/ViieeS/webos-browser-lab.
