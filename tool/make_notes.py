#!/usr/bin/env python3
"""릴리스 기록(RELEASES.md, RELEASES_EN.md)과 최신 릴리스 본문을 만듭니다 (개발자용).

  python tool/make_notes.py            RELEASES.md, RELEASES_EN.md를 다시 씀
  python tool/make_notes.py --check    두 파일이 최신인지, 맨 위 버전이 releases.json과 맞는지 확인
  python tool/make_notes.py --version  지금 버전
  python tool/make_notes.py --body [버전]  릴리스 본문 (버전을 안 주면 최신)

공지는 한국어판과 영어판을 따로 두고 서로 링크합니다(docs/MAINTAINING.md). 릴리스 본문은 한국어이고 맨 위에서
영어판(RELEASES_EN.md의 그 버전)으로 링크합니다. --check는 이 짝이 맞는지도 봅니다.

자료: tool/versions.json(버전 기록), tool/releases.json(지금 빌드).
"""
import json
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parent
ROOT = TOOL.parent
REPO = 'https://github.com/gguram/Olymging_Recipe'
ORDER = ['em1mk2', 'em5mk2', 'em10mk2', 'em5mk3', 'em1mk1', 'em5mk1']
MARK = {'ok': '✅', 'test': '🧪'}
TXT = {
    'ko': dict(
        file='RELEASES.md', other='[English](RELEASES_EN.md)', me='**한국어**', title='릴리스 기록',
        intro='받을 것은 항상 [최신 릴리스]({repo}/releases/latest)의 `Olymging_Recipe_버전.zip` 하나입니다. 모든 기종이 들어 있고, 도구 창 제목에 같은 버전이 보입니다.',
        table='버전별 지원 현황', legend='칸의 글자는 그 버전에 든 펌웨어 빌드입니다. ✅ 실제 카메라에서 확인 · 🧪 시험 지원(실제 카메라 확인 전이거나 일부만 확인) · – 없음',
        ver='버전', date='날짜', latest='최신', pick='{p} 선택 가능', changes='바뀐 점', note='릴리스 노트',
        now='지원 현황', cam='기종', fw='순정 펌웨어', build='빌드', state='상태', ok='정식 지원, 실제 카메라에서 확인', test='시험 지원',
        get='아래 **{zip}** 하나만 받으면 됩니다. 모든 기종이 들어 있습니다. 설치 방법은 [README]({repo}#readme), 지난 버전은 [릴리스 기록]({repo}/blob/main/RELEASES.md)에 있습니다.'),
    'en': dict(
        file='RELEASES_EN.md', other='[한국어](RELEASES.md)', me='**English**', title='Release history',
        intro='Always download one file: `Olymging_Recipe_<version>.zip` from the [latest release]({repo}/releases/latest). It covers every camera, and the tool window title shows the same version.',
        table='Support by version', legend='Each cell is the firmware build in that version. ✅ confirmed on a real camera · 🧪 test support (not yet, or only partly, confirmed on a real camera) · – not included',
        ver='Version', date='Date', latest='latest', pick='{p} optional', changes='Changes', note='release note',
        now='Support', cam='Camera', fw='Stock firmware', build='Build', state='Status', ok='Supported, confirmed on a real camera', test='Test support',
        get='Download only **{zip}** below. It covers every camera. See the [README]({repo}/blob/main/README_EN.md) to install and the [release history]({repo}/blob/main/RELEASES_EN.md) for older versions.'),
}


def load():
    vers = json.loads((TOOL / 'versions.json').read_text(encoding='utf-8'))['versions']
    cams = json.loads((TOOL / 'releases.json').read_text(encoding='utf-8'))
    cams = {k: v for k, v in cams.items() if isinstance(v, dict) and v.get('enabled')}
    return vers, cams


def mismatch(vers, cams):
    """맨 위 버전의 빌드가 releases.json과 다르면 그 내용을 돌려줌."""
    top, out = vers[0]['builds'], []
    for k in sorted(set(top) | set(cams)):
        want = None
        if k in cams:
            c = cams[k]
            want = {'label': c['label'], 'status': 'test' if c.get('untested') else 'ok'}
            if c.get('tests'):
                want['preview'] = ', '.join(t['label'] for t in c['tests'])
        if top.get(k) != want:
            out.append(f'{k}: versions.json {top.get(k)} / releases.json {want}')
    return out


def cell(b, t):
    if not b:
        return '–'
    s = f"{b['label']} {MARK[b['status']]}"
    return s + (f" ({t['pick'].format(p=b['preview'])})" if b.get('preview') else '')


def note_url(lang, v):
    """릴리스 노트 링크. 영어판에서 옛 릴리스는 영어 노트 문서로."""
    en = ROOT / 'docs' / 'en' / 'notes' / f"{v['tag']}.md"
    return f"docs/en/notes/{v['tag']}.md" if lang == 'en' and en.exists() else f"{REPO}/releases/tag/{v['tag']}"


