#!/usr/bin/env python3
"""Olymging Recipe 변환 도구 (OM-D E-M1 Mark II, 펌웨어 3.7)

창 하나에 탭 두 개:
  [펌웨어]  공식 펌웨어 파일(OLY_E_125_3700_0000_0000.BIN)을 불러와 Olymging Recipe 기능을 더한 업데이트 파일을 만듭니다.
  [레시피]  니콘 픽처 컨트롤 레시피(.NP3)를 불러와 카메라용 레시피(.OMR)로 바꿉니다(색감 자동 변환).

  python olymging.py                                   창 열기
  python olymging.py --firmware [공식.BIN]             펌웨어만 (명령줄)
  python olymging.py --recipes 파일.NP3 폴더 ...       레시피만 (명령줄)

결과는 output/<날짜-시간>/ 에 SD 카드에 그대로 복사할 수 있는 모양으로 생깁니다.
올림푸스/OM 펌웨어는 이 도구에 들어 있지 않습니다. 카메라와는 통신하지 않습니다.
"""
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

TOOL = Path(__file__).resolve().parent
ROOT = TOOL.parent
RELEASE = 'np3-g38'
VERSION = '1.0 (g38)'
STOCK_NAME = 'OLY_E_125_3700_0000_0000.BIN'
STOCK_SIZE = 93050944


def new_out() -> Path:
    return ROOT / 'output' / time.strftime('%Y%m%d-%H%M%S')


# ---------------------------------------------------------------- 펌웨어
def find_stock():
    for d in (ROOT, ROOT / 'input', TOOL, Path.home() / 'Downloads'):
        p = d / STOCK_NAME
        if p.is_file() and p.stat().st_size == STOCK_SIZE:
            return p
    return None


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


def build_firmware(stock, log) -> Path | None:
    out = new_out()
    log(f'Olymging Recipe {VERSION}: 공식 펌웨어에 기능을 더합니다.')
    cmd = [sys.executable, str(TOOL / 'caduceus.py'), 'build', '--camera', 'em1mk2',
           '--release', RELEASE, '--out', str(out)]
    if stock:
        log(f'공식 펌웨어 파일: {stock}')
        cmd += ['--stock', str(stock)]
    else:
        log('공식 파일을 고르지 않아 OM Digital Solutions 서버에서 공식 3.7 파일을 직접 받습니다.')
    if _run(cmd, log) != 0:
        log('\n펌웨어를 만들지 못했습니다. 아무 파일도 쓰지 않았습니다.')
        log(f'공식 파일({STOCK_NAME}, 93,050,944바이트)이 맞는지 확인해 주세요.')
        return None
    if _run([sys.executable, str(TOOL / 'caduceus.py'), 'verify', str(out)], log) != 0:
        log('\n검사에 실패했습니다. 이 파일은 카메라에 넣지 마세요.')
        return None
    (out / 'info').mkdir(exist_ok=True)
    for f in ('SHA256SUMS', 'RELEASE', 'CAMERA'):        # 검사가 끝난 기록은 info 폴더로
        if (out / f).is_file():
            (out / f).replace(out / 'info' / f)
    n = bundled_recipes(out / 'EM1MOD')
    log('\n완료했습니다. 결과 폴더:')
    log(f'  {out}')
    log('  DCOLYMP\\E1259999.BIN   수정된 펌웨어         -> SD 카드 맨 위로')
    log(f'  EM1MOD\\                목록 파일 + 기본 레시피 {n}개 -> SD 카드 맨 위로')
    log('  restore\\E1259999.BIN   순정 되돌리기용       -> 컴퓨터에 보관 (카드에 넣지 않음)')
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
        log('색 변환에 필요한 numpy를 설치합니다 (python -m pip install --user numpy) ...')
        if _run([sys.executable, '-m', 'pip', 'install', '--user', 'numpy>=2.0'], log) != 0:
            log('numpy를 설치하지 못했습니다. 명령 프롬프트에서 "python -m pip install numpy"를 실행해 주세요.')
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


