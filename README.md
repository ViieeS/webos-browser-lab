# webOS browser lab

This project looks for the fastest modern web browser on an LG OLED C1 TV running webOS TV 6.5.3.
The TV is rooted. It has 4x Cortex-A55, a Mali-G51 GPU, 32-bit armv7 softfp userspace and an aarch64 kernel 4.4.

Three engines were built, patched and measured against the stock browser (Chromium 87) with the same harness:
- WPE WebKit;
- Chromium 120 from webOS OSE;
- WebOS-Chromium 151.

The goal of this repository is that the next person does not start from scratch. It holds:
- every build recipe and patch;
- the benchmark harness and its method;
- raw results;
- the dead ends, with their reasons.

## Result

| | Chromium TV (our cr151 build) | WebOS-Chromium 151 release | Chromium 120 OSE | WPE WebKit 2.52.6 | Stock (Chromium 87) |
|---|---|---|---|---|---|
| Speedometer 3.1 | **0.98** | 0.73-0.76 | 0.58-0.60 | **0.80-0.84** | does not start |
| micro JS (ms) | not remeasured | 340-345 | 259-309 | **225-245** | 334-372 |
| Local Wikipedia load | **3.0 s** | 3.5-3.7 s | 3.1-3.3 s | **2.9-3.1 s** | 4.8-5.1 s |
| rAF scroll | not remeasured | **62-63 fps** | 61 fps | 21-28 fps | 57-59 fps |
| YouTube load | not remeasured | **5.3-6.1 s** | 7.6-8.3 s | 9.5-10.2 s | — |
| Video | same code as the release | **hardware, up to VP9 4K, 0 dropped** | hardware (same code) | software, ~14 fps at 1080p | — |
| Browser UI | Chrome UI, TV Tools, uBO Lite, autoconsent | **Chrome UI, remote, on-screen keyboard** | none (content_shell) | minimal host | LG's |

Chromium TV numbers: 2026-12-04, GPU on, `trim_run.py` with the shipped flags (`bench/results/audit-ab/b1_jsfast.txt`, mean Speedometer and median load). The other columns are the 2026-11 harness runs.

| Document | What it holds |
|---|---|
| [docs/BENCHMARKS.md](docs/BENCHMARKS.md) | Method, caveats, and the raw file behind every number |
| [docs/FINDINGS.md](docs/FINDINGS.md) | Everything learned, dead ends included |
| [docs/SOURCES.md](docs/SOURCES.md) | Test device, pinned versions, and every upstream and prior-art project with what was taken from it |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Open work in priority order |
| [docs/ARTIFACTS.md](docs/ARTIFACTS.md) | What was built, what was deleted, and how to recreate it |
| [AGENTS.md](AGENTS.md) | Working rules for an engineer or an LLM agent picking this up |

**The browser: Chromium TV** (`com.viiees.chromiumtv`), our own build of WebOS-Chromium 151. `cr151/package.sh`
builds it on WebOS-Chromium 1.1.6 (`0bc6bd2`) with our patches 0102–0104, 0107, 0112 and 0113, PGO from a profile recorded on the TV, V8 without `--optimize-for-size`, the omnibox trim, the
fonts.conf we sent upstream, uBO Lite in complete mode (installed packed, from a CRX) and DuckDuckGo autoconsent, which rejects cookie banners. Its open items are in
[docs/FINDINGS.md](docs/FINDINGS.md), "Open items in cr151 before a final browser".

