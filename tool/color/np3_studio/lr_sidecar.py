"""The Lightroom settings the camera (np3x/xmp.inc) puts beside a RAW taken with a recipe: part XMPS of its OMR file (omr_card.py).
A Lightroom recipe: its own preset, as it is, with the preset's profile by name / UUID; white balance as shot, exposure at most +-0.5 EV (what the
camera's recipe has; the rest is advice for the shot). Others: fitted Lightroom sliders on the profile "Camera Natural". For the owner only."""
import sys, os, re
import xml.etree.ElementTree as ET
H = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(H); sys.path[:0] = [] if H in sys.path else [H]
import numpy as np
import omr as O, omr_fit as OF, lr_preset as LP, lr_model as LM, hvt
NSC, NSR = "http://ns.adobe.com/camera-raw-settings/1.0/", "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
ET.register_namespace("crs", NSC); ET.register_namespace("rdf", NSR)
HEAD = open(os.path.join(H, "calib", "xmp_head.bin"), "rb").read()
SKIP = {"PresetType", "Cluster", "UUID", "Name", "ShortName", "SortName", "Group", "Description", "Copyright", "ContactInfo", "CameraModelRestriction", "RequiresRGBTables", "HasSettings",
        "AlreadyApplied", "Temperature", "Tint", "IncrementalTemperature", "IncrementalTint", "WhiteBalance", "CameraProfileDigest", "HasCrop", "RawFileName"}
def base():
    t = open(os.path.join(H, "calib", "lr_embed.xmp"), encoding="utf-8").read(); a = dict(re.findall(r'crs:(\w+)="([^"]*)"', t.split("<crs:Look>")[0]))
    for k in SKIP | {"CameraProfile", "ToneCurveName2012"}: a.pop(k, None)
    a.update(WhiteBalance="As Shot", Sharpness="40", SharpenRadius="+1.0", SharpenDetail="25", SharpenEdgeMasking="0", LuminanceSmoothing="0", ColorNoiseReduction="25", ColorNoiseReductionDetail="50", ColorNoiseReductionSmoothness="50"); return a
esc = lambda s: s.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")
def seq(k, p): return "<crs:%s><rdf:Seq>%s</rdf:Seq></crs:%s>" % (k, "".join("<rdf:li>%d, %d</rdf:li>" % q for q in p), k)
def write(a, kids):
    a = dict(a, HasSettings="True", AlreadyApplied="False")
    x = HEAD + ('0"\n   xmlns:crs="%s" xmlns:photoshop="http://ns.adobe.com/photoshop/1.0/"\n   photoshop:SidecarForExtension="ORF"\n   %s>\n%s\n  </rdf:Description>\n </rdf:RDF>\n</x:xmpmeta>\n<?xpacket end="w"?>' % (NSC, "\n   ".join('crs:%s="%s"' % (k, esc(v)) for k, v in a.items()), "\n".join(kids))).encode("utf-8")
    ET.fromstring(x); assert 512 <= len(x) < 16376, len(x); return x
PROF = {}
def unstub(n, note):
    """the preset only names its profile: the profile's settings as Camera Raw itself writes them beside a picture (its tables by their hash, the data stays in Lightroom)"""
    if not PROF:
        sys.path.insert(0, os.path.join(A, "heavy"))
        try: import lr_look; L = lr_look.looks().values()
        except Exception: L = []                                       # no Lightroom here
        PROF[None] = None
        for b in L:
            for e in ET.fromstring(b.lstrip(b"\xef\xbb\xbf \r\n\t")).iter("{%s}Description" % NSR):
                if e.get("{%s}UUID" % NSC): PROF[e.get("{%s}UUID" % NSC)] = e; break
    e = PROF.get(n.get("{%s}UUID" % NSC))
    if e is None: note.append("PROFILE NOT ON THIS PC"); return
    q = "{%s}" % NSC; ok = lambda k: k.startswith(q) and k[len(q):] not in SKIP and not k[len(q):].startswith(("Supports", "Table_")); d = ET.SubElement(ET.SubElement(n, q + "Parameters"), "{%s}Description" % NSR)
    for k, v in e.attrib.items():
        if ok(k): d.set(k, v)
    for c in e:
        if ok(c.tag):
            if len(c): d.append(c)
            else: d.set(c.tag, (c.text or "").strip())
    for k in ("Stubbed",): n.attrib.pop(q + k, None)
