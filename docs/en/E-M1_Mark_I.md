# E-M1 Mark I

[← Olymging Recipe](../../README_EN.md) · [한국어](../E-M1_Mark_I.md) | **English**

| Stock firmware | Official file | Build | Real-camera test |
|:-:|---|---|---|
| 4.6 | `OLY_E_109_4600_0000_0000.BIN` | test build 1.0.0-beta.1, experimental build 1.1.0-beta.7 | ❌ Not done (emulator only) |

Downloading, installing, converting recipes and restoring stock firmware are covered in the [README](../../README_EN.md#installation).

> [!WARNING]
> The builds for this camera are **test builds** that have not been checked on a real camera. Install only if you can accept the risk of a camera that no longer starts. You install and use them entirely at your own risk.

## What is included
- Color recipes (Light), Manage recipes (21 slots)
- Film grain (saved per recipe), star ratings
- XMP beside the RAW
- Midtone adjustment (experimental build 1.1.0-beta.7 only)

Not included: Heavy, Super Heavy, the hybrid shutter, the video record limit removal and the focus stacking lens limit removal.

## How to use it

This is the first E-M1, from 2013. Features and menus are nearly the same as on the E-M5 Mark II. There is no Heavy, Super Heavy or hybrid shutter.
- **Choosing and managing recipes**: use the Picture Mode list (Menu > Shooting Menu 1 > Picture Mode) or the Picture Mode cell of the Super Control Panel. The Manage recipes row is in the Picture Mode list, and there are 21 slots.
- **Grain**: each recipe keeps its own. A change in the Grain row of the Picture Mode list, or in the color space (sRGB) cell of the Super Control Panel (dial for strength, OK for size), is saved to the recipe that is on, or to the normal picture modes when no recipe is on. For a recipe that is not on, open its slot in Manage recipes and use the Grain row. Change the color space in the Custom Menu.
- **Myset**: recalling a Myset that has a recipe turns on the grain saved with that recipe.
- **Updating from an earlier test build**: your recipes stay, and the grain you were using carries over to all of them.
- **Star ratings**: in playback (single image), a front button beside the lens. Which of the two front buttons it is has not been confirmed on a real camera. Set how many stars it gives in the "Rating button" row at the bottom of the Playback Menu.
- **XMP beside RAW**: when you shoot RAW with a recipe that carries Lightroom settings, an `.XMP` with the same name is saved next to it, so Lightroom opens the RAW with the recipe's look.
- **Date**: if the clock has been reset, the stock date setting screen opens when you turn the camera on.
- **Not checked**: real shooting and saving, picture colors, processing times, waking from sleep, the update itself and going back to stock.
- **After the first install**: with every feature off, check power, shooting, playback and movies. Then turn on recipes, grain and star ratings one at a time.

The slot menu of Manage recipes (Amount, Move, Import from card, Clear) works as described under [Managing recipes for the E-M1 Mark II](E-M1_Mark_II.md#managing-recipes). The screens there are from the E-M1 Mark II. On this camera the slot menu also has a Grain row and has no Recipe mode row.

## Midtone (experimental build 1.1.0-beta.7)

> [!NOTE]
> Midtone is only in experimental build 1.1.0-beta.7. In 1.0.0-beta.1, which the tool selects at first, INFO closes the window as in the stock firmware.
>
> **What changed in experimental build 1.1.0-beta.7**
> - The horizontal recipe list opened from Picture Mode in the Super Control Panel no longer closes on INFO. In the emulator, stock firmware and 1.1.0-beta.6 close it and this build keeps it open. OK, MENU and a half-press of the shutter still close it as usual.
> - If Midtone is not ready when you press INFO in the Highlight & Shadow window, the camera tries to prepare it again, and if that fails the window stays open.
> - With no recipe on the camera, or at the Color Creator position, INFO in the horizontal list works as in the stock firmware.
> - That the reported screen was this list is an assumption, and nothing has been checked on a real camera.
>
> If INFO still closes a screen, tell us which screen it was and how you opened it. If it was the Highlight & Shadow window, take a picture right away and send the log file MIDLOG.TXT from the top of the card as well. The recipe list is not logged in this file.

In the tool, choose **Test build** under **Build** and pick 1.1.0-beta.7 from the list (`--test 1.1.0-beta.7` on the command line).

- In the Highlight & Shadow window, **INFO** opens the Midtone screen and INFO again goes back.
- Adjust from -7 to +7 with a dial or the up and down buttons. A long press of **OK** resets it to 0.
- It applies to live view and pictures with a recipe on or off, and stays after power off.
- It is not saved in Mysets.

| Highlight & Shadow window | Midtone +3 | Midtone -3 |
|:-:|:-:|:-:|
| ![Highlight & Shadow window](../img/en/em1mk1/1_highlight_shadow.png) | ![Midtone +3](../img/en/em1mk1/4_midtone_plus3.png) | ![Midtone -3](../img/en/em1mk1/5_midtone_minus3.png) |

These are emulator screens. They have not been checked on a real camera.
