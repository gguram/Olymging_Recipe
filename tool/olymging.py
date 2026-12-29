#!/usr/bin/env python3
"""Olymging Recipe 변환 도구 (OM-D E-M1 Mark II 3.7, E-M5 Mark II 4.1)

창 하나에 탭 두 개:
  [펌웨어]  공식 펌웨어 파일을 불러오면 기종을 알아내고, 그 기종용 Olymging Recipe 기능을 더한 업데이트 파일을 만듭니다.
  [레시피]  니콘 픽처 컨트롤 레시피(.NP3)와 라이트룸 프리셋(.xmp, .lrtemplate)을 불러와 카메라용 레시피(.OMR)로 바꿉니다(색감 자동 변환, 두 기종 공통).

  python olymging.py                                   창 열기
  python olymging.py --firmware 공식.BIN               펌웨어만 (명령줄, 기종 자동)
  python olymging.py --firmware --camera em5mk2        공식 파일 없이 OM 서버에서 받아 만들기
  python olymging.py --recipes 파일.NP3 폴더 ...       레시피만 (명령줄)
  python olymging.py --lang en                         화면 언어 (ko, en. 창 오른쪽 위에서도 바꿈)

언어 파일: tool/lang/*.json (이 도구), tool/color/np3_studio/lang/*.json (변환기). 파일을 더하면 언어가 늘어남.
기종별 빌드는 tool/releases.json 에서 정합니다(빌드 교체: tool/set_release.py).
결과는 output/<날짜-시간>/ 에 SD 카드에 그대로 복사할 수 있는 모양으로 생깁니다.
올림푸스/OM 펌웨어는 이 도구에 들어 있지 않습니다. 카메라와는 통신하지 않습니다.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

TOOL = Path(__file__).resolve().parent
ROOT = TOOL.parent
sys.path.insert(0, str(TOOL / 'color' / 'np3_studio'))
import i18n                        # noqa: E402  (NP3 Studio와 같은 파일)
from i18n import T, TM             # noqa: E402
i18n.add_dir(str(TOOL / 'lang'))
SETTINGS = ROOT / 'settings.json'
APP = 'Olymging Recipe 1.1'
CATALOG = 'https://fw01.om-digitalsolutions.net/ww_inform/fcache.do'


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
        return ''                  # 고른 적 없음 -> 컴퓨터 언어


def save_lang(code):
    try:
        SETTINGS.write_text(json.dumps({'lang': code}), encoding='utf-8')
    except OSError:
        pass                       # 저장이 안 돼도 이번 실행에는 적용됨


# ---------------------------------------------------------------- 펌웨어
UNTESTED = '주의: {name} 지원은 시험 단계입니다. 이 판은 아직 실제 카메라에서 확인하지 않았으니, 설치 후 문제가 생기면 restore 폴더의 순정 파일로 되돌리세요.'
NEVER_RUN = '주의: {name}용은 실제 카메라에서 한 번도 실행한 적이 없는 시험판입니다. 설치 후 카메라가 켜지지 않을 수도 있습니다. 그 위험을 받아들일 수 있을 때만 설치하세요.'


def caution(cam):
    """시험 지원 기종의 주의 문구. never_run이면 실제 카메라에서 돌려 본 적이 없는 판."""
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


def find_stock():
    for k, v in cameras().items():
        for d in (ROOT, ROOT / 'input', TOOL, Path.home() / 'Downloads'):
            p = d / v['stock_name']
            if p.is_file() and p.stat().st_size == v['stock_size']:
                return p
    return None


def fetch_stock(cam, log) -> bytes:
    """OM Digital Solutions 서버에서 공식 파일 받기 (OM 업데이터와 같은 요청)."""
    t = time.strftime('%Y%m%d%H%M%S', time.gmtime())
    hc, fv = cam['catalog']
    req = (f"<?xml version='1.0' encoding='utf-8'?><firmware_demand><revision>0001</revision>"
           f"<mac_address>00-00-00-00-00-00</mac_address><time>{t}</time><language>ENU</language>"
           f"<application>FWUT</application><type>0000</type><version>00005000</version><os>WIN</os>"
           f"<country_code>0001</country_code><hardwares><firmup_mode>0</firmup_mode><hardware_info>"
           f"<hard_code>{hc}</hard_code><firmware_version>{fv}</firmware_version>"
           f"<serial_no>000000000</serial_no></hardware_info></hardwares></firmware_demand>")
    hdrs = {'User-Agent': 'Olympus', 'Content-Type': 'text/xml; Charset=UTF-8'}
    with urllib.request.urlopen(urllib.request.Request(CATALOG, req.encode(), hdrs), timeout=60) as r:
        info = ET.fromstring(r.read()).find('.//firmware_info')
    if info is None or info.findtext('file_name') != cam['stock_name']:
        raise RuntimeError(T('OM 서버가 {name} {fw} 파일을 주지 않았습니다. 공식 파일을 직접 불러와 주세요.', name=cam['name'], fw=cam['firmware']))
    url = info.findtext('url')
    log(T('  {file} 받는 중 ({host})', file=cam['stock_name'], host=url.split('/')[2]))
    buf = bytearray()
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Olympus'}), timeout=120) as r:
        while chunk := r.read(1 << 20):
            buf += chunk
            log(f'  {len(buf) >> 20} / {cam["stock_size"] >> 20} MiB', replace=len(buf) > (1 << 20))
    return bytes(buf)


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
        data = Path(stock).read_bytes() if stock else fetch_stock(cam, log)
        em5_build.build(TOOL / 'releases' / cam['id'] / cam['release'], data, out, log=lambda s: log('  ' + s))
        return True
    except (em5_build.Refuse, OSError, RuntimeError, ET.ParseError) as e:
        log('  ' + str(e))
        return False


def build_firmware(stock, log, cam_id=None) -> Path | None:
    cams = cameras()
    if stock:
        cam_id, cam = detect(Path(stock))
        if not cam:
            log(T('공식 펌웨어 파일이 아닙니다: {path}', path=stock))
            log(T('지원 파일: ') + ', '.join(f'{c["name"]} {c["firmware"]} ({c["stock_name"]})' for c in listed(cams).values()))
            return None
    else:
        cam = cams.get(cam_id)
        if not cam:
            log(T('기종을 골라 주세요.'))
            return None
    out = new_out()
    log(T('{app}: {name} {fw} 공식 펌웨어에 기능을 더합니다 (빌드 {build}).', app=APP, name=cam['name'], fw=cam['firmware'], build=cam['label']))
    if cam.get('untested'):
        log(caution(cam))
    log(T('공식 펌웨어 파일: {path}', path=stock) if stock else
        T('공식 파일을 고르지 않아 OM Digital Solutions 서버에서 공식 {fw} 파일을 직접 받습니다.', fw=cam['firmware']))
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
    (out / 'info' / 'BUILD').write_text(f'{cam["name"]} {cam["firmware"]} {cam["label"]}\n', encoding='utf-8')
    n = bundled_recipes(out / 'EM1MOD')
    card = cam['card_name']
    log(T('\n완료했습니다. 결과 폴더:'))
    log(f'  {out}')
    log(T('  {path}   수정된 펌웨어         -> SD 카드 맨 위로', path=f'DCOLYMP\\{card}'))
    log(T('  {path}                기본 레시피 {n}개 -> SD 카드 맨 위로', path='EM1MOD\\', n=n))
    log(T('  {path}   순정 되돌리기용       -> 컴퓨터에 보관 (카드에 넣지 않음)', path=f'restore\\{card}'))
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
    root.title(f'{APP} - ' + ', '.join(c['name'] for c in listed(cameras()).values()))
    root.geometry('760x560')
    root.minsize(620, 460)
    keep = dict(stock=str(find_stock() or ''), cam=next(iter(cameras())), files=[], fw={}, rc={}, logs={}, tab=0)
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
    ttk.Label(fw, text=T('지원: ') + ', '.join(f'{c["name"]} {c["firmware"]}' for c in listed(cams).values()),
              foreground='#666').pack(anchor='w', pady=(2, 8))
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
    ttk.Label(fw, textvariable=info).pack(anchor='w', pady=(6, 0))
    # 파일이 없을 때: 기종을 골라 OM 서버에서 받기
    dl = ttk.Frame(fw)
    cam_sel = tk.StringVar(value=keep['cam'])
    cam_sel.trace_add('write', lambda *_: keep.update(cam=cam_sel.get()))
    ttk.Label(dl, text=T('파일 없이 서버에서 받기:')).pack(side='left')
    for k, c in listed(cams).items():
        ttk.Radiobutton(dl, text=f'{c["name"]} {c["firmware"]}', value=k, variable=cam_sel).pack(side='left', padx=4)

    def on_path(*_):
        s = st.get().strip()
        keep['stock'] = s
        if not s:
            info.set('')
            dl.pack(anchor='w', pady=(6, 0), before=brow)
            return
        dl.pack_forget()
        p = Path(s)
        if not p.is_file():
            info.set(T('파일을 찾을 수 없습니다.'))
            return
        k, c = detect(p)
        info.set((T('감지된 기종: {name} {fw}  (빌드 {build})', name=c['name'], fw=c['firmware'], build=c['label']) +
                  ('\n' + caution(c) if c.get('untested') else '')) if c else
                 T('지원하는 공식 펌웨어 파일이 아닙니다.'))
    st.trace_add('write', on_path)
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
        cid = cam_sel.get()
        worker([fw_go], lambda: build_firmware(Path(s) if s else None, fw_log, cid), done)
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
        cam = argv[argv.index('--camera') + 1] if '--camera' in argv else None
        files = [a for a in argv[1:] if not a.startswith('--') and a != cam]
        stock = Path(files[0]) if files else (None if cam else find_stock())
        return 0 if build_firmware(stock, log, cam) else 1
    if argv[0] == '--recipes':
        return 0 if convert_recipes(collect_np3(argv[1:]), log) else 1
    log(T('사용법:\n  olymging.py [--lang ko|en]                              창 열기\n  olymging.py --firmware [공식.BIN] [--camera em1mk2|em5mk2]   펌웨어 만들기\n  olymging.py --recipes 파일 또는 폴더 ...                레시피 변환'))
    return 1


if __name__ == '__main__':
    args = sys.argv[1:]
    code = saved_lang()
    if '--lang' in args:
        i = args.index('--lang')
        code = args[i + 1] if i + 1 < len(args) else ''
        del args[i:i + 2]
    i18n.set_lang(code)
    if args:
        sys.exit(cli(args))
    gui()