def from_preset(raw):
    a = base(); kids = []; note = []
    if raw[:3] == b"s =": raise ValueError("lrtemplate")
    for d in ET.fromstring(raw.lstrip(b"\xef\xbb\xbf \r\n\t")).iter("{%s}RDF" % NSR):
        for e in d.findall("{%s}Description" % NSR):
            for k, v in e.attrib.items():
                if k.startswith("{%s}" % NSC) and k[len(NSC) + 2:] not in SKIP and not k[len(NSC) + 2:].startswith("Supports"): a[k[len(NSC) + 2:]] = v
            for c in e:
                k = c.tag[len(NSC) + 2:]
                if not c.tag.startswith("{%s}" % NSC) or k in SKIP or k.startswith(("Supports", "Table_")): continue
                if not len(c) and not c.attrib: a[k] = (c.text or "").strip(); continue
                if k == "Look":
                    n = c.find("{%s}Description" % NSR); n = c if n is None else n
                    if not n.get("{%s}Name" % NSC): continue
                    if n.find("{%s}Parameters" % NSC) is None: unstub(n, note)
                    note.append("profile " + n.get("{%s}Name" % NSC))
                kids.append(re.sub(r' xmlns:(crs|rdf)="[^"]*"', "", ET.tostring(c, encoding="unicode")).strip()); a.pop(k, None)
    ev = float(a.get("Exposure2012", 0))
    if abs(ev) > .5: a["Exposure2012"] = "%+.2f" % (.5 * np.sign(ev)); note.append("exposure %+.2f kept to 0.5" % ev)
    cp = a.get("CameraProfile", "")
    if not cp.startswith(("Adobe ", "Camera ")): a["CameraProfile"] = "Adobe Standard"; note.append("camera profile '%s' -> Adobe Standard" % cp if cp else "")
    return write(a, kids), ", ".join(n for n in note if n)
GX = np.array([0, 20, 48, 80, 112, 144, 176, 208, 236, 255]); NG = len(GX)
def params(v, mono):
    p = LP.parse(write(base(), [])); y = v[:3 * NG].reshape(3, NG); p["curves"] = [None] + [[(int(g), int(t)) for g, t in zip(GX, q)] for q in y]; r = v[3 * NG:]
    if mono: p["mono"] = True; p["gray"] = list(r[:8])
    else: p["hsl"] = [list(r[8 * i:8 * i + 8]) for i in range(3)]; p["sat"] = r[24]
    return p
