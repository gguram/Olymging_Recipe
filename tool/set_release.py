#!/usr/bin/env python3
"""기종의 빌드를 바꿉니다 (개발자용).

  python set_release.py em1mk2 <릴리스 폴더> --version 1.3.0 [--verify 공식.BIN]                          확인 완료 판으로 교체
  python set_release.py em1mk1 <릴리스 폴더> --version 1.1.0-beta.4 --test [--note "달라진 점 한 줄"]     기본판은 두고 시험판으로 추가

--version: 사용자에게 보이는 펌웨어 버전(필수, docs/VERSIONING.md). 기종마다 따로 세는 X.Y.Z이고, 실제 카메라에서 확인하지 않은 판은
        X.Y.Z-beta.N입니다. N은 기종마다 하나로 이어서 세므로 그 기종에서 쓴 가장 큰 N보다 커야 합니다. 형식이 틀리면 아무것도 바꾸지 않습니다.
        릴리스 폴더 이름(작업 이름)은 내부 기록일 뿐 사용자에게 보이지 않습니다.

--test: 실제 카메라에서 확인하지 않은 새 판을 도구의 "시험판"에 더합니다(releases.json의 tests). 같은 이름이 있으면 바꿉니다.
        note는 도구에 보이는 한 줄이고, 영어는 tool/lang/en.json에 같은 문장을 키로 넣습니다.
        실기 확인이 끝나 기본판으로 올릴 때는 --test 없이 다시 돌리면 tests에서 빠집니다.

가져오는 것: edits.json, SHA256SUMS(펌웨어 해시 줄만), card/ (E-M1 II 기본 목록). 펌웨어 .BIN은 절대 복사하지 않습니다.
빌드를 바꾼 뒤에는 tool/versions.json 맨 위에 새 버전을 더하고 python tool/make_notes.py 를 돌리세요.
이전 빌드 폴더는 지우고 releases.json의 release/label을 바꿉니다. --verify를 주면 그 공식 파일로 만들어 해시를 확인합니다.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parent


def main(a):
    cam, src = a[0], Path(a[1])
    stock = a[a.index('--verify') + 1] if '--verify' in a else None
    cfg_path = TOOL / 'releases.json'
    cfg = json.loads(cfg_path.read_text(encoding='utf-8'))
    if cam not in cfg:
        sys.exit(f'모르는 기종: {cam}')
    as_test = '--test' in a
    flag = next((f for f in ('--version', '--label') if f in a), None)
    if not flag:
        sys.exit('--version X.Y.Z (시험판은 X.Y.Z-beta.N)을 주세요. docs/VERSIONING.md')
    label = a[a.index(flag) + 1]
    m = re.fullmatch(r'\d+\.\d+\.\d+(?:-beta\.([1-9]\d*))?', label)
    if not m:
        sys.exit(f'버전 형식이 아닙니다: {label} (X.Y.Z 또는 X.Y.Z-beta.N)')
    beta = as_test or bool(cfg[cam].get('untested'))
    if bool(m.group(1)) != beta:
        sys.exit(f'{label}: ' + ('실제 카메라에서 확인하지 않은 판은 -beta.N이 붙어야 합니다.' if beta else
                                 '확인 완료 판에는 -beta가 붙지 않습니다. 확인 전이면 --test로 더하세요.'))
    if m.group(1):
        hist = json.loads((TOOL / 'versions.json').read_text(encoding='utf-8'))['versions']
        used = [b.get(k, '') for v in hist for b in [v['builds'].get(cam, {})] for k in ('label', 'preview')]
        used += [cfg[cam]['label']] + [t['label'] for t in cfg[cam].get('tests', []) if t['release'] != src.name]
        top = max([int(n) for s in used for n in re.findall(r'-beta\.(\d+)', s)] or [0])
        if int(m.group(1)) <= top:
            sys.exit(f'{label}: 이 기종은 beta.{top}까지 썼습니다. N은 {top + 1} 이상이어야 합니다.')
    spec = json.loads((src / 'edits.json').read_text(encoding='utf-8'))
    if spec.get('stock_sha256') != cfg[cam]['stock_sha256']:
        sys.exit('edits.json의 공식 파일 해시가 releases.json과 다릅니다.')
    keep = (cfg[cam]['card_name'], 'restore-stock.pkg.bin', 'card/') if cfg[cam]['builder'] == 'caduceus' else ('DCOLYMP/', 'restore/')
    sums = [ln for ln in (src / 'SHA256SUMS').read_text().splitlines()
            if ln.strip() and ln.split(maxsplit=1)[1].lstrip('*').startswith(keep)]
    rel = TOOL / 'releases' / cam
    dst = rel / src.name
    if dst.resolve() == src.resolve():
        sys.exit('릴리스 폴더는 tool/releases 밖의 원본을 주세요.')
    note = a[a.index('--note') + 1] if '--note' in a else ''
    old = rel / cfg[cam]['release']
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    shutil.copy2(src / 'edits.json', dst / 'edits.json')
    (dst / 'SHA256SUMS').write_text('\n'.join(sums) + '\n', newline='\n')
    if (src / 'card').is_dir():
        for f in (src / 'card').rglob('*'):
            if f.is_file() and f.suffix.upper() != '.OMR':
                (dst / f.relative_to(src)).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dst / f.relative_to(src))
    tests = [t for t in cfg[cam].get('tests', []) if t['release'] != src.name and t['label'] != label]
    if as_test:
        tests.append({'label': label, 'release': src.name, **({'note': note} if note else {})})
    else:                                                           # 기본판 교체. 시험판이 기본판이 되면 tests에서 빠짐
        if old.exists() and old != dst:
            shutil.rmtree(old)
        cfg[cam]['release'], cfg[cam]['label'] = src.name, label
    cfg[cam].pop('tests', None)
    if tests:
        cfg[cam]['tests'] = tests
    cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(f'{cam}: {src.name} ({label})')
    if stock:
        r = subprocess.run([sys.executable, str(TOOL / 'olymging.py'), '--firmware', stock] + (['--test', label] if as_test else []))
        print('검증 통과' if r.returncode == 0 else '검증 실패')
        return r.returncode
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