def collect_np3(paths):
    out = []
    for a in paths:
        p = Path(str(a).strip('"'))
        for q in (sorted(p.rglob('*')) if p.is_dir() else [p]):
            if q.is_file() and q.suffix.upper() in ('.NP3', '.NP2', '.NCP') and q not in out:
                out.append(q)
    return out


def convert_recipes(np3s, log) -> Path | None:
    if not np3s:
        log('바꿀 .NP3 파일이 없습니다.')
        return None
    omr = load_converter(log)
    if omr is None:
        return None
    dest = new_out() / 'EM1MOD'
    dest.mkdir(parents=True, exist_ok=True)
    log(f'NP3 {len(np3s)}개를 카메라용 OMR로 바꿉니다 (한 개에 몇 초씩 걸립니다).')
    used, done = set(), 0
    for i, p in enumerate(np3s, 1):
        try:
            r = omr.from_np3(p.read_bytes(), bridge=True)
            k = omr.file_name(p.stem, used)
            used.add(k)
            (dest / (k + '.OMR')).write_bytes(omr.pack(r))
            log(f'{i}/{len(np3s)}  {p.name} -> {k}.OMR\n    ' + omr.report(r))
            done += 1
        except Exception as e:     # 한 파일이 잘못돼도 나머지는 계속
            log(f'{i}/{len(np3s)}  {p.name}: 바꾸지 못함 ({e})')
    log(f'\n완료했습니다. {done}개를 만들었습니다. 결과 폴더:')
    log(f'  {dest}')
    log('  이 EM1MOD 폴더의 .OMR 파일을 SD 카드의 EM1MOD 폴더에 넣고 카메라에서 "카드에서 가져오기"를 하세요.')
    return dest.parent