def quant(v): v = np.rint(v); v[:3 * NG] = np.maximum.accumulate(np.clip(v[:3 * NG], 0, 255).reshape(3, NG), 1).ravel(); v[3 * NG:] = np.clip(v[3 * NG:], -100, 100); return v
def fit(f, mono):
    px = O.natural_pixels(); x = px[1:8000:9]; g = np.repeat(np.linspace(0, 1, 40)[:, None], 3, 1); hs = np.array([v * (1 - s * np.clip(2 - np.abs((h / 60 + np.array([5, 3, 1])) % 6 - 2), 0, 1)) for h in range(0, 360, 15) for s in (.3, .65) for v in (.4, .8)])
    x = np.concatenate([x, g, hs]); w = np.r_[np.full(len(x) - 40 - len(hs), 1.), np.full(40, 2.), np.full(len(hs), .6)][:, None] ** .5; lab = lambda q: OF.srgb_to_lab(np.clip(q, 0, 1)); T = lab(f(x))
    v = np.r_[np.clip(f(np.repeat(GX[:, None] / 255, 3, 1)), 0, 1).T.ravel() * 255, np.zeros(8 if mono else 25)]
    pr = np.r_[np.zeros(3 * NG), np.full(len(v) - 3 * NG, .06)]                      # slight pull to no change
    def res(v):
        q = v.copy(); q[:3 * NG] = np.maximum.accumulate(np.clip(q[:3 * NG], 0, 255).reshape(3, NG), 1).ravel(); q[3 * NG:] = np.clip(q[3 * NG:], -100, 100)
        p = params(q, mono); p["curves"] = [None] + [[(float(a), float(b)) for a, b in zip(GX, k)] for k in q[:3 * NG].reshape(3, NG)]
        d = (lab(LM.render(p, x)) - T) * w; return np.r_[d.ravel() / (1 + np.abs(d.ravel()) / 12) ** .5, pr * v]
    r = res(v); lam = 1.
    for it in range(14):
        J = np.stack([(res(v + 3 * e) - r) / 3 for e in np.eye(len(v))], 1); G = J.T @ J; b = J.T @ r; ok = 0
        for _ in range(5):
            n = v - np.linalg.solve(G + lam * np.diag(np.diag(G) + 1e-3), b); n[3 * NG:] = np.clip(n[3 * NG:], -100, 100); rn = res(n)
            if rn @ rn < r @ r: ok = (r @ r - rn @ rn) / (r @ r); v, r, lam = n, rn, lam / 4; break
            lam *= 5
        if ok < 1e-3: break
    v = quant(v); p = params(v, mono); t = px[4:8000:7]; d = O.delta_e_srgb(np.clip(LM.render(p, t), 0, 1), f(t)); return v, d
B = ("Red", "Orange", "Yellow", "Green", "Aqua", "Blue", "Purple", "Magenta")
def from_target(f):
    g = f(O.natural_pixels()[1:4000:50]); m = f(np.eye(3) * .7 + .1); sp = np.abs(np.diff(OF.srgb_to_lab(np.clip(f(np.array([[.8, .2, .2], [.2, .7, .2], [.2, .2, .8], [.7, .6, .2]])), 0, 1))[:, 1:], axis=0)).max(); mono = sp < 6
    v, d = fit(f, mono); a = base(); c = v[:3 * NG].reshape(3, NG); r = v[3 * NG:].astype(int); a["CameraProfile"] = "Camera Natural"; a["ToneCurveName2012"] = "Custom"
    if mono: a["ConvertToGrayscale"] = "True"; a.update({"GrayMixer" + b: "%+d" % k if k else "0" for b, k in zip(B, r)})
    else:
        a["ConvertToGrayscale"] = "False"; a["Saturation"] = "%+d" % r[24]
        for i, n in enumerate(("Hue", "Saturation", "Luminance")): a.update({n + "Adjustment" + b: "%+d" % k if k else "0" for b, k in zip(B, r[8 * i:8 * i + 8])})
    return write(a, [seq("ToneCurvePV2012", [(0, 0), (255, 255)])] + [seq("ToneCurvePV2012" + n, zip(GX, q.astype(int))) for n, q in zip(("Red", "Green", "Blue"), c)]), "fitted%s, dE mean %.2f p95 %.2f" % (" b&w" if mono else "", d.mean(), np.percentile(d, 95))
def builtin(rec):
    """target of one of the camera's own recipes (LOOKS.BIN record), Natural in"""
    sys.path[:0] = [os.path.join(A, "np3"), os.path.join(A, "np3_caduceus")]; import np3_to_look as L, caduceus_model as CM
    if not any(rec[:24]) or rec[31] == 0:                                               # Provia: nothing; Tri-X, Acros: black and white (rec 24)
        if rec[24]: return lambda q: np.repeat((np.clip(q, 0, 1) @ np.array([.299, .587, .114]))[..., None], 3, -1)
    k = L.decode_record(rec); return lambda q: CM.render(k, np.asarray(q, float))
def from_omr(b):
    """(settings, note) of an OMR file"""
    r = O.unpack(b); return from_preset(r["lr"]) if r["lr"] else from_target(hvt.target(b) or (lambda q: OF.camera(q, r)))
