# Olymging Recipe

[한국어](README.md) | **English**

An unofficial custom firmware tool for the **Olympus OM-D E-M1 Mark II** and **E-M5 Mark II** (test support: **E-M10 Mark II**) that adds **in-camera color recipes** (Nikon Picture Control .NP3 recipes and Lightroom presets used like film simulations), **film grain** and **star ratings**.

No firmware is distributed: the tool patches the official Olympus firmware on your own computer, and includes a converter that turns Nikon recipes and Lightroom presets into camera recipes. Runs on Windows, macOS and Linux.

| Camera | Official firmware | Official file |
|---|---|---|
| OM-D E-M1 Mark II | 3.7 | `OLY_E_125_3700_0000_0000.BIN` |
| OM-D E-M5 Mark II | 4.1 | `OLY_E_118_4100_0000_0000.BIN` |
| OM-D E-M10 Mark II (test support) | 1.4 | `OLY_E_120_1400_0000_0000.BIN` |

The tool reads the official file, detects the camera and adds the matching features. Screens and steps below are for the E-M1 Mark II; see [Differences on the E-M5 Mark II](#differences-on-the-e-m5-mark-ii) for the E-M5 Mark II and E-M10 Mark II.

**Test support (E-M10 Mark II)**: a user has reported that it works on a real camera, but the current build (v1g) has not been checked on a real camera yet. There is a report that exposure changes do not show in the EVF while a recipe is selected; the cause is still being looked into.

> [!WARNING]
> **You install and use this entirely at your own risk (damage, bricking, data loss, loss of warranty and so on).**
> The authors accept no liability for any damage. This is a personal project, not affiliated with Olympus or OM Digital Solutions.
> Do not share the firmware files you build (the OM software license forbids redistribution).

## Features

### Color recipes
Converts Nikon Picture Control recipes (.NP3) and Lightroom presets (.xmp, .lrtemplate) into camera recipes (.OMR) that you pick straight from the Picture Mode list. Load recipes from the card, then set the slot order and the mix amount. Black-and-white recipes come out as true black and white.

![Recipe list](docs/img/en/1_recipe_list.png)

### Recipe modes: Light, Heavy, Super Heavy (E-M1 Mark II)
Each recipe can use one of three ways of making the picture. Pick a recipe in **Manage recipes** and set it in the "Recipe mode" row (Light by default).

| Mode | What it does | Recipe time |
|---|---|---|
| Light | Matches the recipe's colors with the camera's own color controls (tone curve, saturation, hue, saturation and brightness per color). The same colors as the live view. | none |
| Heavy | Applies a color table made from the original preset to every pixel of the picture the camera develops in Natural. Colors are closer to the original. | about 4 s |
| Super Heavy | Heavy's colors plus the original preset's Clarity (local contrast), Texture, Dehaze, Vignetting and grain. | about 16 s |

- The times were measured with one Lightroom preset recipe on a real E-M1 Mark II and do not include grain. After a Heavy or Super Heavy shot, the time shows in that recipe's "Recipe mode" row.
- Live view, movies and the preview inside RAW files use Light colors.
- If a Lightroom preset uses a separate profile, Heavy includes that profile's colors only when the profile is in Lightroom on the PC doing the conversion.
- Super Heavy adds only the effects written in the original preset. Recipes without effect values, and Nikon recipes (.NP3), give the same picture in Super Heavy as in Heavy.
- Super Heavy uses the preset's grain (the menu shows the file's strength and size, the Super Control Panel shows "File"). With no grain in the preset, the picture is saved without grain.
- Lowering the mix (%) weakens the effects by the same amount.
- Heavy and Super Heavy work only with OMR files made by this tool, which reports "Recipe modes: Light, Heavy, Super Heavy" after converting. OMR files made with older versions of the tool, .NP3 files imported directly on the camera, and the camera's built-in recipes (Provia and others) are Light only.
- The values Heavy needs are stored in the camera when you import a recipe, but whether they stay after turning the camera off and on has not been confirmed on a real camera yet. Until then, keep the OMR files you use on the card.
- The color table is made when you first half-press the shutter after turning the camera on (about 0.5 s). Pictures developed before that are saved in Light.
- E4 to E9 in the "Recipe mode" row mean the picture could not be made in Heavy and was saved in Light (E9: Heavy colors without the effects).
- The E-M5 Mark II and E-M10 Mark II are Light only. They read the new OMR files as before.

