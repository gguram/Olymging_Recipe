# Olymging Recipe

[한국어](README.md) | **English**

[Supported cameras](#supported-cameras) · [Features](#features) · [Installation](#installation) · [Adding recipes](#adding-recipes) · [Restoring stock firmware](#restoring-stock-firmware)

An unofficial custom firmware tool for the **Olympus E-M1 Mark II** and **E-M5 Mark II** (test support: **E-M1 Mark I**, **E-M5 Mark I**, **E-M5 Mark III**, **E-M10 Mark II**) that adds **in-camera color recipes** (Nikon Picture Control .NP3 recipes and Lightroom presets used like film simulations), **film grain** and **star ratings**.

No firmware is distributed: the tool patches the official Olympus firmware on your own computer, and includes a converter that turns Nikon recipes and Lightroom presets into camera recipes. Runs on Windows, macOS and Linux.

> [!IMPORTANT]
> **Whatever your camera, download only the ZIP from the [latest release](https://github.com/gguram/Olymging_Recipe/releases/latest).** It covers every camera in the table below, and the tool window title shows the same version.
> The [release history](RELEASES_EN.md) lists which cameras each version supported. Releases before Tool 1.3 lack the cameras added later. Firmware versions are counted per camera ([version rule](docs/en/VERSIONING.md)).

## Supported cameras

The tool adds features only to the stock firmware versions below. Update the camera to that version first and have the official firmware file for the same version. The tool does not download firmware, and it refuses any file whose size and SHA-256 do not match.

| Support | Camera | Stock firmware | Official file | Real-camera test |
|---|---|:-:|---|---|
| Full | [E-M1 Mark II](docs/en/E-M1_Mark_II.md) | 3.7 | `OLY_E_125_3700_0000_0000.BIN` | ✅ Done |
| Full | [E-M5 Mark II](docs/en/E-M5_Mark_II.md) | 4.1 | `OLY_E_118_4100_0000_0000.BIN` | ✅ Done |
| Test | [E-M10 Mark II](docs/en/E-M10_Mark_II.md) | 1.4 | `OLY_E_120_1400_0000_0000.BIN` | ⚠️ Earlier build only (test builds 1.0.0-beta.1 and 1.1.0-beta.2 both unchecked) |
| Test | [E-M5 Mark III](docs/en/E-M5_Mark_III.md) | 1.7 | `OLY_E_137_1700_0000_0000.BIN` | ❌ Not done (emulator only) |
| Test | [E-M1 Mark I](docs/en/E-M1_Mark_I.md) | 4.6 | `OLY_E_109_4600_0000_0000.BIN` | ❌ Not done (test build 1.0.0-beta.1 and experimental build 1.1.0-beta.7, emulator only) |
| Test | [E-M5 Mark I](docs/en/E-M5_Mark_I.md) | 2.3 | `OLY_E_097_2300_0000_0000.BIN` | ❌ Not done (emulator only) |

**Official file**: download the stock firmware file yourself and load it in the tool.

The tool reads the official file, detects the camera and adds the matching features. **Click a camera name in the table above for that camera's guide: what it includes, where the menus are, and the screens.**

**Cameras without a real-camera test**: install only if you can accept the risk of a camera that no longer starts. On the E-M10 Mark II there is a report that exposure changes do not show in the EVF while a recipe is selected; the cause is still being looked into.

> [!WARNING]
> **You install and use this entirely at your own risk (damage, bricking, data loss, loss of warranty and so on).**
> The authors accept no liability for any damage. This is a personal project, not affiliated with Olympus or OM Digital Solutions.
> Do not share the firmware files you build (the OM software license forbids redistribution).

## Features
Each camera gets a different set. Click a camera name for how to use it and the screens.

| Camera | Recipes | Heavy, Super Heavy | Grain | Ratings | Hybrid shutter | Other features |
|---|:-:|:-:|:-:|:-:|:-:|---|
| [E-M1 Mark II](docs/en/E-M1_Mark_II.md) | ✓ | ✓ | ✓ | ✓ | ✓ | Handheld High Res Shot, Live ND, XMP beside RAW, video record limit removed, focus stacking lens limit removed, recipes in custom modes |
| [E-M5 Mark II](docs/en/E-M5_Mark_II.md) | ✓ | – | ✓ | ✓ | – | – |
| [E-M10 Mark II](docs/en/E-M10_Mark_II.md) | ✓ | – | ✓ | ✓ | Test build 1.1.0-beta.2 only | Test build 1.1.0-beta.2 only: recipes in Mysets, XMP beside the RAW |
| [E-M5 Mark III](docs/en/E-M5_Mark_III.md) | ✓ | ✓ | ✓ | ✓ | ✓ | Video record limit removed, focus stacking lens limit removed, recipes in custom modes, XMP beside the RAW |
| [E-M1 Mark I](docs/en/E-M1_Mark_I.md) | ✓ | – | ✓ | ✓ | – | XMP beside the RAW, Midtone adjustment (experimental build 1.1.0-beta.7 only) |
| [E-M5 Mark I](docs/en/E-M5_Mark_I.md) | ✓ | – | – | – | – | Recipes saved in Mysets, XMP beside the RAW |

- **Color recipes**: Nikon recipes (.NP3) and Lightroom presets (.xmp, .lrtemplate) are converted to camera recipes (.OMR) and chosen from the Picture Mode list or the Super Control Panel. Monochrome recipes shoot true black and white.
- **Heavy, Super Heavy**: recipe modes that apply the original preset's color table to every pixel of the picture for a closer match. Super Heavy also adds clarity, texture, dehaze, vignette and grain.
- **Film grain**: round grain modeled on negative film. Strength Off/1–6, size S/M/L, color grain. Added to JPEG pictures only.
- **Star ratings**: rate images in playback with a button; Lightroom and Windows Explorer read the rating.
- **Hybrid shutter**: for single shots, switches between electronic first curtain, mechanical and electronic shutter by shutter speed.

![Recipe list](docs/img/en/1_recipe_list.png)

Screen from the E-M1 Mark II.

## Requirements

- A camera running the stock firmware in the [supported cameras](#supported-cameras) table and the official firmware file for that version, a fully charged battery, an SD card
- [Python 3.10 or later](https://www.python.org/downloads/) (on Windows, tick "Add python.exe to PATH" during setup)

## Installation

1. Download `Olymging_Recipe_<version>.zip` from the [latest release](https://github.com/gguram/Olymging_Recipe/releases/latest) and unzip it.
2. Run `Olymging_Windows.bat` (macOS/Linux: `sh Olymging_Mac_Linux.sh`). The tool opens in English; switch to Korean at the top right, and it remembers your choice.
3. **Firmware tab**: click **Browse** and pick the official firmware file for your camera; the detected camera is shown in green. Under **Build**, choose **Confirmed** (checked on a real camera) or **Test build** (not checked), picking from the list when there are several test builds; test-support cameras have test builds only. Click **Build firmware**, then **Open output folder** when it finishes. You supply the official file yourself ([how to find it](#supported-cameras)).

   ![Firmware tab of the tool](docs/img/en/0_tool.png)
4. Copy `DCOLYMP` and `EM1MOD` from the output folder to the root of the SD card. Keep `restore` on your computer; you need it to [restore stock firmware](#restoring-stock-firmware).
5. Fully charge the battery, put the card in the camera while it is off, then **hold the OK button and turn the camera on.** Do not turn it off or remove the card until the update finishes.
6. Afterwards, delete only the `.BIN` inside `DCOLYMP` on the card.
7. If the menu shows Manage recipes, the firmware is installed (on the E-M5 Mark I, at the bottom of the Picture Mode list). Each [camera guide](#supported-cameras) says where it is.

## Adding recipes

1. On the **Recipes tab**, load Nikon recipes (.NP3) or Lightroom presets (.xmp, .lrtemplate) and click **Convert**.
   - Lightroom presets carry over tone and color only, so the result is close to Lightroom but not identical. The tool suggests exposure, white balance and grain values to set on the camera yourself. Masks, Clarity, Texture, Dehaze and Vignetting are left out.
2. Put the resulting `.OMR` files in the card's `EM1MOD` folder.
3. On the camera, put it in a slot with **Manage recipes** (see your [camera guide](#supported-cameras)).

**Black-and-white recipes**: Nikon monochrome recipes become .OMR files in a new format that carries black-and-white data. Both cameras render them as true black and white, mixing R/G/B in the recipe's ratio. **Convert black-and-white .OMR files made with an older version of the tool again, then clear the slot in Manage recipes and import the new file.**

The sources of the 5 bundled recipes are listed in `recipes/README.md`.

## Restoring stock firmware

Restoring removes every added feature (recipes, grain, ratings and so on) and puts the camera back on the stock firmware listed in [supported cameras](#supported-cameras).

1. Take the `.BIN` inside the `restore` folder of the output folder made when you built the firmware (for example `E1259999.BIN` on the E-M1 Mark II). If you lost that folder, build the firmware again from the same official file and `restore` is made again.
2. Put that `.BIN` in the `DCOLYMP` folder at the root of the SD card. Create the folder if it is missing, and replace the modified firmware of the same name if it is still there. Keep only this one file in `DCOLYMP`.
3. Fully charge the battery, put the card in the camera while it is off, then **hold the OK button and turn the camera on.** Do not turn it off or remove the card until the update finishes.
4. Afterwards, delete the `.BIN` inside `DCOLYMP` on the card. The stock firmware does not use the `EM1MOD` folder, so you can delete it too.

On the E-M1 Mark I, E-M5 Mark I and E-M5 Mark III, restoring has not been checked on a real camera either.

## License

Apache License 2.0. Based on [Caduceus](https://github.com/cakelesscoder/caduceus-ep7) and its [E-M1 Mark II port](https://github.com/emudojo/caduceus). Sources and third-party licenses: `tool/NOTICE`.