def history(lang, vers, cams):
    t = TXT[lang]
    L = [f"# {t['title']}", '', f"{t['me']} | {t['other']}" if lang == 'ko' else f"{t['other']} | {t['me']}", '',
         t['intro'].format(repo=REPO), '', f"## {t['table']}", '',
         '| ' + ' | '.join([t['ver'], t['date']] + [cams[k]['name'] for k in ORDER]) + ' |',
         '|---|---|' + ':-:|' * len(ORDER)]
    for i, v in enumerate(vers):
        name = f"[{v['version']}]({REPO}/releases/tag/{v['tag']})" + (f" ({t['latest']})" if i == 0 else '')
        L.append('| ' + ' | '.join([name, v['date']] + [cell(v['builds'].get(k), t) for k in ORDER]) + ' |')
    L += ['', t['legend'], '', f"## {t['changes']}"]
    for v in vers:
        L += ['', f"### {v['version']} ({v['date']})"] + [f'- {x}' for x in v[lang]] + [f"- [{t['note']}]({note_url(lang, v)})"]
    return '\n'.join(L) + '\n'


def anchor(v):
    """RELEASES 문서에서 그 버전 제목의 GitHub 앵커."""
    return ''.join(c for c in f"{v['version']} ({v['date']})".lower() if c.isalnum() or c in ' -_').replace(' ', '-')


def body(vers, cams, version=None):
    """릴리스 본문. 한국어 한 가지이고, 맨 위에서 영어판으로 링크."""
    v = next((x for x in vers if x['version'] == version), None) if version else vers[0]
    if not v:
        sys.exit(f'versions.json에 없는 버전: {version}')
    z = f"Olymging_Recipe_{v['version']}.zip"
    t = TXT['ko']
    L = [f"**한국어** | [English]({REPO}/blob/main/RELEASES_EN.md#{anchor(v)})", '',
         t['get'].format(zip=z, repo=REPO), '', f"### {t['now']}", '',
         f"| {t['cam']} | {t['fw']} | {t['build']} | {t['state']} |", '|---|:-:|:-:|---|']
    for k in ORDER:
        b = v['builds'].get(k)
        if b:
            lab = b['label'] + (f" ({t['pick'].format(p=b['preview'])})" if b.get('preview') else '')
            L.append(f"| {cams[k]['name']} | {cams[k]['firmware']} | {lab} | {MARK[b['status']]} {t[b['status']]} |")
    L += ['', f"### {t['changes']}"] + [f'- {x}' for x in v['ko']] + ['']
    return '\n'.join(L)


def pairs():
    """한국어 문서와 영어 문서의 짝 (한국어 경로, 영어 경로)."""
    out = [(p, p.with_name(p.stem + '_EN.md')) for p in (ROOT / 'README.md', ROOT / 'RELEASES.md', ROOT / 'recipes' / 'README.md')]
    out += [(p, ROOT / 'docs' / 'en' / p.name) for p in sorted((ROOT / 'docs').glob('*.md'))]
    out += [(ROOT / 'docs' / p.name, p) for p in sorted((ROOT / 'docs' / 'en').glob('*.md'))]
    return sorted(set(out))


def unpaired(vers):
    """한영 짝이 안 맞는 곳. 문서마다 다른 언어판이 있고, 첫머리에서 서로 링크해야 함."""
    out = []
    for ko, en in pairs():
        for me, other in ((ko, en), (en, ko)):
            if not me.exists():
                out.append(f'{me.relative_to(ROOT).as_posix()}: 없음 ({other.relative_to(ROOT).as_posix()}의 다른 언어판)')
            elif f']({other.name})' not in ''.join(me.read_text(encoding='utf-8').splitlines(True)[:8]).replace('en/', '').replace('../', ''):
                out.append(f'{me.relative_to(ROOT).as_posix()}: 첫머리에 {other.name} 링크가 없음')
    for v in vers:
        if not v.get('ko') or not v.get('en') or len(v['ko']) != len(v['en']):
            out.append(f"versions.json {v['version']}: ko와 en 항목 수가 다름")
    return out


def main(a):
    vers, cams = load()
    if '--version' in a:
        print(vers[0]['version'])
        return
    bad = mismatch(vers, cams)
    if bad:
        sys.exit('tool/versions.json 맨 위 버전이 tool/releases.json과 다릅니다. 새 버전을 더하세요.\n' + '\n'.join(bad))
    if '--body' in a:
        i = a.index('--body')
        sys.stdout.buffer.write(body(vers, cams, a[i + 1] if len(a) > i + 1 else None).encode('utf-8'))
        return
    if '--check' in a and unpaired(vers):
        sys.exit('한국어판과 영어판의 짝이 맞지 않습니다 (docs/MAINTAINING.md):\n' + '\n'.join(unpaired(vers)))
    stale = []
    for lang in ('ko', 'en'):
        p, s = ROOT / TXT[lang]['file'], history(lang, vers, cams)
        if '--check' in a:
            if not p.exists() or p.read_text(encoding='utf-8') != s:
                stale.append(p.name)
        else:
            p.write_text(s, encoding='utf-8', newline='\n')
    if stale:
        sys.exit('다시 만들어야 합니다 (python tool/make_notes.py): ' + ', '.join(stale))


if __name__ == '__main__':
    main(sys.argv[1:])
