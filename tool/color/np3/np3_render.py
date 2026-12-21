"""np3_render.py - reference renderer: applies an NP3 (0310) to sRGB images.

The Nikon pipeline itself is not public.  This renderer implements the
*community forward model* described by the references and is the ground
truth ("reference") for every comparison in verify.py:

  open-camera-color-studio calibrator/np3_format.py (MIT)
      _apply_basic_tone_sliders / _eval_np3_forward  (adapted here)
  np3-lab / ssssota          : field semantics, 257-entry tone-curve table.

Pipeline (all in sRGB-encoded 0..1, operating on a neutral base image):
 1. tone       : custom 257-table if present, else the five sliders
                 (contrast/highlights/shadows/white/black), per RGB channel.
 2. HSL stage  : global saturation, then 8-hue colour blender
                 (hue +-30 deg, chroma +-55 %, brightness +-0.25*s), Gaussian
                 hue weights (sigma 26 deg) centred on 0/30/60/120/180/240/285/325.
 3. grading    : 3 luma zones (shadow/mid/highlight) add an RGB tint + lift.
Not modelled (spatial / unknown): sharpening, mid-range sharpening, clarity.

Assumptions that are NOT in the references (marked ASSUMED): the meaning of
blending/balance (zone overlap and pivot), see _zone_weights.
"""
import numpy as np
from colorlib import rgb_to_hsl, hsl_to_rgb, LUMA
from np3 import NP3, BLENDER_NAMES

BLENDER_CENTERS = np.array([0, 30, 60, 120, 180, 240, 285, 325], float)  # deg (OCCS)
BLENDER_SIGMA = 26.0
HUE_SHIFT_DEG, CHROMA_GAIN, BRIGHT_GAIN, SAT_GAIN = 30.0, 0.55, 0.25, 0.85


def tone_sliders(x, contrast, highlights, shadows, white, black):
    """OCCS `_apply_basic_tone_sliders` (smooth parametric approximation)."""
    x = np.clip(x, 0, 1)
    b_shift, w_shift = black / 100 * 0.14, white / 100 * 0.14
    x = np.clip(x * (1 + w_shift - b_shift) + b_shift, 0, 1)
    c_amt = contrast / 100 * 0.18     # 0.45 (OCCS) x 0.4: Nikon Z6III CAL_C50/C100 shots 2026-12-15
    x = np.clip(x + c_amt * (x - 0.5) * (1 - 4 * (x - 0.5) ** 2) * 2, 0, 1)
    sh_w = np.clip(1 - x / 0.55, 0, 1) ** 1.6
    hi_w = np.clip((x - 0.45) / 0.55, 0, 1) ** 1.6
    return np.clip(x + shadows / 100 * 0.088 * sh_w + highlights / 100 * 0.22 * hi_w, 0, 1)   # shadows 0.22 x 0.4


def tone_function(n: NP3):
    """Return f(x) for x in 0..1 implementing the NP3 tone stage."""
    if n.tone_curve is not None:
        tab = np.asarray(n.tone_curve.raw, float) / 32767.0
        return lambda x: np.interp(np.clip(x, 0, 1) * 256.0, np.arange(257.0), tab)
    p = [n.contrast or 0, n.highlights or 0, n.shadows or 0, n.white_level or 0, n.black_level or 0]
    return lambda x: tone_sliders(x, *p)


def blender_weights(h_deg):
    dh = (h_deg[..., None] - BLENDER_CENTERS + 180) % 360 - 180
    w = np.exp(-0.5 * (dh / BLENDER_SIGMA) ** 2)
    return w / np.maximum(w.sum(-1, keepdims=True), 1e-8)


def _zone_weights(y, blending, balance):
    """ASSUMED semantics.  blending 0..100 widens the shadow/highlight overlap
    (50 reproduces OCCS: edges 0.45/0.55); balance -100..100 moves the split
    pivot (+ = highlights zone reaches further down)."""
    c = 0.5 - 0.25 * balance / 100.0
    d = 0.05 * blending / 50.0
    w_sh = np.clip(1 - y / (c + d), 0, 1) ** 1.5
    w_hi = np.clip((y - (c - d)) / (1 - (c - d)), 0, 1) ** 1.5
    w_mid = np.clip(1 - np.abs(y - 0.5) * 2, 0, 1) ** 1.2
    return w_sh, w_mid, w_hi


def grading_tint(hue_deg, chroma, bright):
    """OCCS tint vector (hue angle convention as in OCCS: yellow ~90 deg)."""
    rad, mag = np.radians(hue_deg), chroma / 100.0
    a, b, l = mag * np.cos(rad) * 0.18, mag * np.sin(rad) * 0.18, bright / 100.0 * 0.12
    return np.array([a + 0.5 * b + l, -0.5 * a + 0.5 * b + l, -b + l])


def render(n: NP3, rgb, stages=("tone", "hsl", "grade")):
    """rgb float array [...,3] in 0..1 -> rendered sRGB float array."""
    x = np.clip(np.asarray(rgb, float), 0, 1)
    if "tone" in stages:
        x = tone_function(n)(x)
    if "hsl" in stages:
        h, s, l = rgb_to_hsl(x)
        cb = np.array([n.color_blender[k] for k in BLENDER_NAMES], float) / 100.0
        w = blender_weights(h)
        hue_shift = (w @ cb[:, 0]) * HUE_SHIFT_DEG * np.clip(s * 2, 0, 1)
        chroma_shift = (w @ cb[:, 1]) * CHROMA_GAIN
        bright_shift = (w @ cb[:, 2]) * BRIGHT_GAIN * s
        sat = n.saturation / 100.0
        s2 = np.clip(s * max(0.0, 1 + SAT_GAIN * sat) * np.maximum(0, 1 + chroma_shift), 0, 1)
        x = hsl_to_rgb(h + hue_shift, s2, np.clip(l + bright_shift, 0, 1))
    if "grade" in stages:
        y = x @ LUMA
        w_sh, w_mid, w_hi = _zone_weights(y, n.blending, n.balance)
        for wz, z in ((w_sh, "shadows"), (w_mid, "midtone"), (w_hi, "highlights")):
            h, c, b = n.grading[z]
            if c or b:
                x = x + wz[..., None] * grading_tint(h, c, b)
        x = np.clip(x, 0, 1)
    return x
