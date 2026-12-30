# E-M5 Mark III

[← Olymging Recipe](../../README_EN.md) · [한국어](../E-M5_Mark_III.md) | **English**

| Stock firmware | Official file | Build | Real-camera test |
|:-:|---|---|---|
| 1.7 | `OLY_E_137_1700_0000_0000.BIN` | test build 1.0.0-beta.1 | ❌ Not done (emulator only) |

Downloading, installing, converting recipes and restoring stock firmware are covered in the [README](../../README_EN.md#installation).

> [!WARNING]
> The builds for this camera are **test builds** that have not been checked on a real camera. Install only if you can accept the risk of a camera that no longer starts. You install and use them entirely at your own risk.

## What is included
- Color recipes (Light, Heavy, Super Heavy), Manage recipes (16 slots)
- Film grain (saved per recipe), star ratings
- Hybrid shutter
- Video record limit removed, focus stacking lens limit removed, recipes saved in custom modes, XMP beside the RAW

## How to use it

What differs from the E-M1 Mark II:
- **Star ratings**: there is one front button. Each short press changes the stars, and so does turning a dial while holding it. The "Rating button" row in the Playback Menu turns it off.
- **Sequential shooting**: with grain or Heavy on, fewer frames fit in one burst, for the same reason as with the stock Art Filters.
- **Restart record**: if the camera has restarted by itself, the next picture you take leaves `EM1LOG.BIN` (2 KB) in the card's `EM1MOD` folder. When reporting a problem, please attach it and say what you were doing. It is a record of the camera's internal state and holds no pictures.
- **Menu language**: the added menus are in Korean when the camera is set to Korean, and in English for every other language.
- **Not checked**: real shooting and saving, processing times, waking from sleep, the update itself and going back to stock.
- **After the first install**: with every feature off, check power, shooting, playback and movies. Then turn on recipe Light, grain, Heavy and the hybrid shutter one at a time.

## Other features

- **Video recording time**: the limit for one clip (29 minutes on stock) is raised to 9 hours. The real length depends on card space, battery and heat.
- **Focus stacking**: the supported-lens check of in-camera Focus Stacking is removed. It can be used with AF lenses that are not on the supported list, but the result is not guaranteed.
- **Custom modes**: registering a custom mode while a recipe is on saves the recipe and its grain too. Recalling it turns them on.
- **XMP beside the RAW**: shooting RAW with a recipe that carries Lightroom settings saves an `.XMP` of the same name beside it, so Lightroom opens the RAW with the recipe's look.

These too have been checked in an emulator only.

## Screens and controls

The recipe list, Heavy and Super Heavy, grain, the Super Control Panel, Manage recipes and the hybrid shutter look and work as in the [E-M1 Mark II guide](E-M1_Mark_II.md). The screens there are from the E-M1 Mark II.
