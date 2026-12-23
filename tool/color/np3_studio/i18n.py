"""i18n.py - UI language for NP3 Studio and the Olymging Recipe tool (standard library only, same file in both).

Korean source text is the key; lang/<code>.json holds {"_name": "English", "<Korean>": "<translation>", ...}.
Adding a language = one more JSON file (copy en.json, translate the values).  Missing text falls back to English, then Korean.
Engine modules keep writing Korean (some of it is stored inside .OMR files, which must not depend on the language);
the screen translates it with TM().
"""
import json, locale, os, re, sys

SOURCE = "ko"
HAN = re.compile("[\uac00-\ud7a3]")
SPEC = re.compile(r"%(?:[-+ #0]*\d*(?:\.\d+)?[sdifgxr]|%)")
_dirs, _cat, _names = [], {}, {SOURCE: "한국어"}
_lang, _tpl = SOURCE, None


def add_dir(d):
    """register a folder of catalogs (each app adds its own; texts are merged)."""
    global _tpl
    if d in _dirs or not os.path.isdir(d):
        return
    _dirs.append(d); _tpl = None
    for f in sorted(os.listdir(d)):
        if f.endswith(".json"):
            try:
                with open(os.path.join(d, f), encoding="utf-8") as h:
                    c = json.load(h)
            except (OSError, ValueError):          # a broken language file must not stop the app
                continue
            k = f[:-5]; _names[k] = c.pop("_name", _names.get(k, k)); _cat.setdefault(k, {}).update(c)


def languages():
    """[(code, own name)], Korean and English first."""
    return sorted(_names.items(), key=lambda t: (t[0] != "ko", t[0] != "en", t[0]))


def lang():
    return _lang


def set_lang(code):
    global _lang, _tpl
    _lang = code if code in _names else default_lang(); _tpl = None
    return _lang


def default_lang():
    """language of the operating system if there is a catalog for it, else English."""
    c = ""
    if sys.platform == "win32":
        try:
            import ctypes
            c = locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage(), "")
        except Exception:  # noqa
            pass
    c = c or os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or ""
    c = c.split(".")[0]
    for k in (c.replace("_", "-"), c.split("_")[0]):
        if k in _names:
            return k
    return "en" if "en" in _names else SOURCE


def _get(s):
    if _lang == SOURCE:
        return s
    return _cat.get(_lang, {}).get(s) or _cat.get("en", {}).get(s) or s


def T(s, **kw):
    """translate a literal; T("... {name}", name=x) also fills it in."""
    s = _get(s)
    return s.format(**kw) if kw else s


def N_(s):
    """mark a constant for translation (translated later, where it is shown)."""
    return s


def TM(s):
    """translate a finished message from an engine module: exact text, else the %-template it was made from."""
    global _tpl
    if not isinstance(s, str) or _lang == SOURCE or not HAN.search(s):
        return s
    t = _get(s)
    if t != s:
        return t
    if _tpl is None:
        ks = set(_cat.get("en", {})) | set(_cat.get(_lang, {})); _tpl = []
        for k in sorted((k for k in ks if SPEC.search(k)), key=lambda k: -len(SPEC.sub("", k))):
            lit, sp = SPEC.split(k), SPEC.findall(k)
            pat = re.escape(lit[0]) + "".join(("%" if m == "%%" else "(.*?)") + re.escape(x) for m, x in zip(sp, lit[1:]))
            _tpl.append((re.compile(pat, re.S), k))
    for rx, k in _tpl:
        m = rx.fullmatch(s)
        if m:
            return SPEC.sub(lambda q: "%" if q.group() == "%%" else "%s", _get(k)).replace("%s", "\0").replace("%", "%%").replace("\0", "%s") % tuple(TM(g) for g in m.groups())
    return s


add_dir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lang"))
