# E-M1 Mark II 1.1.0: Heavy · Super Heavy

[한국어](https://github.com/gguram/Olymging_Recipe/releases/tag/hv6) | **English**

> [!IMPORTANT]
> **Download the ZIP from the [latest release](https://github.com/gguram/Olymging_Recipe/releases/latest), not the files on this old release.** It covers every supported camera and the features of this release.

### E-M1 Mark II 1.0.0 → 1.1.0
- **Recipe modes Light / Heavy / Super Heavy**, chosen per recipe (Manage recipes > Recipe mode).
  - Light: as before, the camera's color controls matched to the recipe.
  - Heavy: a color table made from the original preset, applied to every pixel. Colors closer to the original.
  - Super Heavy: Heavy's colors plus the original preset's Clarity (local contrast), Texture, Dehaze, Vignetting and grain.
- **Grain per recipe**: the Grain row in Manage recipes and the grain cell of the Super Control Panel change and store the current recipe's grain.
- The grain cell of the Super Control Panel now uses the stock text position: the grey bar left in English and other languages is gone, and the grain display is hidden for e-Portrait, Underwater and i-Enhance.
- Star ratings in playback moved to the top left (they were cut off in the viewfinder and covered the protect icon).

### Converter
- OMR files now carry the values for Heavy and Super Heavy. The tool reports which modes each recipe can use.
- The 5 bundled recipes were made again in the new format.
- New OMR files still load as Light on the E-M5 II, E-M10 II and older E-M1 II firmware.

### E-M5 Mark II, E-M10 Mark II
- E-M5 Mark II 1.0.0 and E-M10 Mark II 1.0.0-beta.1 (test support) are unchanged. Recipe modes are Light only.

### Checked on a real camera
- E-M1 Mark II 1.1.0: with one Lightroom preset recipe, Heavy about 4 s and Super Heavy about 16 s (grain not included).

### Not checked yet
- Whether the Heavy values of imported recipes stay in the camera after turning it off and on. Until then, keep the OMR files you use on the card.
- Pictures taken right after turning the camera on, and the effect on burst shooting and AF.

### Important
- **OMR files made with older versions of the tool are Light only.** To use Heavy, convert them again with this tool and import them again in Manage recipes.
- Recipes imported directly from .NP3 on the camera and the camera's built-in recipes are also Light only.

### Updating and going back
- Update: copy `DCOLYMP` and `EM1MOD` made by the tool to the root of the card, then hold OK and turn the camera on. Afterwards delete the `.BIN` inside `DCOLYMP`.
- Back to stock: put the `.BIN` from `restore` into `DCOLYMP` on the card and update the same way.

> Superseded by E-M1 Mark II 1.1.1.
