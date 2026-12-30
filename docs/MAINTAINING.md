# 저장소 관리 규칙

**한국어** | [English](en/MAINTAINING.md)

이 저장소에 판이나 문서를 더하는 사람을 위한 규칙입니다.

## 공지는 한국어판과 영어판을 따로

README, 기종별 문서, 릴리스 노트, 릴리스 기록 같은 모든 공지는 한국어와 영어로 냅니다. 한 문서에 두 언어를 섞지 않고, 언어마다 문서를 따로 두고 첫머리에서 서로 링크합니다.

| 한국어 | 영어 |
|---|---|
| `README.md` | `README_EN.md` |
| `RELEASES.md` | `RELEASES_EN.md` |
| `docs/<문서>.md` | `docs/en/<문서>.md` |
| `recipes/README.md` | `recipes/README_EN.md` |
| 릴리스 페이지 본문 | `RELEASES_EN.md`의 그 버전 (옛 릴리스는 `docs/en/notes/<태그>.md`) |

- 문서 첫머리의 언어 줄: 한국어판은 `**한국어** | [English](영어판)`, 영어판은 `[한국어](한국어판) | **English**`.
- 화면 그림도 언어별로: `docs/img/`와 `docs/img/en/`.
- 릴리스 페이지 본문은 한 곳뿐이라 한국어로 쓰고 맨 위에서 영어판으로 링크합니다. `tool/make_notes.py`가 만듭니다.
- 도구 화면의 글은 한국어로 쓰고 영어를 `tool/lang/en.json`에 넣습니다.
- `python tool/make_notes.py --check`가 짝과 링크를 검사하고, 맞지 않으면 릴리스가 만들어지지 않습니다.

## 버전 번호

사용자에게 보이는 펌웨어 판은 모두 "기종 X.Y.Z"로 부릅니다(예: E-M1 Mark II 1.2.0). 규칙과 지금까지의 번호는 [버전 규칙](VERSIONING.md)에 있습니다.

- 기종마다 따로 셉니다. 실제 카메라에서 확인하지 않은 판은 `X.Y.Z-beta.N`이고, N은 기종마다 하나로 이어서 셉니다.
- hs3, t4 같은 작업 이름은 릴리스 폴더 이름에만 남기고 문서, 도구 화면, 릴리스 노트에는 쓰지 않습니다.
- 변환 도구의 버전은 "도구 1.5.0"(영어 "Tool 1.5.0")으로 적어 펌웨어 버전과 구분합니다.
- 새 번호를 쓰면 `docs/VERSIONING.md`와 `docs/en/VERSIONING.md`의 표에 한 줄을 더합니다.
- 이미 낸 릴리스의 태그, 파일, 해시는 바꾸지 않습니다.
- `tool/set_release.py`와 `python tool/make_notes.py --check`가 번호 형식을 검사합니다.

## 판을 더하거나 바꿀 때

1. `python tool/set_release.py <기종> <릴리스 폴더> --version <펌웨어 버전>` (실제 카메라에서 확인하지 않은 판은 `-beta.N`을 붙인 번호와 `--test --note "달라진 점"`). 펌웨어 BIN은 올리지 않습니다.
2. `tool/versions.json` 맨 위에 새 도구 버전을 더하고 `ko`와 `en`에 같은 내용을 같은 줄 수로 적습니다.
3. 그 기종 문서(`docs/`, `docs/en/`)와 README 두 개의 표를 고칩니다. 실제 카메라에서 확인하지 않은 것은 그렇게 적습니다.
4. `python tool/make_notes.py`를 돌리고 함께 커밋합니다.
