# Olymging Recipe

[한국어](README.md) | **English**

[Supported cameras](#supported-cameras) · [Features](#features) · [Installation](#installation) · [Adding recipes](#adding-recipes) · [Managing recipes](#managing-recipes) · [Other cameras](#differences-on-other-cameras) · [Restoring stock firmware](#restoring-stock-firmware)

An unofficial custom firmware tool for the **Olympus E-M1 Mark II** and **E-M5 Mark II** (test support: **E-M1 Mark I**, **E-M5 Mark I**, **E-M5 Mark III**, **E-M10 Mark II**) that adds **in-camera color recipes** (Nikon Picture Control .NP3 recipes and Lightroom presets used like film simulations), **film grain** and **star ratings**.

No firmware is distributed: the tool patches the official Olympus firmware on your own computer, and includes a converter that turns Nikon recipes and Lightroom presets into camera recipes. Runs on Windows, macOS and Linux.

> [!IMPORTANT]
> **Whatever your camera, download only the ZIP from the [latest release](https://github.com/gguram/Olymging_Recipe/releases/latest).** It covers every camera in the table below, and the tool window title shows the same version.
> The [release history](RELEASES_EN.md) lists which cameras each version supported. Older releases (hs3, hv12, hv6, g62-v9g) lack the cameras added later.

## Supported cameras

The tool adds features only to the stock firmware versions below. Update the camera to that version first and have the official firmware file for the same version. The tool does not download firmware, and it refuses any file whose size and SHA-256 do not match.

| Support | Camera | Stock firmware | Official file | Real-camera test |
|---|---|:-:|---|---|
| Full | E-M1 Mark II | 3.7 | `OLY_E_125_3700_0000_0000.BIN` | ✅ Done |
| Full | E-M5 Mark II | 4.1 | `OLY_E_118_4100_0000_0000.BIN` | ✅ Done |
| Test | E-M10 Mark II | 1.4 | `OLY_E_120_1400_0000_0000.BIN` | ⚠️ Earlier build only (test builds v1g and v3 both unchecked) |
| Test | E-M5 Mark III | 1.7 | `OLY_E_137_1700_0000_0000.BIN` | ❌ Not done (emulator only) |
| Test | E-M1 Mark I | 4.6 | `OLY_E_109_4600_0000_0000.BIN` | ❌ Not done (test builds t2 and t3, emulator only) |
| Test | E-M5 Mark I | 2.3 | `OLY_E_097_2300_0000_0000.BIN` | ❌ Not done (emulator only) |

**Official file**: download the stock firmware file yourself and load it in the tool.

| Camera | Recipes | Heavy · Super Heavy | Grain | Ratings | Hybrid shutter |
|---|:-:|:-:|:-:|:-:|:-:|
| E-M1 Mark II | ✓ | ✓ | ✓ | ✓ | ✓ |
| E-M5 Mark II | ✓ | – | ✓ | ✓ | – |
| E-M10 Mark II | ✓ | – | ✓ | ✓ | Test build v3 only |
| E-M5 Mark III | ✓ | ✓ | ✓ | ✓ | ✓ |
| E-M1 Mark I | ✓ | – | ✓ | ✓ | – |
| E-M5 Mark I | ✓ | – | – | – | – |

The tool reads the official file, detects the camera and adds the matching features. Screens and steps below are for the E-M1 Mark II; see [Differences on other cameras](#differences-on-other-cameras) for the rest.

**Cameras without a real-camera test**: install only if you can accept the risk of a camera that no longer starts. On the E-M10 Mark II there is a report that exposure changes do not show in the EVF while a recipe is selected; the cause is still being looked into.

> [!WARNING]
> **You install and use this entirely at your own risk (damage, bricking, data loss, loss of warranty and so on).**
> The authors accept no liability for any damage. This is a personal project, not affiliated with Olympus or OM Digital Solutions.
> Do not share the firmware files you build (the OM software license forbids redistribution).

## Features

### Color recipes
Converts Nikon Picture Control recipes (.NP3) and Lightroom presets (.xmp, .lrtemplate) into camera recipes (.OMR) that you pick straight from the Picture Mode list. Load recipes from the card, then set the slot order and the mix amount. Black-and-white recipes come out as true black and white.

![Recipe list](docs/img/en/1_recipe_list.png)

### Heavy, Super Heavy (E-M1 Mark II)
Choose per recipe in **Manage recipes > Recipe mode** (Light by default).

| Mode | What it does | Time |
|---|---|---|
| Light | Matches the recipe with the camera's color controls. Same colors as the live view. | none |
| Heavy | Applies a color table made from the original preset to every pixel, closer to the original colors. | about 4 s |
| Super Heavy | Heavy plus the original preset's Clarity (local contrast), Texture, Dehaze, Vignetting and grain. | about 16 s |

- Heavy and Super Heavy work only with OMR files made by this tool. OMR files from older versions of the tool and the camera's built-in recipes are Light only.
- Live view and movies use Light colors.

### Film grain
Round grain modeled on negative film, coarser in the shadows and finer in the highlights. Strength Off/1–6, size S/M/L, set in the filter cell of the Super Control Panel; on the E-M1 Mark II, E-M5 Mark III and E-M1 Mark I each recipe keeps its own grain. Color grain is Off, Low, Medium or High in Picture Mode > Grain (off by default, never added to black-and-white recipes). Applied to still JPEGs only, never to movies. With grain on, a grain icon shows on the shooting info screen (monitor and viewfinder); it is not shown in movie mode. With RAW+JPG, the preview inside the RAW file has no grain.

![Grain icon on the shooting info screen](docs/img/en/4_grain_info.png)

### Star ratings
Rate images in playback with the front buttons (Fn1/Fn2). Set how many stars each button gives in **Playback Menu > Rating buttons** (in place of the stock Print Order row); the row is grayed out with no card or no pictures. Lightroom and Windows Explorer read the rating (XMP inside JPGs, a .XMP sidecar for ORFs).

### Hybrid shutter (E-M1 Mark II)
For single shots, the shutter type follows the shutter speed. Turn it on in **Shooting Menu 2 > Anti-Shock/Silent > Hybrid Shutter** (Off by default). Works in P, A, S and M.

| Shutter speed | Shutter |
|---|---|
| up to 1/320 s | electronic first curtain (less shutter shock) |
| faster than 1/320 s to 1/8000 s | mechanical |
| faster than 1/8000 s to 1/32000 s | electronic |

- Works in single, anti-shock single and self-timer, without changing the drive mode. Sequential, silent, flash, High Res Shot, Pro Capture, HDR, bracketing and bulb work as stock.
- Above 1/8000 s, as with the stock silent shutter, fast subjects can look skewed and LED lighting can show banding.

### Other features
| Feature | E-M1 Mark II | E-M5 Mark III | Other cameras |
|---|:-:|:-:|---|
| Video recording time limit removed | ✓ | ✓ | – |
| Focus stacking lens limit removed | ✓ | ✓ | – |
| Recipe saved in custom modes | ✓ | ✓ | E-M10 Mark II test build v3 (Myset) |
| XMP beside the RAW | – | ✓ | E-M1 Mark I, E-M10 Mark II test build v3 |

- **Video recording time**: the limit for one clip (29 minutes on stock) is raised to 9 hours. The real length depends on card space, battery and heat.
- **Focus stacking**: the supported-lens check of in-camera Focus Stacking is removed. It can be used with AF lenses that are not on the supported list, but the result is not guaranteed.
- **Custom modes**: registering a custom mode (C1 to C3 on the E-M1 Mark II) while a recipe is on saves the recipe and its grain too. Recalling it turns them on.
- **XMP beside the RAW**: shooting RAW with a recipe that carries Lightroom settings saves an `.XMP` of the same name beside it, so Lightroom opens the RAW with the recipe's look.
- On the E-M5 Mark III these were checked in the emulator only.

## Using the Super Control Panel
Press **OK** on the shooting screen to open the Super Control Panel. Move between cells with the **rear dial** (or the arrow pad).

![Super Control Panel areas](docs/img/en/3_scp_areas.png)

| Area | Front dial | OK |
|---|---|---|
| ① Picture Mode cell: recipe | Steps through recipes and picture modes | Opens the list to pick one |
| ② Filter cell: grain | Strength Off → 1 … 6 | Size S → M → L |

- Cell ① shows the selected recipe's name.
- In the Monotone picture mode, cell ② goes back to the stock monochrome filter cell.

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
7. If the menu shows [Manage recipes](#managing-recipes), the firmware is installed (on the E-M5 Mark I, look for Load Recipes in the Picture Mode list).

## Adding recipes
1. On the **Recipes tab**, load Nikon recipes (.NP3) or Lightroom presets (.xmp, .lrtemplate) and click **Convert**.
   - Lightroom presets carry over tone and color only, so the result is close to Lightroom but not identical. The tool suggests exposure, white balance and grain values to set on the camera yourself. Masks, Clarity, Texture, Dehaze and Vignetting are left out.
2. Put the resulting `.OMR` files in the card's `EM1MOD` folder.
3. On the camera, place them in slots with **Manage recipes** (below).

**Black-and-white recipes**: Nikon monochrome recipes become .OMR files in a new format that carries black-and-white data. Both cameras render them as true black and white, mixing R/G/B in the recipe's ratio. **Convert black-and-white .OMR files made with an older version of the tool again, then clear the slot in Manage recipes and import the new file.**

The sources of the 5 bundled recipes are listed in `recipes/README.md`.

## Managing recipes
| Camera | Where Manage recipes is |
|---|---|
| E-M1 Mark II, E-M5 Mark III | Menu > Shooting Menu 1 > Manage recipes (right below Picture Mode) |
| E-M1 Mark I, E-M5 Mark II, E-M10 Mark II | Menu > Shooting Menu 1 > inside the Picture Mode list, the Manage recipes row below the stock modes (e-Portrait and others) and the recipes |

![Manage recipes menu](docs/img/en/5_mgr_menu.png)

16 slots are shown. Blue boxes are filled slots (name and mix amount); orange boxes are empty slots. Empty slots are hidden from the Picture Mode list and the dial.

![Slot list](docs/img/en/6_mgr_slots.png)

Select a slot and press **OK** to open its menu.

![Slot menu](docs/img/en/7_mgr_slot_menu.png)

| | Menu | What it does |
|---|---|---|
| ① | Mix | How strongly the recipe is applied, 100%–10% |
| ② | Recipe mode | Light, Heavy, Super Heavy ([Recipe modes](#heavy-super-heavy-e-m1-mark-ii)) |
| ③ | Grain | This recipe's grain strength, size and color grain |
| ④ | Move to another slot | Pick the target slot and press OK; the two slots swap places (mode and grain go along) |
| ⑤ | Import from card | Pick from the recipes in the card's `EM1MOD` (split into pages of 14) to put in this slot (add or replace). A newly imported recipe starts in Light with grain off |
| ⑥ | Clear slot | Press OK twice to empty the slot (delete) |

In the slot list, H after a name means Heavy and SH means Super Heavy. The Recipe mode row is on the E-M1 Mark II and E-M5 Mark III only; the Grain row is on those two, the E-M1 Mark I and the E-M10 Mark II test build v3. The E-M5 Mark I has no Manage recipes; it [loads them from the card in one go](#e-m5-mark-i-test-support).

⑤ Import list: OMR recipes on the card come first, the camera's built-in recipes below.

![Import from card](docs/img/en/8_mgr_import.png)

① Mix:

![Mix](docs/img/en/9_mgr_mix.png)

**MENU** goes back. Slots are stored in the camera and stay after the card is removed.

## Differences on other cameras
Everything above describes the E-M1 Mark II. Other cameras differ only as listed here.

### E-M5 Mark II
- **Choosing recipes**: from the Picture Mode list (Menu > Shooting Menu 1 > Picture Mode, below Underwater), or from the icon row that opens when you press OK on the Picture Mode cell of the Super Control Panel. Recipes have a film-cartridge icon.
- **Managing recipes**: the Manage recipes row in the Picture Mode list. There are 21 slots, and the import list is split into pages of 30.
- **Grain**: set in the color space (sRGB) cell of the Super Control Panel: dial for strength, OK for size (S, M, L). Change the color space in the Custom Menu.
- **Grain indicator**: a GRAIN logo shows on the left of the shooting screen, below ISO. It is hidden in movie mode, while recording, and on the screen with all info turned off.
- **Star ratings**: in playback (single image), the button beside the lens. Set how many stars it gives in the "Rating button" row at the bottom of the Playback Menu.
- The card folder name (`EM1MOD`) and recipe files (.OMR) are the same on all cameras.

### E-M1 Mark I (test support)
This is the first E-M1, from 2013. Features and menus are nearly the same as on the E-M5 Mark II. There is no Heavy, Super Heavy or hybrid shutter.
- **Choosing and managing recipes**: use the Picture Mode list (Menu > Shooting Menu 1 > Picture Mode) or the Picture Mode cell of the Super Control Panel. The Manage recipes row is in the Picture Mode list, and there are 21 slots.
- **Grain**: each recipe keeps its own. A change in the Grain row of the Picture Mode list, or in the color space (sRGB) cell of the Super Control Panel (dial for strength, OK for size), is saved to the recipe that is on, or to the normal picture modes when no recipe is on. For a recipe that is not on, open its slot in Manage recipes and use the Grain row. Change the color space in the Custom Menu.
- **Myset**: recalling a Myset that has a recipe turns on the grain saved with that recipe.
- **Updating from test build t1**: your recipes stay, and the grain you were using carries over to all of them.
- **Midtone (test build t3)**: choose test build t3 in the tool (`--test t3` on the command line). In the Highlight & Shadow window, INFO opens the Midtone screen and INFO again goes back. The range is -7 to +7, and a long press of OK resets it to 0. It applies to live view and pictures with a recipe on or off, and stays after power off. It is not saved in Mysets.
- **Star ratings**: in playback (single image), a front button beside the lens. Which of the two front buttons it is has not been confirmed on a real camera. Set how many stars it gives in the "Rating button" row at the bottom of the Playback Menu.
- **XMP beside RAW**: when you shoot RAW with a recipe that carries Lightroom settings, an `.XMP` with the same name is saved next to it, so Lightroom opens the RAW with the recipe's look.
- **Date**: if the clock has been reset, the stock date setting screen opens when you turn the camera on.
- **Not checked**: real shooting and saving, picture colors, processing times, waking from sleep, the update itself and going back to stock.
- **After the first install**: with every feature off, check power, shooting, playback and movies. Then turn on recipes, grain and star ratings one at a time.

### E-M5 Mark I (test support)
This is the first E-M5, from 2012. It has color recipes only: no grain, star ratings, Heavy, Super Heavy, hybrid shutter or Manage recipes.
- **Adding recipes**: put `.OMR` files in the card's `EM1MOD` folder, then press OK on "Load Recipes" at the bottom of the Picture Mode list (Menu > Shooting Menu 1 > Picture Mode). Up to 20 are stored, sorted by name, and they replace all recipes loaded before. If the folder has none, "No Recipe Files" shows and the stored recipes stay.
- **More than 20 files**: only the first 20 the camera finds in the folder are loaded, so keep just the ones you want there.
- **Choosing recipes**: they are in the same list, below the stock picture modes. The chosen recipe stays after the camera is turned off, and its name shows in the Picture Mode cell of the Super Control Panel.
- **Turning a recipe off**: choose any stock picture mode in the list or in the Super Control Panel. If the Picture Mode is Natural after a camera reset or after recalling a Myset, the recipe can still be on, so check the name.
- **Shooting screen and photo**: tone and black and white show on the shooting screen too, but the hue, saturation and brightness changes for individual colors appear only in the photo.
- **Menu language**: the added menus are in Korean when the camera is set to Korean, and in English for every other language.
- **Not checked**: real shooting and saving, picture colors, movies, processing times, waking from sleep, the update itself and going back to stock.
- **After the first install**: check power, shooting, playback and movies before loading any recipes.

### E-M5 Mark III (test support)
Features and menus are the same as on the E-M1 Mark II: recipes (Light, Heavy, Super Heavy), Manage recipes, grain per recipe, star ratings, the hybrid shutter and the [other features](#other-features). The differences:
- **Star ratings**: there is one front button. Each short press changes the stars, and so does turning a dial while holding it. The "Rating button" row in the Playback Menu turns it off.
- **Sequential shooting**: with grain or Heavy on, fewer frames fit in one burst, for the same reason as with the stock Art Filters.
- **Restart record**: if the camera has restarted by itself, the next picture you take leaves `EM1LOG.BIN` (2 KB) in the card's `EM1MOD` folder. When reporting a problem, please attach it and say what you were doing. It is a record of the camera's internal state and holds no pictures.
- **Menu language**: the added menus are in Korean when the camera is set to Korean, and in English for every other language.
- **Not checked**: real shooting and saving, processing times, waking from sleep, the update itself and going back to stock.
- **After the first install**: with every feature off, check power, shooting, playback and movies. Then turn on recipe Light, grain, Heavy and the hybrid shutter one at a time.

### E-M10 Mark II (test support)
- **Choosing recipes**: from the Picture Mode list (Menu > Shooting Menu 1 > Picture Mode, below e-Portrait), or from the icon row that opens when you press OK on the Picture Mode cell of the Super Control Panel. Recipes have a film-cartridge icon.
- **Managing recipes**: the Manage recipes row in the Picture Mode list.
- **Grain**: set strength, size and color grain in the Grain row of the Picture Mode list. The Super Control Panel also has a GRAIN cell.
- **Grain indicator**: a GRAIN logo shows on the left of the shooting screen, below ISO.
- **Star ratings**: in playback, the Fn3 button. Set how many stars it gives in the "Rating button" row at the bottom of the Playback Menu.

#### Test build v3
In the tool, choose **Test build** under **Build** and pick v3 from the list (`--test v3` on the command line). It has been checked in an emulator only, not on a real camera. It adds the following to the list above.

- **Grain**: each recipe keeps its own. A change in the Grain row of the Picture Mode list, or in the GRAIN cell of the Super Control Panel, is saved to the recipe that is on, or to the normal picture modes when no recipe is on. For a recipe that is not on, open its slot in Manage recipes and use the Grain row.
- **Myset**: registering a Myset while a recipe is on saves the recipe too. Recalling it turns on the recipe and its grain.
- **Hybrid shutter**: turn it on in the "Hybrid Shutter" row of the Anti-Shock/Silent menu in Shooting Menu 2 (Off by default). It works in P, A, S and M with single and anti-shock single, without changing the drive mode: electronic first curtain up to 1/320 s, mechanical up to 1/4000 s (anti-shock single stays on the electronic first curtain), electronic up to 1/16000 s. Sequential, silent, flash, bracketing, HDR and bulb work as stock.
- **XMP next to RAW**: shooting RAW with a recipe that carries Lightroom settings saves an `.XMP` of the same name, so the RAW opens with the recipe's look in Lightroom. For recipes imported with v1g, keep their OMR files in `EM1MOD` on the card and open the "Import from card" list once.
- **Updating from v1g**: your recipes stay, and the grain you were using carries over to all of them.
- **Not checked**: anything on a real camera, above all shooting with the hybrid shutter (with the built-in flash too), registering and recalling Mysets from the menu, and whether settings stay after power off.
- **Still open**: the report that exposure changes do not show in the EVF while a recipe is selected is not fixed in v3 either.

## Restoring stock firmware
Restoring removes every added feature (recipes, grain, ratings and so on) and puts the camera back on the stock firmware listed in [supported cameras](#supported-cameras).

1. Take the `.BIN` inside the `restore` folder of the output folder made when you built the firmware (for example `E1259999.BIN` on the E-M1 Mark II). If you lost that folder, build the firmware again from the same official file and `restore` is made again.
2. Put that `.BIN` in the `DCOLYMP` folder at the root of the SD card. Create the folder if it is missing, and replace the modified firmware of the same name if it is still there. Keep only this one file in `DCOLYMP`.
3. Fully charge the battery, put the card in the camera while it is off, then **hold the OK button and turn the camera on.** Do not turn it off or remove the card until the update finishes.
4. Afterwards, delete the `.BIN` inside `DCOLYMP` on the card. The stock firmware does not use the `EM1MOD` folder, so you can delete it too.

On the E-M1 Mark I, E-M5 Mark I and E-M5 Mark III, restoring has not been checked on a real camera either.

## License
Apache License 2.0. Based on [Caduceus](https://github.com/cakelesscoder/caduceus-ep7) and its [E-M1 Mark II port](https://github.com/emudojo/caduceus). Sources and third-party licenses: `tool/NOTICE`.