# ---------------------------------------------------------------- 창
def gui():
    import tkinter as tk
    from tkinter import filedialog, ttk
    from tkinter.scrolledtext import ScrolledText

    root = tk.Tk()
    root.title(f'Olymging Recipe {VERSION} - OM-D E-M1 Mark II')
    root.geometry('760x560')
    root.minsize(620, 460)
    nb = ttk.Notebook(root)
    nb.pack(fill='both', expand=True, padx=10, pady=10)

    def make_log(parent):
        box = ScrolledText(parent, height=14, state='disabled', wrap='word', font=('Consolas', 9))

        def log(s, replace=False):
            def f():
                box.configure(state='normal')
                if replace:
                    box.delete('end-2l', 'end-1l')
                box.insert('end', s + '\n')
                box.see('end')
                box.configure(state='disabled')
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

        def run():
            res = None
            try:
                res = job()
            finally:
                root.after(0, lambda: ([b.configure(state='normal') for b in btns], done(res)))
        threading.Thread(target=run, daemon=True).start()

    # ---- 펌웨어 탭
    fw = ttk.Frame(nb, padding=12)
    nb.add(fw, text='  펌웨어  ')
    ttk.Label(fw, text='공식 펌웨어 3.7 파일을 불러와 기능을 더한 업데이트 파일을 만듭니다.').pack(anchor='w')
    ttk.Label(fw, text='파일이 없으면 비워 두세요. OM Digital Solutions 서버에서 공식 파일을 직접 받습니다.',
              foreground='#666').pack(anchor='w', pady=(2, 8))
    row = ttk.Frame(fw)
    row.pack(fill='x')
    ttk.Label(row, text='공식 펌웨어').pack(side='left')
    st = tk.StringVar(value=str(find_stock() or ''))
    ttk.Entry(row, textvariable=st).pack(side='left', fill='x', expand=True, padx=6)

    def pick_stock():
        p = filedialog.askopenfilename(title='공식 펌웨어 파일 고르기',
                                       filetypes=[('E-M1 II 펌웨어', 'OLY_E_125_*.BIN'), ('BIN', '*.BIN'), ('모든 파일', '*.*')])
        if p:
            st.set(p)
    ttk.Button(row, text='불러오기', command=pick_stock).pack(side='left')
    brow = ttk.Frame(fw)
    brow.pack(fill='x', pady=8)
    fw_go = ttk.Button(brow, text='펌웨어 만들기')
    fw_go.pack(side='left')
    fw_open = ttk.Button(brow, text='결과 폴더 열기', state='disabled')
    fw_open.pack(side='left', padx=6)
    fw_box, fw_log = make_log(fw)
    fw_box.pack(fill='both', expand=True)
    fw_res = {}

    def fw_run():
        s = st.get().strip()
        if s and not Path(s).is_file():
            fw_log(f'파일을 찾을 수 없습니다: {s}')
            return

        def done(res):
            fw_res['out'] = res
            fw_open.configure(state='normal' if res else 'disabled')
        worker([fw_go], lambda: build_firmware(Path(s) if s else None, fw_log), done)
    fw_go.configure(command=fw_run)
    fw_open.configure(command=lambda: open_dir(fw_res.get('out')))

    # ---- 레시피 탭
    rc = ttk.Frame(nb, padding=12)
    nb.add(rc, text='  레시피  ')
    ttk.Label(rc, text='니콘 레시피(.NP3, .NP2, .NCP)를 불러와 카메라용 레시피(.OMR)로 바꿉니다.').pack(anchor='w')
    ttk.Label(rc, text='톤 커브, 채도, 컬러 블렌더, 컬러 그레이딩을 카메라 색 조절값으로 자동 번역합니다.',
              foreground='#666').pack(anchor='w', pady=(2, 8))
    lrow = ttk.Frame(rc)
    lrow.pack(fill='x')
    lb = tk.Listbox(lrow, height=6, selectmode='extended')
    lb.pack(side='left', fill='x', expand=True)
    files = []

    def refresh():
        lb.delete(0, 'end')
        for p in files:
            lb.insert('end', p.name)
        rc_go.configure(text=f'변환하기 ({len(files)}개)')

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
    ttk.Button(side, text='파일 불러오기', command=lambda: add(filedialog.askopenfilenames(
        title='NP3 레시피 고르기', filetypes=[('니콘 레시피', '*.NP3 *.NP2 *.NCP'), ('모든 파일', '*.*')]))).pack(fill='x')
    ttk.Button(side, text='폴더 불러오기', command=lambda: add(
        [d] if (d := filedialog.askdirectory(title='NP3가 든 폴더 고르기')) else [])).pack(fill='x', pady=4)
    ttk.Button(side, text='선택 빼기', command=remove).pack(fill='x')
    crow = ttk.Frame(rc)
    crow.pack(fill='x', pady=8)
    rc_go = ttk.Button(crow, text='변환하기 (0개)')
    rc_go.pack(side='left')
    rc_open = ttk.Button(crow, text='결과 폴더 열기', state='disabled')
    rc_open.pack(side='left', padx=6)
    rc_box, rc_log = make_log(rc)
    rc_box.pack(fill='both', expand=True)
    rc_res = {}

    def rc_run():
        todo = list(files)

        def done(res):
            rc_res['out'] = res
            rc_open.configure(state='normal' if res else 'disabled')
        worker([rc_go], lambda: convert_recipes(todo, rc_log), done)
    rc_go.configure(command=rc_run)
    rc_open.configure(command=lambda: open_dir(rc_res.get('out')))

    foot = ttk.Label(root, text='비공식 도구입니다. 설치와 사용으로 생기는 문제는 사용자 본인 책임입니다 (README.md).',
                     foreground='#a33')
    foot.pack(anchor='w', padx=12, pady=(0, 8))
    root.mainloop()


# ---------------------------------------------------------------- 명령줄
def cli(argv) -> int:
    def log(s, replace=False):
        print(s, flush=True)
    if sys.version_info < (3, 10):
        log('Python 3.10 이상이 필요합니다.')
        return 1
    if argv[0] == '--firmware':
        stock = Path(argv[1]) if len(argv) > 1 else find_stock()
        return 0 if build_firmware(stock, log) else 1
    if argv[0] == '--recipes':
        return 0 if convert_recipes(collect_np3(argv[1:]), log) else 1
    log(__doc__)
    return 1


if __name__ == '__main__':
    if len(sys.argv) > 1:
        sys.exit(cli(sys.argv[1:]))
    gui()
