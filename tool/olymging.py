#!/usr/bin/env python3
"""Olymging Recipe 변환 도구 (지원 기종과 순정 펌웨어 버전: tool/releases.json, README.md)

창 하나에 탭 두 개:
  [펌웨어]  공식 펌웨어 파일을 불러오면 기종을 알아내고, 그 기종용 Olymging Recipe 기능을 더한 업데이트 파일을 만듭니다.
  [레시피]  니콘 픽처 컨트롤 레시피(.NP3)와 라이트룸 프리셋(.xmp, .lrtemplate)을 불러와 카메라용 레시피(.OMR)로 바꿉니다(색감 자동 변환, 두 기종 공통).

  python olymging.py                                   창 열기
  python olymging.py --firmware 공식.BIN               펌웨어만 (명령줄, 기종 자동)
  python olymging.py --firmware 공식.BIN --test [버전] 시험판으로 (releases.json의 tests. 버전을 빼면 가장 새 시험판)
  python olymging.py --recipes 파일.NP3 폴더 ...       레시피만 (명령줄)
  python olymging.py --lang en                         화면 언어 (ko, en. 기본은 영어, 창 오른쪽 위에서도 바꿈)

언어 파일: tool/lang/*.json (이 도구), tool/color/np3_studio/lang/*.json (변환기). 파일을 더하면 언어가 늘어남.
기종별 빌드는 tool/releases.json 에서 정합니다(빌드 교체: tool/set_release.py).
결과는 output/<날짜-시간>/ 에 SD 카드에 그대로 복사할 수 있는 모양으로 생깁니다.
올림푸스/OM 펌웨어는 이 도구에 들어 있지 않고, 도구가 내려받지도 않습니다. 카메라와는 통신하지 않습니다.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

TOOL = Path(__file__).resolve().parent
ROOT = TOOL.parent
sys.path.insert(0, str(TOOL / 'color' / 'np3_studio'))
import i18n                        # noqa: E402  (NP3 Studio와 같은 파일)
from i18n import T, TM             # noqa: E402
i18n.add_dir(str(TOOL / 'lang'))
SETTINGS = ROOT / 'settings.json'


def _version() -> str:
    """지금 버전 (tool/versions.json 맨 위 항목)."""
    try:
        return json.loads((TOOL / 'versions.json').read_text(encoding='utf-8'))['versions'][0]['version']
    except Exception:
        return ''


APP = ('Olymging Recipe Tool ' + _version()).strip()     # 도구 버전. 펌웨어 버전(기종별 X.Y.Z)과 다름


def cameras() -> dict:
    """기종별 설정 (tool/releases.json). enabled가 false인 기종은 도구에서 숨김."""
    d = json.loads((TOOL / 'releases.json').read_text(encoding='utf-8'))
    return {k: {**v, 'id': k} for k, v in d.items() if not k.startswith('_') and v.get('enabled', True)}


def listed(cams):
    """화면과 안내에 이름을 보이는 기종. listed가 false면 공식 파일을 넣었을 때만 알아봄."""
    return {k: v for k, v in cams.items() if v.get('listed', True)}


def new_out() -> Path:
    return ROOT / 'output' / time.strftime('%Y%m%d-%H%M%S')


def saved_lang() -> str:
    try:
        return json.loads(SETTINGS.read_text(encoding='utf-8')).get('lang', '')
    except (OSError, ValueError, AttributeError):
        return ''                  # 고른 적 없음 -> 영어


def save_lang(code):
    try:
        SETTINGS.write_text(json.dumps({'lang': code}), encoding='utf-8')
    except OSError:
        pass                       # 저장이 안 돼도 이번 실행에는 적용됨


# ---------------------------------------------------------------- 펌웨어
UNTESTED = '주의: {name} 지원은 시험 단계입니다. 이 판은 아직 실제 카메라에서 확인하지 않았으니, 설치 후 문제가 생기면 restore 폴더의 순정 파일로 되돌리세요.'
TEST_BUILD = '주의: {name} {build}은 실제 카메라에서 확인하지 않은 시험판입니다. 설치 후 문제가 생기면 restore 폴더의 순정 파일로 되돌리세요.'
NEVER_RUN = '주의: {name}용은 실제 카메라에서 한 번도 실행한 적이 없는 시험판입니다. 설치 후 카메라가 켜지지 않을 수도 있습니다. 그 위험을 받아들일 수 있을 때만 설치하세요.'


def caution(cam):
    """시험 지원 기종의 주의 문구. never_run이면 실제 카메라에서 돌려 본 적이 없는 판."""
    if cam.get('test_build') and not cam.get('never_run'):
        return T(TEST_BUILD, name=cam['name'], build=cam['label'])
    return T(NEVER_RUN if cam.get('never_run') else UNTESTED, name=cam['name'])


def detect(path: Path):
    """공식 파일 -> (기종 id, 설정). 크기와 SHA-256이 releases.json의 공식 파일과 같아야 함."""
    size = path.stat().st_size
    cams = {k: v for k, v in cameras().items() if v['stock_size'] == size}
    if not cams:
        return None, None
    h = hashlib.sha256(path.read_bytes()).hexdigest()
    for k, v in cams.items():
        if v['stock_sha256'] == h:
            return k, v
    return None, None


def tracks(cam):
    """기종의 판을 (확인 완료판 또는 None, 시험판 목록)으로 나눔.

    releases.json의 기종 항목이 기본판이고 tests는 그 뒤에 나온 시험판(오래된 것부터).
    기본판을 실제 카메라에서 확인하지 않은 기종(untested)은 기본판도 시험판에 들어감."""
    base = {k: v for k, v in cam.items() if k != 'tests'}
    extra = [{**base, **t, 'untested': True, 'test_build': True} for t in cam.get('tests', [])]
    return (None, [base] + extra) if cam.get('untested') else (base, extra)


def choose(cam, test=None):
    """test: None=기본판, True=가장 새 시험판, 문자열=그 버전의 시험판(옛 작업 이름도 받음). 없으면 None."""
    ok, tests = tracks(cam)
    if test is None:
        return ok or tests[0]
    if test is True:
        return tests[-1] if tests else None
    want = str(test).lower()
    return next((t for t in tests if want in (t['label'].lower(), t['release'].split('-')[-1].lower())), None)


def find_stock():
    for k, v in cameras().items():
        for d in (ROOT, ROOT / 'input', TOOL, Path.home() / 'Downloads'):
            p = d / v['stock_name']
            if p.is_file() and p.stat().st_size == v['stock_size']:
                return p
    return None


def support_lines(cams) -> list:
    """화면과 안내에 쓰는 지원 기종 줄: 정식 지원, 시험 지원 따로, 기종마다 순정 펌웨어 버전."""
    c = listed(cams).values()
    full = [f'{x["name"]} {x["firmware"]}' for x in c if not x.get('untested')]
    test = [f'{x["name"]} {x["firmware"]}' for x in c if x.get('untested')]
    out = [T('지원: ') + ', '.join(full)]
    if test:
        out.append(T('시험 지원: ') + ', '.join(test))
    return out


def _run(cmd, log) -> int:
    env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8', PYTHONUNBUFFERED='1')
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env,
                         creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    buf = b''
    while True:
        c = p.stdout.read(1)
        if not c:
            break
        if c in (b'\n', b'\r'):
            if buf.strip():
                log('  ' + buf.decode('utf-8', 'replace'), replace=(c == b'\r'))
            buf = b''
        else:
            buf += c
    if buf.strip():
        log('  ' + buf.decode('utf-8', 'replace'))
    return p.wait()


def _build_em1(cam, stock, out, log) -> bool:
    cmd = [sys.executable, str(TOOL / 'caduceus.py'), 'build', '--camera', cam['id'],
           '--release', cam['release'], '--out', str(out)]
    if stock:
        cmd += ['--stock', str(stock)]
    if _run(cmd, log) != 0:
        return False
    if _run([sys.executable, str(TOOL / 'caduceus.py'), 'verify', str(out)], log) != 0:
        log(T('\n검사에 실패했습니다. 이 파일은 카메라에 넣지 마세요.'))
        return False
    return True


def _build_em5(cam, stock, out, log) -> bool:
    sys.path.insert(0, str(TOOL))
    import em5_build
    try:
        data = Path(stock).read_bytes()
        em5_build.build(TOOL / 'releases' / cam['id'] / cam['release'], data, out, log=lambda s: log('  ' + s))
        return True
    except (em5_build.Refuse, OSError, RuntimeError) as e:
        log('  ' + str(e))
        return False


def build_firmware(stock, log, test=None) -> Path | None:
    cams = cameras()
    if not stock:
        log(T('공식 펌웨어 파일을 불러와 주세요. 이 도구는 펌웨어를 내려받지 않습니다.'))
        for line in support_lines(cams):
            log('  ' + line)
        return None
    cam_id, cam = detect(Path(stock))
    if not cam:
        log(T('공식 펌웨어 파일이 아닙니다: {path}', path=stock))
        log(T('지원 파일: ') + ', '.join(f'{c["name"]} {c["firmware"]} ({c["stock_name"]})' for c in listed(cams).values()))
        log(T('펌웨어 버전이 다르면 받지 않습니다. 카메라와 파일을 위 버전으로 맞춰 주세요.'))
        log(T('목록에 없는 기종이면 GitHub에서 최신 ZIP을 받아 주세요. 예전 ZIP에는 나중에 추가된 기종이 없습니다.'))
        return None
    full = cam
    cam = choose(full, test)
    if not cam:
        names = ', '.join(t['label'] for t in tracks(full)[1])
        log(T('{name}에는 그 시험판이 없습니다. 있는 시험판: {list}', name=full['name'], list=names or T('없음')))
        return None
    out = new_out()
    log(T('{app}: {name} 순정 {fw} 펌웨어에 기능을 더합니다 (만들 펌웨어 버전 {build}).', app=APP, name=cam['name'], fw=cam['firmware'], build=cam['label']))
    if cam.get('untested'):
        log(caution(cam))
    log(T('공식 펌웨어 파일: {path}', path=stock))
    ok = (_build_em1 if cam['builder'] == 'caduceus' else _build_em5)(cam, stock, out, log)
    if not ok:
        log(T('\n펌웨어를 만들지 못했습니다. 아무 파일도 쓰지 않았습니다.'))
        if out.exists() and not any(out.rglob('*.BIN')):
            shutil.rmtree(out, ignore_errors=True)
        return None
    (out / 'info').mkdir(exist_ok=True)
    for f in ('SHA256SUMS', 'RELEASE', 'CAMERA'):        # 검사가 끝난 기록은 info 폴더로
        if (out / f).is_file():
            (out / f).replace(out / 'info' / f)
    (out / 'info' / 'BUILD').write_text(f'{cam["name"]} {cam["label"]} (stock {cam["firmware"]}, {cam["release"]})\n', encoding='utf-8')
    n = bundled_recipes(out / 'EM1MOD')
    card = cam['card_name']
    log(T('\n완료했습니다. 결과 폴더:'))
    log(f'  {out}')
    log(T('\n다음 순서:'))
    log(T('  1. DCOLYMP(수정된 펌웨어)와 EM1MOD(기본 레시피 {n}개) 폴더를 SD 카드 맨 위에 복사합니다.', n=n))
    log(T('  2. 배터리를 완충하고, 전원을 끈 카메라에 카드를 넣은 뒤 OK 버튼을 누른 채 전원을 켭니다.'))
    log(T('     끝날 때까지 전원을 끄거나 카드를 빼지 마세요.'))
    log(T('  3. 끝나면 카드의 DCOLYMP 안 {card}을 지웁니다.', card=card))
    log(T('  restore 폴더는 순정으로 되돌릴 때 쓰니 컴퓨터에 보관합니다 (카드에 넣지 않음).'))
    if cam.get('untested'):
        log('\n' + caution(cam))
    return out


def bundled_recipes(dest: Path) -> int:
    n = 0
    rec = ROOT / 'recipes'
    if rec.is_dir():
        for p in sorted(rec.iterdir()):
            if p.suffix.upper() == '.OMR':
                dest.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, dest / p.name.upper())
                n += 1
    return n


# ---------------------------------------------------------------- 레시피
def load_converter(log):
    try:
        import numpy  # noqa: F401
    except ImportError:
        log(T('색 변환에 필요한 numpy를 설치합니다 (python -m pip install --user numpy) ...'))
        if _run([sys.executable, '-m', 'pip', 'install', '--user', 'numpy>=2.0'], log) != 0:
            log(T('numpy를 설치하지 못했습니다. 명령 프롬프트에서 "python -m pip install numpy"를 실행해 주세요.'))
            return None
        import importlib
        import site
        importlib.invalidate_caches()
        if site.getusersitepackages() not in sys.path:
            sys.path.append(site.getusersitepackages())
    p = str(TOOL / 'color' / 'np3_studio')
    if p not in sys.path:
        sys.path.insert(0, p)
    import omr                     # NP3 Studio와 같은 변환식 (그대로 복사, 결과 비트 일치)
    return omr


RECIPE_EXT = ('.NP3', '.NP2', '.NCP', '.XMP', '.LRTEMPLATE')     # 니콘 레시피, 라이트룸 프리셋


def collect_np3(paths):
    out = []
    for a in paths:
        p = Path(str(a).strip('"'))
        for q in (sorted(p.rglob('*')) if p.is_dir() else [p]):
            if q.is_file() and q.suffix.upper() in RECIPE_EXT and not q.name.startswith('._') and q not in out:
                out.append(q)
    return out


def convert_recipes(np3s, log) -> Path | None:
    if not np3s:
        log(T('바꿀 레시피(.NP3)나 라이트룸 프리셋(.xmp, .lrtemplate)이 없습니다.'))
        return None
    omr = load_converter(log)
    if omr is None:
        return None
    dest = new_out() / 'EM1MOD'
    dest.mkdir(parents=True, exist_ok=True)
    log(T('레시피 {n}개를 카메라용 OMR로 바꿉니다 (한 개에 몇 초씩 걸립니다).', n=len(np3s)))
    used, done = set(), 0
    for i, p in enumerate(np3s, 1):
        try:
            raw = p.read_bytes()
            r = omr.from_file(raw, p.stem, True)
            k = omr.card_name(p.stem, raw, used)
            used.add(k)
            data = omr.pack(r)
            try:                   # Heavy, Super Heavy, RAW 옆 XMP에 쓰는 값까지 넣은 한 파일 (NP3 Studio와 같음)
                import omr_card
                data = omr_card.complete(data)[0]
                heavy = any(t == b'HVP1' for t, _ in omr_card.parts(data))
            except Exception:      # 넣지 못하면 Light용 파일 그대로
                heavy = False
            (dest / (k + '.OMR')).write_bytes(data)
            log(f'{i}/{len(np3s)}  {p.name} -> {k}.OMR\n    ' + omr.report(r)
                + '\n    ' + (T('레시피 모드: Light, Heavy, Super Heavy') if heavy else T('레시피 모드: Light만')))
            done += 1
        except Exception as e:     # 한 파일이 잘못돼도 나머지는 계속
            log(f'{i}/{len(np3s)}  ' + T('{file}: 바꾸지 못함 ({why})', file=p.name, why=TM(str(e))))
    log(T('\n완료했습니다. {n}개를 만들었습니다. 결과 폴더:', n=done))
    log(f'  {dest}')
    log(T('  이 EM1MOD 폴더의 .OMR 파일을 SD 카드의 EM1MOD 폴더에 넣고 카메라에서 "카드에서 가져오기"를 하세요.'))
    return dest.parent


# ---------------------------------------------------------------- 창
def gui():
    import tkinter as tk

    root = tk.Tk()
    root.title(APP)
    root.geometry('760x560')
    root.minsize(620, 460)
    keep = dict(stock=str(find_stock() or ''), files=[], fw={}, rc={}, logs={}, tab=0, track='', tlabel='', cam='')
    build_window(root, keep)
    root.mainloop()


def build_window(root, keep):
    """창 내용. 언어를 바꾸면 keep(고른 파일, 결과, 기록)을 그대로 두고 다시 그림."""
    import tkinter as tk
    from tkinter import filedialog, ttk
    from tkinter.scrolledtext import ScrolledText

    for w in root.winfo_children():
        w.destroy()
    busy = []                      # 실행 중인 작업 (그동안 언어 바꾸기를 막음)
    nb = ttk.Notebook(root)
    nb.pack(fill='both', expand=True, padx=10, pady=10)

    def make_log(parent, key):
        box = ScrolledText(parent, height=14, state='disabled', wrap='word', font=('Consolas', 9))
        if keep['logs'].get(key):
            box.configure(state='normal')
            box.insert('end', keep['logs'][key])
            box.see('end')
            box.configure(state='disabled')

        def log(s, replace=False):
            def f():
                box.configure(state='normal')
                if replace:
                    box.delete('end-2l', 'end-1l')
                box.insert('end', s + '\n')
                box.see('end')
                box.configure(state='disabled')
                keep['logs'][key] = box.get('1.0', 'end-1c')
            root.after(0, f)
        return box, log

    def open_dir(p):
        if p and Path(p).exists():
            if sys.platform == 'win32':
                os.startfile(p)
            else:
                subprocess.run(['open' if sys.platform == 'darwin' else 'xdg-open', str(p)])

    def worker(btns, job, done):
        for b in btns:
            b.configure(state='disabled')
        busy.append(1)
        lang_box.configure(state='disabled')

        def finish(res):
            for b in btns:
                b.configure(state='normal')
            busy.pop()
            if not busy:
                lang_box.configure(state='readonly')
            done(res)

        def run():
            res = None
            try:
                res = job()
            finally:
                root.after(0, lambda: finish(res))
        threading.Thread(target=run, daemon=True).start()

    # ---- 펌웨어 탭
    cams = cameras()
    fw = ttk.Frame(nb, padding=12)
    nb.add(fw, text=T('  펌웨어  '))
    ttk.Label(fw, text=T('공식 펌웨어 파일을 불러오면 기종을 알아내 그 기종용 업데이트 파일을 만듭니다.')).pack(anchor='w')
    ttk.Label(fw, text='\n'.join(support_lines(cams)), foreground='#666',
              justify='left').pack(anchor='w', pady=(2, 8))
    row = ttk.Frame(fw)
    row.pack(fill='x')
    ttk.Label(row, text=T('공식 펌웨어')).pack(side='left')
    st = tk.StringVar(value=keep['stock'])
    ttk.Entry(row, textvariable=st).pack(side='left', fill='x', expand=True, padx=6)

    def pick_stock():
        p = filedialog.askopenfilename(title=T('공식 펌웨어 파일 고르기'),
                                       filetypes=[(T('올림푸스 펌웨어'), 'OLY_E_*.BIN'), ('BIN', '*.BIN'), (T('모든 파일'), '*.*')])
        if p:
            st.set(p)
    ttk.Button(row, text=T('불러오기'), command=pick_stock).pack(side='left')
    info = tk.StringVar()
    info_lb = ttk.Label(fw, textvariable=info, wraplength=700, justify='left')
    info_lb.pack(anchor='w', pady=(6, 0))
    # 만들 판: 확인 완료(실제 카메라에서 확인한 판) / 시험판(확인하지 않은 판). 기종을 알아낸 뒤에만 보임.
    trk = ttk.Frame(fw)
    tv = tk.StringVar(value=keep['track'])
    ttk.Label(trk, text=T('만들 판:')).pack(side='left')
    rb_ok = ttk.Radiobutton(trk, variable=tv, value='ok')
    rb_ok.pack(side='left', padx=(8, 0))
    rb_test = ttk.Radiobutton(trk, variable=tv, value='test')
    rb_test.pack(side='left', padx=(14, 0))
    tl = tk.StringVar(value=keep['tlabel'])
    tl_box = ttk.Combobox(trk, textvariable=tl, state='readonly', width=8)   # 시험판이 여럿일 때만 보임
    tnote = tk.StringVar()
    ttk.Label(trk, textvariable=tnote, foreground='#666').pack(side='right')

    def on_path(*_):
        # 상태 줄: 할 일(회색), 알아낸 기종(초록), 시험 지원 주의(주황), 잘못된 파일(빨강). 맞는 파일일 때만 만들기 버튼이 켜짐.
        s = st.get().strip()
        keep['stock'] = s
        c = full = None
        if not s:
            text, color = T('공식 펌웨어 파일을 불러와 주세요. 이 도구는 펌웨어를 내려받지 않습니다.'), '#666'
        elif not Path(s).is_file():
            text, color = T('파일을 찾을 수 없습니다.'), '#a33'
        else:
            k, c = detect(Path(s))
            if c:
                full = c
                ok, tests = tracks(full)
                labels = [t['label'] for t in tests]
                if keep['cam'] != k:                    # 다른 기종의 파일: 기본판으로
                    keep['cam'] = k
                    tv.set('ok' if ok else 'test')
                    tl.set(labels[0] if labels else '')
                if tv.get() not in ('ok', 'test') or (tv.get() == 'ok' and not ok) or (tv.get() == 'test' and not tests):
                    tv.set('ok' if ok else 'test')
                if tl.get() not in labels:
                    tl.set(labels[0] if labels else '')
                rb_ok.configure(text=T('확인 완료 {build}', build=ok['label']) if ok else T('확인 완료 (이 기종은 아직 없음)'),
                                state='normal' if ok else 'disabled')
                rb_test.configure(text=(T('시험판') if len(tests) > 1 else T('시험판 {build}', build=labels[0])) if tests else T('시험판 (없음)'),
                                  state='normal' if tests else 'disabled')
                tl_box.configure(values=labels)
                if len(tests) > 1:
                    tl_box.pack(side='left', padx=(6, 0), after=rb_test)
                else:
                    tl_box.pack_forget()
                c = ok if tv.get() == 'ok' else next(t for t in tests if t['label'] == tl.get())
                tnote.set(T('실제 카메라에서 확인한 판') if tv.get() == 'ok' else T('실제 카메라에서 확인하지 않은 판'))
                text = T('감지된 기종: {name}, 순정 {fw}  (만들 펌웨어 버전 {build})', name=c['name'], fw=c['firmware'], build=c['label'])
                color = '#a60' if c.get('untested') else '#170'
                if c.get('note'):
                    text += '\n' + T('이 시험판에서 달라진 점: {note}', note=T(c['note']))
                if c.get('untested'):
                    text += '\n' + caution(c)
            else:
                text, color = T('지원하는 공식 펌웨어 파일이 아닙니다. 위 목록의 기종과 버전인지 확인해 주세요.') + '\n' + T('목록에 없는 기종이면 GitHub에서 최신 ZIP을 받아 주세요. 예전 ZIP에는 나중에 추가된 기종이 없습니다.'), '#a33'
        info.set(text)
        info_lb.configure(foreground=color)
        if full:
            trk.pack(fill='x', pady=(6, 0), before=info_lb)
        else:
            trk.pack_forget()
        keep['track'], keep['tlabel'] = tv.get(), tl.get()
        if not busy:
            tl_box.configure(state='readonly')
            fw_go.configure(state='normal' if c else 'disabled')
    st.trace_add('write', on_path)
    rb_ok.configure(command=on_path)
    rb_test.configure(command=on_path)
    tl_box.bind('<<ComboboxSelected>>', on_path)
    brow = ttk.Frame(fw)
    brow.pack(fill='x', pady=8)
    fw_go = ttk.Button(brow, text=T('펌웨어 만들기'))
    fw_go.pack(side='left')
    fw_open = ttk.Button(brow, text=T('결과 폴더 열기'), state='disabled')
    fw_open.pack(side='left', padx=6)
    fw_box, fw_log = make_log(fw, 'fw')
    fw_box.pack(fill='both', expand=True)
    fw_res = keep['fw']
    if fw_res.get('out'):
        fw_open.configure(state='normal')
    on_path()

    def fw_run():
        s = st.get().strip()
        if s and not Path(s).is_file():
            fw_log(T('파일을 찾을 수 없습니다: {path}', path=s))
            return

        def done(res):
            fw_res['out'] = res
            fw_open.configure(state='normal' if res else 'disabled')
            on_path()
        want = tl.get() if tv.get() == 'test' else None
        worker([fw_go, rb_ok, rb_test, tl_box], lambda: build_firmware(Path(s) if s else None, fw_log, want), done)
    fw_go.configure(command=fw_run)
    fw_open.configure(command=lambda: open_dir(fw_res.get('out')))

    # ---- 레시피 탭
    rc = ttk.Frame(nb, padding=12)
    nb.add(rc, text=T('  레시피  '))
    ttk.Label(rc, text=T('니콘 레시피(.NP3, .NP2, .NCP)나 라이트룸 프리셋(.xmp, .lrtemplate)을 불러와 카메라용 레시피(.OMR)로 바꿉니다.')).pack(anchor='w')
    ttk.Label(rc, text=T('톤 커브, 채도, 컬러 블렌더, 컬러 그레이딩을 카메라 색 조절값으로 자동 번역합니다.'),
              foreground='#666').pack(anchor='w', pady=(2, 8))
    lrow = ttk.Frame(rc)
    lrow.pack(fill='x')
    lb = tk.Listbox(lrow, height=6, selectmode='extended')
    lb.pack(side='left', fill='x', expand=True)
    files = keep['files']

    def refresh():
        lb.delete(0, 'end')
        for p in files:
            lb.insert('end', p.name)
        rc_go.configure(text=T('변환하기 ({n}개)', n=len(files)))
        if not busy:
            rc_go.configure(state='normal' if files else 'disabled')

    def add(paths):
        for p in collect_np3(paths):
            if p not in files:
                files.append(p)
        refresh()

    def remove():
        for i in reversed(lb.curselection()):
            del files[i]
        refresh()
    side = ttk.Frame(lrow)
    side.pack(side='left', fill='y', padx=(6, 0))
    ttk.Button(side, text=T('파일 불러오기'), command=lambda: add(filedialog.askopenfilenames(
        title=T('레시피 고르기'), filetypes=[(T('레시피·라이트룸 프리셋'), '*.NP3 *.NP2 *.NCP *.xmp *.lrtemplate'), (T('모든 파일'), '*.*')]))).pack(fill='x')
    ttk.Button(side, text=T('폴더 불러오기'), command=lambda: add(
        [d] if (d := filedialog.askdirectory(title=T('레시피가 든 폴더 고르기'))) else [])).pack(fill='x', pady=4)
    ttk.Button(side, text=T('선택 빼기'), command=remove).pack(fill='x')
    crow = ttk.Frame(rc)
    crow.pack(fill='x', pady=8)
    rc_go = ttk.Button(crow, text=T('변환하기 ({n}개)', n=len(files)))
    rc_go.pack(side='left')
    rc_open = ttk.Button(crow, text=T('결과 폴더 열기'), state='disabled')
    rc_open.pack(side='left', padx=6)
    rc_box, rc_log = make_log(rc, 'rc')
    rc_box.pack(fill='both', expand=True)
    rc_res = keep['rc']
    if rc_res.get('out'):
        rc_open.configure(state='normal')
    refresh()

    def rc_run():
        todo = list(files)

        def done(res):
            rc_res['out'] = res
            rc_open.configure(state='normal' if res else 'disabled')
            refresh()
        worker([rc_go], lambda: convert_recipes(todo, rc_log), done)
    rc_go.configure(command=rc_run)
    rc_open.configure(command=lambda: open_dir(rc_res.get('out')))

    foot = ttk.Label(root, text=T('비공식 도구입니다. 설치와 사용으로 생기는 문제는 사용자 본인 책임입니다 (README.md).'),
                     foreground='#a33')
    foot.pack(anchor='w', padx=12, pady=(0, 8))
    # ---- 언어 (탭 줄 오른쪽)
    langs = i18n.languages()
    lang_box = ttk.Combobox(root, state='readonly', width=10, values=[n for _, n in langs])
    lang_box.set(dict(langs)[i18n.lang()])
    lang_box.place(relx=1.0, x=-10, y=6, anchor='ne')

    def on_lang(_):
        code = langs[lang_box.current()][0]
        if code != i18n.lang():
            i18n.set_lang(code)
            save_lang(code)
            keep['tab'] = nb.index('current')
            root.after_idle(lambda: build_window(root, keep))
    lang_box.bind('<<ComboboxSelected>>', on_lang)
    nb.select(keep['tab'])


# ---------------------------------------------------------------- 명령줄
def cli(argv) -> int:
    def log(s, replace=False):
        print(s, flush=True)
    if sys.version_info < (3, 10):
        log(T('Python 3.10 이상이 필요합니다.'))
        return 1
    if argv[0] == '--firmware':
        rest, test = list(argv[1:]), None
        for flag in ('--test', '--preview'):          # --preview는 예전 이름(가장 새 시험판)
            if flag in rest:
                i = rest.index(flag)
                nxt = rest[i + 1] if i + 1 < len(rest) else ''
                named = flag == '--test' and nxt and not nxt.startswith('--') and not Path(nxt).is_file()
                test = nxt if named else True
                del rest[i:i + (2 if named else 1)]
        files = [a for a in rest if not a.startswith('--')]
        stock = Path(files[0]) if files else find_stock()
        return 0 if build_firmware(stock, log, test) else 1
    if argv[0] == '--recipes':
        return 0 if convert_recipes(collect_np3(argv[1:]), log) else 1
    log(T('사용법:\n  olymging.py [--lang ko|en]                              창 열기\n  olymging.py --firmware [공식.BIN] [--test [버전]]       펌웨어 만들기 (--test: 시험판)\n  olymging.py --recipes 파일 또는 폴더 ...                레시피 변환'))
    return 1


if __name__ == '__main__':
    args = sys.argv[1:]
    code = saved_lang() or 'en'    # 기본은 영어. 창 오른쪽 위에서 바꾸면 기억함
    if '--lang' in args:
        i = args.index('--lang')
        code = args[i + 1] if i + 1 < len(args) else ''
        del args[i:i + 2]
    i18n.set_lang(code)
    if args:
        sys.exit(cli(args))
    gui()
