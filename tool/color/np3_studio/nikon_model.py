"""Nikon recipe model with constants fitted to the user's own Z6III JPEG pairs (heavy/nikon_fit.py, 2026-12-20).

Same structure as np3/np3_render.py (OCCS); what the real camera showed to be different:
  * tone moves chroma less than per-channel curves do          -> ALPHA: share of the per-channel result, rest is luma-only
  * the saturation slider is stronger                          -> SAT_UP (positive side only; the negative side was not measured)
  * grading brightness does not crush black                    -> scaled by y (1 - y) instead of a plain offset
np3_render.py stays as it is: the camera's own quick NP3 import and its C engine are bit-matched to it."""
import os, sys, json
import numpy as np
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "np3")
if _p not in sys.path:
    sys.path.insert(0, _p)
import np3_render as R                                                   # noqa: E402
from colorlib import rgb_to_hsl, hsl_to_rgb, LUMA                        # noqa: E402

DEF = dict(alpha=1.0, contrast=0.18, hl=0.22, sh=0.088, sat_up=0.85, g_bright=0.12, g_shape=0.0, g_chroma=0.18)
_f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "calib", "nikon_fit.json")
PAR = dict(DEF, **(json.load(open(_f, encoding="utf-8"))["par"] if os.path.exists(_f) else {}))


def tone(n, p=None):
    p = p or PAR
    if n.tone_curve is not None:
        return R.tone_function(n)
    c, h, s, w, b = (v or 0 for v in (n.contrast, n.highlights, n.shadows, n.white_level, n.black_level))
    return lambda x: R.tone_sliders(x, c * p["contrast"] / 0.18, h * p["hl"] / 0.22, s * p["sh"] / 0.088, w, b)


def render(n, rgb, p=None, sigma=None, zone=None):
    p = p or PAR; x = np.clip(np.asarray(rgb, float), 0, 1); f = tone(n, p)
    y = x @ LUMA; pc = f(x)
    x = np.clip(p["alpha"] * pc + (1 - p["alpha"]) * (x + (f(y) - y)[..., None]), 0, 1) if p["alpha"] < 1 else pc
    h, s, l = rgb_to_hsl(x); cb = np.array([n.color_blender[k] for k in R.BLENDER_NAMES], float) / 100
    sg = sigma or R.BLENDER_SIGMA; dh = (h[..., None] - R.BLENDER_CENTERS + 180) % 360 - 180
    w = np.exp(-0.5 * (dh / sg) ** 2); w /= np.maximum(w.sum(-1, keepdims=True), 1e-8)
    sat = n.saturation / 100; sm = 1 + (p["sat_up"] if sat > 0 else 0.85) * sat
    s2 = np.clip(s * max(0.0, sm) * np.maximum(0, 1 + (w @ cb[:, 1]) * R.CHROMA_GAIN), 0, 1)
    x = hsl_to_rgb(h + (w @ cb[:, 0]) * R.HUE_SHIFT_DEG * np.clip(s * 2, 0, 1), s2, np.clip(l + (w @ cb[:, 2]) * R.BRIGHT_GAIN * s, 0, 1))
    y = x @ LUMA; bl, ba = zone(n.blending, n.balance) if zone else (n.blending, n.balance); W = R._zone_weights(y, bl, ba)
    damp = (1 - p["g_shape"]) + p["g_shape"] * np.clip(4 * y * (1 - y), 0, 1)
    for wz, z in zip(W, ("shadows", "midtone", "highlights")):
        gh, c, b = n.grading[z]
        if c or b:
            x = x + (wz * damp)[..., None] * (R.grading_tint(gh, c, 0) * p["g_chroma"] / 0.18 + b / 100 * p["g_bright"])
    return np.clip(x, 0, 1)
