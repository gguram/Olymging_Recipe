#!/usr/bin/env python3
"""Olymging Recipe 변환 도구 (OM-D E-M1 Mark II, 펌웨어 3.7)

하나의 도구로 두 가지를 합니다.
  1. 펌웨어: 공식 펌웨어 파일(OLY_E_125_3700_0000_0000.BIN)에 Olymging Recipe 기능을 더한 업데이트 파일을 만듭니다.
  2. 레시피: 니콘 픽처 컨트롤 레시피(.NP3)를 카메라용 레시피(.OMR)로 바꿉니다(색감 자동 변환).

  python olymging.py                       메뉴에서 고르기 (input 폴더의 파일 사용)
  python olymging.py 파일/폴더 ...         .BIN이 있으면 펌웨어, .NP3가 있으면 레시피를 만듦
  python olymging.py --recipes 파일 ...    레시피만 변환

결과는 output/<날짜-시간>/ 에 SD 카드에 그대로 복사할 수 있는 모양으로 생깁니다.
올림푸스/OM 펌웨어는 이 도구에 들어 있지 않습니다. 카메라와는 통신하지 않습니다.
"""
import shutil
import subprocess
import sys
import time
from pathlib import Path

TOOL = Path(__file__).resolve().parent
ROOT = TOOL.parent
INPUT = ROOT / 'input'
RELEASE = 'np3-g37'
VERSION = '1.0 (g37)'
STOCK_NAME = 'OLY_E_125_3700_0000_0000.BIN'


def say(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------- 펌웨어
def build_firmware(out: Path, stock) -> bool:
    say('\n[펌웨어] 공식 펌웨어에 기능을 더합니다.')
    cmd = [sys.executable, str(TOOL / 'caduceus.py'), 'build', '--camera', 'em1mk2',
           '--release', RELEASE, '--out', str(out)]
    if stock:
        say(f'  공식 펌웨어 파일: {stock}')
        cmd += ['--stock', str(stock)]
    else:
        say('  공식 파일이 없어 OM Digital Solutions 서버에서 공식 3.7 파일을 직접 받습니다.')
    if subprocess.run(cmd).returncode != 0:
        say('\n  펌웨어를 만들지 못했습니다. 아무 파일도 쓰지 않았습니다.')
        say(f'  공식 파일({STOCK_NAME}, 93,050,944바이트)이 맞는지 확인해 주세요.')
        return False
    if subprocess.run([sys.executable, str(TOOL / 'caduceus.py'), 'verify', str(out)]).returncode != 0:
        say('\n  검사에 실패했습니다. 이 파일은 카메라에 넣지 마세요.')
        return False
    for f in ('SHA256SUMS', 'RELEASE', 'CAMERA'):        # 검사가 끝난 기록은 info 폴더로
        if (out / f).is_file():
            (out / 'info').mkdir(exist_ok=True)
            (out / f).replace(out / 'info' / f)
    return True


# ---------------------------------------------------------------- 레시피
def load_converter():
    try:
        import numpy  # noqa: F401
    except ImportError:
        say('\n[레시피] 색 변환에 numpy가 필요합니다. 설치합니다 (python -m pip install numpy) ...')
        if subprocess.run([sys.executable, '-m', 'pip', 'install', '--user', 'numpy>=2.0']).returncode != 0:
            say('  numpy를 설치하지 못했습니다. 직접 "python -m pip install numpy"를 실행해 주세요.')
            return None
        import site, importlib
        importlib.invalidate_caches()
        p = site.getusersitepackages()
        if p not in sys.path:
            sys.path.append(p)
    sys.path.insert(0, str(TOOL / 'color' / 'np3_studio'))
    import omr                                   # NP3 Studio와 같은 변환식 (그대로 복사, 결과 비트 일치)
    return omr


def convert_recipes(np3s, dest: Path) -> int:
    if not np3s:
        return 0
    omr = load_converter()
    if omr is None:
        return -1
    dest.mkdir(parents=True, exist_ok=True)
    say(f'\n[레시피] NP3 {len(np3s)}개를 카메라용 OMR로 바꿉니다 (한 개에 몇 초씩 걸립니다).')
    used = {p.stem.upper() for p in dest.glob('*.OMR')}
    done = 0
    for i, p in enumerate(np3s, 1):
        try:
            r = omr.from_np3(p.read_bytes(), bridge=True)
            k = omr.file_name(p.stem, used)
            used.add(k)
            (dest / (k + '.OMR')).write_bytes(omr.pack(r))
            say(f'  {i}/{len(np3s)} {p.name} -> {k}.OMR\n    ' + omr.report(r))
            done += 1
        except Exception as e:                   # 한 파일이 잘못돼도 나머지는 계속
            say(f'  {i}/{len(np3s)} {p.name}: 바꾸지 못함 ({e})')
    return done


def bundled_recipes(dest: Path) -> int:
    rec = ROOT / 'recipes'
    n = 0
    if rec.is_dir():
        for p in sorted(rec.iterdir()):
            if p.suffix.upper() == '.OMR':
                dest.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, dest / p.name.upper())
                n += 1
    return n


