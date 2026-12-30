# Release history

[한국어](RELEASES.md) | **English**

Always download one file: `Olymging_Recipe_<version>.zip` from the [latest release](https://github.com/gguram/Olymging_Recipe/releases/latest). It covers every camera, and the tool window title shows the same version.

## Support by version

| Version | Date | E-M1 Mark II | E-M5 Mark II | E-M10 Mark II | E-M5 Mark III | E-M1 Mark I | E-M5 Mark I |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|
| [1.4.1](https://github.com/gguram/Olymging_Recipe/releases/tag/v1.4.1) (latest) | 2026-12-30 | hs3 ✅ | v9g ✅ | v1g 🧪 (v3 optional) | t5 🧪 | t2 🧪 (t4 optional) | t1 🧪 |
| [1.4](https://github.com/gguram/Olymging_Recipe/releases/tag/v1.4) | 2026-12-30 | hs3 ✅ | v9g ✅ | v1g 🧪 (v3 optional) | t5 🧪 | t2 🧪 (t3 optional) | t1 🧪 |
| [1.3](https://github.com/gguram/Olymging_Recipe/releases/tag/v1.3) | 2026-12-30 | hs3 ✅ | v9g ✅ | v1g 🧪 (v3 optional) | t5 🧪 | t2 🧪 | t1 🧪 |
| [hs3](https://github.com/gguram/Olymging_Recipe/releases/tag/hs3) | 2026-12-28 | hs3 ✅ | v9g ✅ | v1g 🧪 | – | – | – |
| [hv12](https://github.com/gguram/Olymging_Recipe/releases/tag/hv12) | 2026-12-25 | hv12 ✅ | v9g ✅ | v1g 🧪 | – | – | – |
| [hv6](https://github.com/gguram/Olymging_Recipe/releases/tag/hv6) | 2026-12-25 | hv6 ✅ | v9g ✅ | v1g 🧪 | – | – | – |
| [g62-v9g](https://github.com/gguram/Olymging_Recipe/releases/tag/g62-v9g) | 2026-12-24 | g62 ✅ | v9g ✅ | – | – | – | – |

Each cell is the firmware build in that version. ✅ confirmed on a real camera · 🧪 test support (not yet, or only partly, confirmed on a real camera) · – not included

## Changes

### 1.4.1 (2026-12-30)
- E-M1 Mark I: the Midtone test build is now t4 instead of t3. The Midtone label and curve match the stock screen's font, color and line weight. Checked in an emulator only; it has never run on a real camera.
- The README is split into a summary and one guide per camera.
- The other builds are unchanged.
- [release note](https://github.com/gguram/Olymging_Recipe/releases/tag/v1.4.1)

### 1.4 (2026-12-30)
- The tool now splits builds into Confirmed (checked on a real camera) and Test build (not checked). Test-support cameras have test builds only.
- E-M1 Mark I: new test build t3. Pressing INFO in the Highlight & Shadow window adjusts Midtone (-7 to +7). Checked in an emulator only; it has never run on a real camera.
- The tool opens in English. Switch to Korean at the top right and it remembers.
- On the command line, --preview is now --test [build] (--preview still works).
- The other builds are unchanged.
- [release note](https://github.com/gguram/Olymging_Recipe/releases/tag/v1.4)

### 1.3 (2026-12-30)
- New test-support cameras: E-M5 Mark III (t5), E-M1 Mark I (t2), E-M5 Mark I (t1). Checked in an emulator only, not on a real camera.
- E-M10 Mark II: the test build v3 can be picked separately in the tool (v1g stays the default).
- The tool no longer downloads firmware. You load the official file yourself.
- E-M1 Mark II hs3 and E-M5 Mark II v9g are unchanged. No need to import recipes again.
- From this version on, releases are named after the tool version. One ZIP covers every camera.
- [release note](https://github.com/gguram/Olymging_Recipe/releases/tag/v1.3)

### hs3 (2026-12-28)
- E-M1 Mark II: hybrid shutter (single shots switch between electronic first curtain, mechanical and electronic by shutter speed).
- [release note](https://github.com/gguram/Olymging_Recipe/releases/tag/hs3)

### hv12 (2026-12-25)
- E-M1 Mark II: Heavy takes about 4 s and Super Heavy about 16 s.
- [release note](https://github.com/gguram/Olymging_Recipe/releases/tag/hv12)

### hv6 (2026-12-25)
- E-M1 Mark II: recipe modes Light / Heavy / Super Heavy, grain per recipe.
- The converter writes the new OMR format with the values Heavy needs.
- E-M10 Mark II added as test support (v1g).
- [release note](https://github.com/gguram/Olymging_Recipe/releases/tag/hv6)

### g62-v9g (2026-12-24)
- Monochrome recipes, new grain (S/M/L, color grain), rating button setting moved, Lightroom preset conversion.
- E-M1 Mark II: since the first public build, the video recording time limit is removed (29 minutes to 9 hours) and the focus stacking lens limit is removed.
- [release note](https://github.com/gguram/Olymging_Recipe/releases/tag/g62-v9g)
