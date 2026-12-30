# E-M10 Mark II

[← Olymging Recipe](../../README_EN.md) · [한국어](../E-M10_Mark_II.md) | **English**

| Stock firmware | Official file | Build | Real-camera test |
|:-:|---|---|---|
| 1.4 | `OLY_E_120_1400_0000_0000.BIN` | test builds 1.0.0-beta.1, 1.1.0-beta.2 | ⚠️ An earlier build only. 1.0.0-beta.1 and 1.1.0-beta.2 are not checked |

Downloading, installing, converting recipes and restoring stock firmware are covered in the [README](../../README_EN.md#installation).

> [!WARNING]
> The builds for this camera are **test builds** that have not been checked on a real camera. Install only if you can accept the risk of a camera that no longer starts. You install and use them entirely at your own risk.

## What is included
| | Test build 1.0.0-beta.1 | Test build 1.1.0-beta.2 |
|---|:-:|:-:|
| Color recipes (Light), Manage recipes | ✓ | ✓ |
| Film grain, star ratings | ✓ | ✓ |
| Grain per recipe | – | ✓ |
| Recipe saved in Mysets | – | ✓ |
| Hybrid shutter | – | ✓ |
| XMP beside the RAW | – | ✓ |

Not included: Heavy, Super Heavy, the video record limit removal and the focus stacking lens limit removal. There is a report that exposure changes do not show in the EVF while a recipe is selected; neither build fixes it.

## How to use it

- **Choosing recipes**: from the Picture Mode list (Menu > Shooting Menu 1 > Picture Mode, below e-Portrait), or from the icon row that opens when you press OK on the Picture Mode cell of the Super Control Panel. Recipes have a film-cartridge icon.
- **Managing recipes**: the Manage recipes row in the Picture Mode list.
- **Grain**: set strength, size and color grain in the Grain row of the Picture Mode list. The Super Control Panel also has a GRAIN cell.
- **Grain indicator**: a GRAIN logo shows on the left of the shooting screen, below ISO.
- **Star ratings**: in playback, the Fn3 button. Set how many stars it gives in the "Rating button" row at the bottom of the Playback Menu.

## Test build 1.1.0-beta.2
In the tool, choose **Test build** under **Build** and pick 1.1.0-beta.2 from the list (`--test 1.1.0-beta.2` on the command line). It has been checked in an emulator only, not on a real camera. It adds the following to the list above.

- **Grain**: each recipe keeps its own. A change in the Grain row of the Picture Mode list, or in the GRAIN cell of the Super Control Panel, is saved to the recipe that is on, or to the normal picture modes when no recipe is on. For a recipe that is not on, open its slot in Manage recipes and use the Grain row.
- **Myset**: registering a Myset while a recipe is on saves the recipe too. Recalling it turns on the recipe and its grain.
- **Hybrid shutter**: turn it on in the "Hybrid Shutter" row of the Anti-Shock/Silent menu in Shooting Menu 2 (Off by default). It works in P, A, S and M with single and anti-shock single, without changing the drive mode: electronic first curtain up to 1/320 s, mechanical up to 1/4000 s (anti-shock single stays on the electronic first curtain), electronic up to 1/16000 s. Sequential, silent, flash, bracketing, HDR and bulb work as stock.
- **XMP next to RAW**: shooting RAW with a recipe that carries Lightroom settings saves an `.XMP` of the same name, so the RAW opens with the recipe's look in Lightroom. For recipes imported with 1.0.0-beta.1, keep their OMR files in `EM1MOD` on the card and open the "Import from card" list once.
- **Updating from 1.0.0-beta.1**: your recipes stay, and the grain you were using carries over to all of them.
- **Not checked**: anything on a real camera, above all shooting with the hybrid shutter (with the built-in flash too), registering and recalling Mysets from the menu, and whether settings stay after power off.
- **Still open**: the report that exposure changes do not show in the EVF while a recipe is selected is not fixed in 1.1.0-beta.2 either.

The slot menu of Manage recipes (Amount, Move, Import from card, Clear) works as described under [Managing recipes for the E-M1 Mark II](E-M1_Mark_II.md#managing-recipes). The screens there are from the E-M1 Mark II.