# ---------------------------------------------------------------- 입력 정리
def collect(paths):
    stock, np3s = None, []
    for a in paths:
        p = Path(a.strip('"'))
        items = sorted(p.rglob('*')) if p.is_dir() else [p]
        for q in items:
            if not q.is_file():
                continue
            s = q.suffix.upper()
            if s == '.BIN' and q.stat().st_size == 93050944:
                stock = q
            elif s == '.NP3':
                np3s.append(q)
    return stock, np3s


def find_stock():
    for d in (INPUT, ROOT, TOOL, Path.home() / 'Downloads'):
        p = d / STOCK_NAME
        if p.is_file():
            return p
    return None


def menu():
    say('무엇을 할까요?')
    say('  1. 펌웨어 + 레시피 (처음 설치할 때)')
    say('  2. 레시피만 변환 (NP3 -> OMR)')
    say('  3. 펌웨어만')
    try:
        c = input('번호를 입력하고 Enter: ').strip()
    except EOFError:
        c = ''
    return {'1': (True, True), '2': (False, True), '3': (True, False)}.get(c)


def main(argv) -> int:
    say(f'Olymging Recipe {VERSION} - OM-D E-M1 Mark II 펌웨어 3.7용\n')
    if sys.version_info < (3, 10):
        say('Python 3.10 이상이 필요합니다.')
        return 1
    recipes_only = '--recipes' in argv
    argv = [a for a in argv if a != '--recipes']

    if argv:
        stock, np3s = collect(argv)
        want_fw, want_rcp = (stock is not None and not recipes_only), bool(np3s)
        if not want_fw and not want_rcp:
            say('공식 펌웨어 파일(.BIN)이나 레시피(.NP3)를 찾지 못했습니다.')
            return 1
    else:
        INPUT.mkdir(exist_ok=True)
        say(f'input 폴더: {INPUT}')
        say('  여기에 바꿀 .NP3 레시피(와 가진 경우 공식 펌웨어 파일)를 넣어 두세요.\n')
        choice = menu()
        if choice is None:
            say('취소했습니다.')
            return 1
        want_fw, want_rcp = choice
        stock, np3s = collect([str(INPUT)])
        stock = stock or find_stock()
        if want_rcp and not np3s:
            say(f'\ninput 폴더에 .NP3 파일이 없습니다. 레시피는 recipes 폴더의 기본 레시피만 넣습니다.')

    out = ROOT / 'output' / time.strftime('%Y%m%d-%H%M%S')
    if want_fw:
        if not build_firmware(out, stock):
            return 1
    em = out / 'EM1MOD'
    n_conv = convert_recipes(np3s, em) if want_rcp else 0
    n_def = bundled_recipes(em) if want_fw or (want_rcp and not argv) else 0
    if n_conv < 0:
        return 1
    if not out.exists():
        say('\n만든 파일이 없습니다.')
        return 1

    say('\n완료했습니다. 결과 폴더:')
    say(f'  {out}')
    if want_fw:
        say('  DCOLYMP\\E1259999.BIN   수정된 펌웨어        -> SD 카드 맨 위로')
    if em.exists():
        say(f'  EM1MOD\\                레시피 {n_conv + n_def}개' + (' + 목록 파일' if want_fw else '') +
            '  -> SD 카드 맨 위로')
    if want_fw:
        say('  restore\\E1259999.BIN   순정 되돌리기용      -> 컴퓨터에 보관 (카드에 넣지 않음)')
    say('\n다음 단계는 README.md를 보세요.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