### Lightroom settings beside RAW files (E-M1 Mark II)
With a recipe on, shooting RAW or RAW+JPG also saves `PC250001.XMP` beside `PC250001.ORF`, so Lightroom opens the picture with the same recipe. The RAW file itself is not changed.
- Recipes made from Lightroom presets (.xmp) use the original settings, with white balance as shot and exposure up to 0.5 EV. Presets that need a separate profile match only if that profile is installed in Lightroom.
- Nikon recipes are approximated with curves and the color mixer on Lightroom's "Camera Natural" profile.
- Recipes made from .lrtemplate presets get no XMP.
- Star ratings go into the same XMP. XMP files made by other programs are left alone.

### Film grain
Round grain modeled on negative film, coarser in the shadows and finer in the highlights. Strength Off/1–6, size S/M/L, set in the filter cell of the Super Control Panel; on the E-M1 Mark II each recipe keeps its own grain. Color grain is Off, Low, Medium or High in Picture Mode > Grain (off by default, never added to black-and-white recipes). Applied to still JPEGs only, never to movies. With grain on, a grain icon shows on the shooting info screen (monitor and viewfinder); it is not shown in movie mode. With RAW+JPG, the preview inside the RAW file has no grain.

![Grain icon on the shooting info screen](docs/img/en/4_grain_info.png)

