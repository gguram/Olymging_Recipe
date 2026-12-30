# E-M5 Mark I

[← Olymging Recipe](../../README_EN.md) · [한국어](../E-M5_Mark_I.md) | **English**

| Stock firmware | Official file | Build | Real-camera test |
|:-:|---|---|---|
| 2.3 | `OLY_E_097_2300_0000_0000.BIN` | test build 1.1.0-beta.2 | ❌ Not done (emulator only) |

Downloading, installing, converting recipes and restoring stock firmware are covered in the [README](../../README_EN.md#installation).

> [!WARNING]
> The builds for this camera are **test builds** that have not been checked on a real camera. Install only if you can accept the risk of a camera that no longer starts. You install and use them entirely at your own risk.

## What is included
- Color recipes (Light), Manage recipes (20 slots)
- Recipes saved in Mysets, XMP beside the RAW

Grain, star ratings, Heavy, Super Heavy, the hybrid shutter, Midtone adjustment, and removal of the video record limit and the focus stacking lens limit are not included.

## How to use it

This is the first E-M5, from 2012.
- **Adding recipes**: put `.OMR` files in the card's `EM1MOD` folder, open "Manage recipes" at the bottom of the Picture Mode list (Menu > Shooting Menu 1 > Picture Mode) and choose "Load all from card". Up to 20 are stored, sorted by name, and they replace all recipes loaded before. If the folder has none, the stored recipes stay.
- **More than 20 files**: Load all from card takes only the first 20 the camera finds in the folder. You can import the others one at a time from a slot.
- **Manage recipes**: open a slot for Mix, Move to another slot, Import from card (pick one file) and Clear slot. It works as described under [Managing recipes for the E-M1 Mark II](E-M1_Mark_II.md#managing-recipes). The screens there are from the E-M1 Mark II, and this camera has no Recipe mode or Grain row.
- **Choosing recipes**: they are in the same list, below the stock picture modes. The chosen recipe stays after the camera is turned off, and its name shows in the Picture Mode cell of the Super Control Panel.
- **Turning a recipe off**: choose any stock picture mode in the list or in the Super Control Panel. A camera reset also turns it off.
- **Mysets**: registering a Myset while a recipe is on saves the recipe too. Recalling it turns the recipe on.
- **XMP beside the RAW**: shooting RAW with a recipe that carries Lightroom settings saves an `.XMP` of the same name beside it, so Lightroom opens the RAW with the recipe's look. An `.XMP` made by another program is left alone. Recipes loaded with 1.0.0-beta.1 do not carry these settings, so load them from the card once more.
- **Shooting screen and photo**: tone and black and white show on the shooting screen too, but the hue, saturation and brightness changes for individual colors appear only in the photo.
- **Menu language**: the added menus are in Korean when the camera is set to Korean, and in English for every other language.
- **Not checked**: real shooting and saving, picture colors, movies, processing times, waking from sleep, the update itself and going back to stock.
- **After the first install**: check power, shooting, playback and movies before loading any recipes.
