# E-M1 Mark II

[← Olymging Recipe](../../README_EN.md) · [한국어](../E-M1_Mark_II.md) | **English**

| Stock firmware | Official file | Build | Real-camera test |
|:-:|---|---|---|
| 3.7 | `OLY_E_125_3700_0000_0000.BIN` | 1.3.0 (confirmed) | ✅ Done (the Super Control Panel AF area dial is checked in the emulator only) |

Downloading, installing, converting recipes and restoring stock firmware are covered in the [README](../../README_EN.md#installation).

> [!WARNING]
> **If you use 1.0.0 to 1.2.0, update to 1.3.0.** It fixes a problem where pressing the HDR / drive button with a recipe in use could shut the camera down. No need to import recipes again.

The installed version is shown in the Manage recipes row of **Shooting Menu 1**.

## What is included
- Color recipes (Light, Heavy, Super Heavy), Manage recipes (16 slots)
- Film grain (saved per recipe), star ratings
- [Handheld High Res Shot](#handheld-high-res-shot), [Live ND](#live-nd)
- Hybrid shutter
- XMP saved beside the RAW (for Lightroom)
- Video record limit removed, focus stacking lens limit removed, recipes saved in custom modes

Known issues:
- The `.XMP` of the last RAW may not be written until the next picture is saved. If you turn the camera off right away, that picture may have no `.XMP`.
- After power-on, a picture taken by touch shutter or the phone app without a half-press may be saved without grain, and Heavy as Light. Half-press the shutter button once and they apply.

## Color recipes

Converts Nikon Picture Control recipes (.NP3) and Lightroom presets (.xmp, .lrtemplate) into camera recipes (.OMR) that you pick straight from the Picture Mode list. Load recipes from the card, then set the slot order and the mix amount. Black-and-white recipes come out as true black and white.

![Recipe list](../img/en/1_recipe_list.png)

## Heavy, Super Heavy

Choose per recipe in **Manage recipes > Recipe mode** (Light by default).

| Mode | What it does | Time |
|---|---|---|
| Light | Matches the recipe with the camera's color controls. Same colors as the live view. | none |
| Heavy | Applies a color table made from the original preset to every pixel, closer to the original colors. | about 4 s |
| Super Heavy | Heavy plus the original preset's Clarity (local contrast), Texture, Dehaze, Vignetting and grain. | about 16 s |

- Heavy and Super Heavy work only with OMR files made by this tool. OMR files from older versions of the tool and the camera's built-in recipes are Light only.
- Live view and movies use Light colors.

## Film grain

Round grain modeled on negative film, coarser in the shadows and finer in the highlights. Strength Off/1–6, size S/M/L, set in the filter cell of the Super Control Panel; each recipe keeps its own grain. Color grain is Off, Low, Medium or High in Picture Mode > Grain (off by default, never added to black-and-white recipes). Applied to still JPEGs only, never to movies. With grain on, a grain icon shows on the shooting info screen (monitor and viewfinder); it is not shown in movie mode. With RAW+JPG, the preview inside the RAW file has no grain.

![Grain icon on the shooting info screen](../img/en/4_grain_info.png)

## Star ratings

Rate images in playback with the front buttons (Fn1/Fn2). Set how many stars each button gives in **Playback Menu > Rating buttons** (in place of the stock Print Order row); the row is grayed out with no card or no pictures. Lightroom and Windows Explorer read the rating (XMP inside JPGs, a .XMP sidecar for ORFs).

## Handheld High Res Shot

Makes a picture of about 50 megapixels (8160×6120) without a tripod. One press takes a series of frames and the camera merges them.

1. Pick High Res Shot in the drive list and press **INFO** (or open High Res Shot in the menu).
2. Set **Shooting Method** to **Handheld**. **Tripod** is the stock method.
3. Turn image stabilization on and press the shutter once. Processing takes about 25 s; the playback, MENU and OK buttons wait until it is done.

- In test pictures, merged scenes had about 1.5 to 1.7 times the detail of a normal picture.
- A scene with weak or blurry detail may be built from the first frame only. The file is still high-res, but its detail is about that of a normal picture.
- High-res pictures (tripod included) get only the **colors** of the recipe. Grain, Heavy and Super Heavy are not applied.

## Live ND

Makes a long exposure as if an ND filter were fitted. One press takes a series of frames and merges them into one picture.

1. Pick **Live ND**, next to High Res Shot, in the drive list.
2. Press **INFO** to choose the strength (ND2 to ND512).
3. Press the shutter once. The shutter speed on screen and in the picture data is the total exposure time.

| Shutter per frame | ND2 | ND8 | ND32 | ND64 | ND128 | ND256 | ND512 |
|---|---|---|---|---|---|---|---|
| 1/60 s | 1/30 s | 1/8 s | 1/2 s | 1 s | 2 s | 4 s | 8 s |
| 1/30 s | 1/15 s | 1/4 s | 1 s | 2 s | 4 s | 8 s | 15 s |

- The shutter of each frame does not go slower than 1/30 s.
- S-AF and electronic-shutter sequential shooting are used only during the shot; your settings then come back. Keep the camera still while it shoots.
- ND8 is confirmed on a real camera. The other strengths are checked in the emulator only.

## Hybrid shutter

For single shots, the shutter type follows the shutter speed. Turn it on in **Shooting Menu 2 > Anti-Shock/Silent > Hybrid Shutter** (Off by default). Works in P, A, S and M.

| Shutter speed | Shutter |
|---|---|
| up to 1/320 s | electronic first curtain (less shutter shock) |
| faster than 1/320 s to 1/8000 s | mechanical |
| faster than 1/8000 s to 1/32000 s | electronic |

- Works in single, anti-shock single and self-timer, without changing the drive mode. It does not act in sequential, silent, flash, High Res Shot, Live ND, Pro Capture, HDR, bracketing or bulb.
- Above 1/8000 s, as with the stock silent shutter, fast subjects can look skewed and LED lighting can show banding.

## Other features

- **Video recording time**: the limit for one clip (29 minutes on stock) is raised to 9 hours. The real length depends on card space, battery and heat.
- **Focus stacking**: the supported-lens check of in-camera Focus Stacking is removed. It can be used with AF lenses that are not on the supported list, but the result is not guaranteed.
- **XMP beside the RAW**: saves a Lightroom `.XMP` beside each RAW shot with a recipe.
- **AF area cell of the Super Control Panel**: turning the dial changes the AF target type (all, single and so on). In this build it is checked in the emulator only.
- **Playback info**: shows the name of the recipe used. For RAW-only pictures the name is read from the `.XMP` beside it (checked in the emulator only).
- **Custom modes**: registering a custom mode (C1 to C3) while a recipe is on saves the recipe and its grain too. Recalling it turns them on.

## Using the Super Control Panel

Press **OK** on the shooting screen to open the Super Control Panel. Move between cells with the **rear dial** (or the arrow pad).

![Super Control Panel areas](../img/en/3_scp_areas.png)

| Area | Front dial | OK |
|---|---|---|
| ① Picture Mode cell: recipe | Steps through recipes and picture modes | Opens the list to pick one |
| ② Filter cell: grain | Strength Off → 1 … 6 | Size S → M → L |

- Cell ① shows the selected recipe's name.
- In the Monotone picture mode, cell ② goes back to the stock monochrome filter cell.

## Managing recipes

**Menu > Shooting Menu 1 > Manage recipes** (right below Picture Mode).

![Manage recipes menu](../img/en/5_mgr_menu.png)

16 slots are shown. Blue boxes are filled slots (name and mix amount); orange boxes are empty slots. Empty slots are hidden from the Picture Mode list and the dial.

![Slot list](../img/en/6_mgr_slots.png)

Select a slot and press **OK** to open its menu.

![Slot menu](../img/en/7_mgr_slot_menu.png)

| | Menu | What it does |
|---|---|---|
| ① | Mix | How strongly the recipe is applied, 100%–10% |
| ② | Recipe mode | Light, Heavy, Super Heavy ([Recipe modes](#heavy-super-heavy)) |
| ③ | Grain | This recipe's grain strength, size and color grain |
| ④ | Move to another slot | Pick the target slot and press OK; the two slots swap places (mode and grain go along) |
| ⑤ | Import from card | Pick from the recipes in the card's `EM1MOD` (split into pages of 14) to put in this slot (add or replace). A newly imported recipe starts in Light with grain off |
| ⑥ | Clear slot | Press OK twice to empty the slot (delete) |

In the slot list, H after a name means Heavy and SH means Super Heavy.

⑤ Import list: OMR recipes on the card come first, the camera's built-in recipes below.

![Import from card](../img/en/8_mgr_import.png)

① Mix:

![Mix](../img/en/9_mgr_mix.png)

**MENU** goes back. Slots are stored in the camera and stay after the card is removed.