### Star ratings
Rate images in playback with the front buttons (Fn1/Fn2). Set how many stars each button gives in **Playback Menu > Rating buttons** (in place of the stock Print Order row); the row is grayed out with no card or no pictures. Lightroom and Windows Explorer read the rating (XMP inside JPGs, a .XMP sidecar for ORFs).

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
- A camera running the official firmware in the table above, a fully charged battery, an SD card
- [Python 3.10 or later](https://www.python.org/downloads/) (on Windows, tick "Add python.exe to PATH" during setup)

## Installation
1. Download with **Code > Download ZIP** and unzip.
2. Run `Olymging_Windows.bat` (macOS/Linux: `sh Olymging_Mac_Linux.sh`). The tool opens in your computer's language; switch between English and Korean at the top right.
3. **Firmware tab**: load the official firmware file for your camera; the detected camera is shown. Click **Build firmware**. Without the file, leave the field empty and pick your camera; the tool downloads it from the OM server.
4. Copy `DCOLYMP` and `EM1MOD` from the output folder to the root of the SD card. Keep `restore` on your computer.
5. Put the card in the camera while it is off, then **hold the OK button and turn the camera on.** Do not turn it off or remove the card until the update finishes.
6. Afterwards, delete only the `.BIN` inside `DCOLYMP` on the card.

## Adding recipes
1. On the **Recipes tab**, load Nikon recipes (.NP3) or Lightroom presets (.xmp, .lrtemplate) and click **Convert**.
   - Lightroom presets carry over tone and color only, so the result is close to Lightroom but not identical. The tool suggests exposure, white balance and grain values to set on the camera yourself. Masks, Clarity, Texture, Dehaze and Vignetting are left out.
2. Put the resulting `.OMR` files in the card's `EM1MOD` folder.
3. On the camera, place them in slots with **Manage recipes** (below).

**Black-and-white recipes**: Nikon monochrome recipes become .OMR files in a new format that carries black-and-white data. Both cameras render them as true black and white, mixing R/G/B in the recipe's ratio. **Convert black-and-white .OMR files made with an older version of the tool again, then clear the slot in Manage recipes and import the new file.**

The sources of the 5 bundled recipes are listed in `recipes/README.md`.

## Managing recipes
**Menu > Shooting Menu 1 > Manage recipes** (right below Picture Mode)

| Camera | Where Manage recipes is |
|---|---|
| E-M1 Mark II | Menu > Shooting Menu 1 > Manage recipes |
| E-M5 Mark II, E-M10 Mark II | Menu > Shooting Menu 1 > inside the Picture Mode list, the Manage recipes row below the stock modes (e-Portrait and others) and the recipes |

![Manage recipes menu](docs/img/en/5_mgr_menu.png)

16 slots are shown. Blue boxes are filled slots (name and mix amount); orange boxes are empty slots. Empty slots are hidden from the Picture Mode list and the dial.

![Slot list](docs/img/en/6_mgr_slots.png)

Select a slot and press **OK** to open its menu.

![Slot menu](docs/img/en/7_mgr_slot_menu.png)

| | Menu | What it does |
|---|---|---|
| ① | Mix | How strongly the recipe is applied, 100%–10% |
| ② | Recipe mode | Light, Heavy, Super Heavy ([Recipe modes](#recipe-modes-light-heavy-super-heavy-e-m1-mark-ii)) |
| ③ | Grain | This recipe's grain strength, size and color grain |
| ④ | Move to another slot | Pick the target slot and press OK; the two slots swap places (mode and grain go along) |
| ⑤ | Import from card | Pick from the recipes in the card's `EM1MOD` (split into pages of 14) to put in this slot (add or replace). A newly imported recipe starts in Light with grain off |
| ⑥ | Clear slot | Press OK twice to empty the slot (delete) |

In the slot list, H after a name means Heavy and SH means Super Heavy. The Recipe mode and Grain rows are on the E-M1 Mark II only.

⑤ Import list: OMR recipes on the card come first, the camera's built-in recipes below.

![Import from card](docs/img/en/8_mgr_import.png)

① Mix:

![Mix](docs/img/en/9_mgr_mix.png)

**MENU** goes back. Slots are stored in the camera and stay after the card is removed.

## Differences on the E-M5 Mark II
- **Choosing recipes**: from the Picture Mode list (Menu > Shooting Menu 1 > Picture Mode, below Underwater), or from the icon row that opens when you press OK on the Picture Mode cell of the Super Control Panel. Recipes have a film-cartridge icon.
- **Managing recipes**: the Manage recipes row in the Picture Mode list. There are 21 slots, and the import list is split into pages of 30.
- **Grain**: set in the color space (sRGB) cell of the Super Control Panel: dial for strength, OK for size (S, M, L). Change the color space in the Custom Menu.
- **Grain indicator**: a GRAIN logo shows on the left of the shooting screen, below ISO. It is hidden in movie mode, while recording, and on the screen with all info turned off.
- **Star ratings**: in playback (single image), the button beside the lens. Set how many stars it gives in the "Rating button" row at the bottom of the Playback Menu.
- The card folder name (`EM1MOD`) and recipe files (.OMR) are the same on all cameras.

### E-M10 Mark II (test support)
- **Choosing recipes**: from the Picture Mode list (Menu > Shooting Menu 1 > Picture Mode, below e-Portrait), or from the icon row that opens when you press OK on the Picture Mode cell of the Super Control Panel. Recipes have a film-cartridge icon.
- **Managing recipes**: the Manage recipes row in the Picture Mode list.
- **Grain**: set strength, size and color grain in the Grain row of the Picture Mode list. The Super Control Panel also has a GRAIN cell.
- **Grain indicator**: a GRAIN logo shows on the left of the shooting screen, below ISO.
- **Star ratings**: in playback, the Fn3 button. Set how many stars it gives in the "Rating button" row at the bottom of the Playback Menu.

## Restoring stock firmware
Put the `.BIN` from the output folder's `restore` into `DCOLYMP/` on the card and update as in installation step 5.

## License
Apache License 2.0. Based on [Caduceus](https://github.com/cakelesscoder/caduceus-ep7) and its [E-M1 Mark II port](https://github.com/emudojo/caduceus). Sources and third-party licenses: `tool/NOTICE`.