**Direction: [WebOS-Chromium](https://github.com/sarahahzub/WebOS-Chromium) 151.**
- It wins on scrolling, YouTube and video, has a real browser UI, and the GPU works on the C1.
- The open work is our own build of it, for two reasons:
  - **Speed.** Their release is built with `optimize_for_size` and without PGO. Our build with -O2, ThinLTO and PGO takes Speedometer from 0.73-0.76 to 0.98 (docs/ROADMAP.md).
  - **Trust.** Nobody has yet shown that their binaries match their published source.

  The plan and the first patch are in [cr151/](cr151).
- The other engines are frozen. Their code stays here, so any of them can be picked up again.

## Layout and status

| Path | What | Status |
|---|---|---|
| [`cr151/`](cr151) | WebOS-Chromium 151: Chromium TV, our build of their release (args delta, patches, PGO, packaging), and its A/B tools | **active** |
| [`cr120/`](cr120) | Chromium 120 from [webosose/chromium120](https://github.com/webosose/chromium120): content_shell build, patches 0001-0015, NDL hardware video ported from WebOS-Chromium, SAM launcher `cr120run` | frozen: fallback built from LG's published source |
| [`buildroot/`](buildroot), [`host/`](host), [`mimalloc/`](mimalloc) | WPE WebKit 2.52.6 on [openlgtv/buildroot-nc4](https://github.com/openlgtv/buildroot-nc4): patches 0001-0015 (softfp JIT, ARMv7 RegExp JIT fixes, A55 alignment, sticky scroll, ARMv7 CSS JIT), SDL/Wayland host app, mimalloc preload | frozen: fastest JS, but no hardware video and slow scrolling |
| [`buildroot64/`](buildroot64), [`bridge64/`](bridge64) | 64-bit path: aarch64 WebKit over [webosbrew/webos-bridge-64to32](https://github.com/webosbrew/webos-bridge-64to32) | frozen: about 1.6x JS, but EGL and media are 32-bit only on the TV |
| [`bench/`](bench) | Harness, test pages, A/B tool, video test, DevTools clients, raw results | tooling |
| [`perf/`](perf) | Static `perf` for the 4.4 kernel, symbolizer | tooling |
| `build/` | Text evidence of A/B runs, timelines, jsc runs. Binaries are not versioned. | evidence |

Each frozen directory has a `STATUS.md`: what works, what was measured, and where to resume.

## Reusable in other projects

Parts that work on their own, outside this browser:

- **ARMv7 fixes for WebKit's JavaScriptCore** ([`buildroot/patches/wpewebkit`](buildroot/patches/wpewebkit), WPE
  2.52.6):
  - 0006, 0009: the softfp JIT and the `pcs` attribute that GCC drops through templates;
  - 0010, 0012: two Yarr RegExp JIT bugs;
  - 0011: a deadlock in the concurrent RegExp fallback;
  - 0013: SystemHeap alignment;
  - 0015: an ARMv7 backend for the CSS selector JIT.

  WebKit 2.54 no longer builds the 32-bit JIT, so they apply to 2.52 and older.
- **Sticky scroll fix for WebKit** (0014): no relayout of sticky elements on every scroll. Not tied to ARM.
- **Chromium 120 OSE outside LG's OE build** ([`cr120/patches`](cr120/patches)): softfp, clang 18, a content_shell
  without the full app runtime, plus hardware H.264 through NDL. The NDL renderer is in
  [`cr120/extra`](cr120/extra).
- **webOS platform notes** in [docs/FINDINGS.md](docs/FINDINGS.md):
  - EGL and Mali;
  - app environment variables that break a bundled stack;
  - the screensaver;
  - the resource manager, NDL and uMediaServer, with the rule that NDL works only from the app's main ELF.

  They are useful to any homebrew author on webOS 5–6.
- **Benchmark harness** ([`bench/`](bench)): drives a browser on the TV over telnet and DevTools, injects remote keys
  through evdev, reads Chromium's latency histograms.

These were not sent upstream: the engines are frozen and WebKit dropped the 32-bit JIT. Licenses:
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Upstream projects

| Upstream | Used for |
|---|---|
| [WPE WebKit](https://wpewebkit.org) 2.52.6 | WPE engine. Patches in `buildroot/patches/wpewebkit` |
| [openlgtv/buildroot-nc4](https://github.com/openlgtv/buildroot-nc4) @ `322ff04e` | Toolchain and WPE build for webOS (`buildroot/build.sh`) |
| [webosose/chromium120](https://github.com/webosose/chromium120) @ `e6a73fff` | cr120 source tree (`git clone --depth 1`) |
| [sarahahzub/WebOS-Chromium](https://github.com/sarahahzub/WebOS-Chromium) (BSD-3) | cr151, and the NDL video path ported into cr120 (`cr120/extra`, patches 0014-0015) |
| [webosbrew/webos-bridge-64to32](https://github.com/webosbrew/webos-bridge-64to32) v0.0.8 (GPL-3) | 64-bit EGL bridge. A fork's patch series is in `bridge64/patches-zip` |
| [microsoft/mimalloc](https://github.com/microsoft/mimalloc) v2.1.7 | Allocator preloaded into WPE (`mimalloc/build_mimalloc.sh`) |
| Linux 4.4.302 `tools/perf` | `perf/build_perf.sh` |
| [webosbrew/SDL-webOS](https://github.com/webosbrew/SDL-webOS) 2.30.12 | Window and input for the WPE host. buildroot's SDL2 has no Wayland driver. Set `SDL_PKG` to a build (lib/ + include/). [mytvlauncher](https://github.com/ViieeS/mytvlauncher)'s `tools/fetch_deps.sh` fetches one |
| [ViieeS/mytvlauncher](https://github.com/ViieeS/mytvlauncher) | Origin of `bench/tvtelnet.py`. `host/make_ipk.py` uses its packaging helpers (`$MYTVLAUNCHER`) |
| Speedometer 3.1, JetStream 3.0, MotionMark 1.3.2 | Benchmark suites, not vendored |

Pinned commits, the prior art and what was taken from each project are listed in [docs/SOURCES.md](docs/SOURCES.md).
Licenses of included third-party material are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). This repository's own code is under the [MIT license](LICENSE).

Most of our cr151 patches are upstream now. The candidates and their state are listed in [docs/FINDINGS.md](docs/FINDINGS.md#8-upstream-candidates).

## Requirements

- **A rooted webOS TV** with telnet root access, set as `TV_HOST`, and developer mode for installing IPKs.
- **Docker on an arm64 or x86-64 host.** Each engine builds in a named volume:
  - `wpe-br` for WPE;
  - `wpe-br64` for the 64-bit path;
  - `cr120` for Chromium 120;
  - `cr151work` for Chromium 151.

  Volume sizes are 19-23 GB each. The frozen volumes were deleted, see [docs/ARTIFACTS.md](docs/ARTIFACTS.md).
- **Python 3 and ffmpeg** for the tools.

## Security notes

- Chromium 120 and 151 both run with `--no-sandbox` on a rooted TV. A renderer exploit runs code as the app's user.
- The launchers allow only `http`, `https` and `about:` targets. DevTools is off unless explicitly enabled.
- Do not sign in to important accounts until a build is verified.
- Details: [docs/FINDINGS.md](docs/FINDINGS.md).
