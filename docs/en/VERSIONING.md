# Version rule

[한국어](../VERSIONING.md) | **English**

[← README](../../README_EN.md)

## Firmware versions

Firmware with the added features is called **camera X.Y.Z**. Example: E-M1 Mark II 1.2.0

- **X**: a large change in how it is used or built
- **Y**: a new feature
- **Z**: bug fixes only, or polish to an existing feature
- Each camera is counted on its own. The first build confirmed on a real camera of that model is 1.0.0.
- A test build not yet confirmed on a real camera carries **-beta.N** after its target number. N runs in one sequence per camera. Once confirmed, the -beta.N is dropped.
- This is not the stock firmware version (for example E-M1 Mark II 3.7). Documents write that one as "stock 3.7".

## Tool version

The converter (the ZIP) has its own version, written **Tool 1.5.0**. It is the number in the release name and the tool window title. One tool holds the firmware versions of every camera; the [release history](../../RELEASES_EN.md) lists what each tool contains.

## Numbers so far

"Old name" is the work name used before this rule. Only the name changed; the firmware is the same.

| Camera | Firmware version | Old name | Date | Changes | Real camera check |
|---|---|---|---|---|---|
| E-M1 Mark II | 1.3.0 | hr52 | 2027-01-01 | Handheld High Res Shot, Live ND, XMP beside RAW, HDR / drive button shutdown fixed | ✅ (Super Control Panel AF area dial: emulator only) |
| E-M1 Mark II | 1.2.0 | hs3 | 2026-12-28 | Hybrid shutter | ✅ |
| E-M1 Mark II | 1.1.1 | hv12 | 2026-12-25 | Heavy down to about 4 s, Super Heavy to about 16 s | ✅ |
| E-M1 Mark II | 1.1.0 | hv6 | 2026-12-25 | Recipe modes Light / Heavy / Super Heavy, grain per recipe | ✅ |
| E-M1 Mark II | 1.0.0 | g62 | 2026-12-24 | Color recipes, monochrome recipes, grain, ratings | ✅ |
| E-M5 Mark II | 1.0.0 | v9g | 2026-12-24 | Color recipes, monochrome recipes, grain, ratings | ✅ |
| E-M10 Mark II | 1.1.0-beta.2 | v3 | 2026-12-30 | Grain per recipe, recipes in Mysets, hybrid shutter, XMP beside the RAW | ❌ Emulator only |
| E-M10 Mark II | 1.0.0-beta.1 | v1g | 2026-12-25 | Color recipes, grain, ratings | ⚠️ This build not checked |
| E-M5 Mark III | 1.0.0-beta.1 | t5 | 2026-12-30 | First test build | ❌ Emulator only |
| E-M1 Mark I | 1.1.0-beta.7 | t8 | 2027-01-01 | Experimental build. The horizontal recipe list stays open on INFO | ❌ Emulator only |
| E-M1 Mark I | 1.1.0-beta.6 | t7 | 2027-01-01 | Blocks two more cases where INFO could close the Highlight & Shadow window (replaced by 1.1.0-beta.7) | ❌ Emulator only |
| E-M1 Mark I | 1.1.0-beta.5 | t6 | 2026-12-31 | Blocks one case where the Midtone window closed, logs the reason to MIDLOG.TXT (replaced by 1.1.0-beta.6) | ❌ Emulator only |
| E-M1 Mark I | 1.1.0-beta.3 | t4 | 2026-12-30 | Midtone screen matched to the stock look (replaced by 1.1.0-beta.5) | ❌ Emulator only |
| E-M1 Mark I | 1.1.0-beta.2 | t3 | 2026-12-30 | Midtone adjustment (replaced by 1.1.0-beta.3) | ❌ Emulator only |
| E-M1 Mark I | 1.0.0-beta.1 | t2 | 2026-12-30 | First test build | ❌ Emulator only |
| E-M5 Mark I | 1.1.0-beta.2 | t2 | 2026-12-31 | Manage recipes, recipes saved in Mysets, XMP beside the RAW | ❌ Emulator only |
| E-M5 Mark I | 1.0.0-beta.1 | t1 | 2026-12-30 | First test build (color recipes only) | ❌ Emulator only |

The features in each camera are in the [README table](../../README_EN.md#features) and the per-camera guides.
