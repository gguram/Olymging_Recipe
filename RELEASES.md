# 릴리스 기록

**한국어** | [English](RELEASES_EN.md)

받을 것은 항상 [최신 릴리스](https://github.com/gguram/Olymging_Recipe/releases/latest)의 `Olymging_Recipe_버전.zip` 하나입니다. 모든 기종이 들어 있고, 도구 창 제목에 같은 버전이 보입니다.

## 버전별 지원 현황

| 버전 | 날짜 | E-M1 Mark II | E-M5 Mark II | E-M10 Mark II | E-M5 Mark III | E-M1 Mark I | E-M5 Mark I |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|
| [1.4.1](https://github.com/gguram/Olymging_Recipe/releases/tag/v1.4.1) (최신) | 2026-12-30 | hs3 ✅ | v9g ✅ | v1g 🧪 (v3 선택 가능) | t5 🧪 | t2 🧪 (t4 선택 가능) | t1 🧪 |
| [1.4](https://github.com/gguram/Olymging_Recipe/releases/tag/v1.4) | 2026-12-30 | hs3 ✅ | v9g ✅ | v1g 🧪 (v3 선택 가능) | t5 🧪 | t2 🧪 (t3 선택 가능) | t1 🧪 |
| [1.3](https://github.com/gguram/Olymging_Recipe/releases/tag/v1.3) | 2026-12-30 | hs3 ✅ | v9g ✅ | v1g 🧪 (v3 선택 가능) | t5 🧪 | t2 🧪 | t1 🧪 |
| [hs3](https://github.com/gguram/Olymging_Recipe/releases/tag/hs3) | 2026-12-28 | hs3 ✅ | v9g ✅ | v1g 🧪 | – | – | – |
| [hv12](https://github.com/gguram/Olymging_Recipe/releases/tag/hv12) | 2026-12-25 | hv12 ✅ | v9g ✅ | v1g 🧪 | – | – | – |
| [hv6](https://github.com/gguram/Olymging_Recipe/releases/tag/hv6) | 2026-12-25 | hv6 ✅ | v9g ✅ | v1g 🧪 | – | – | – |
| [g62-v9g](https://github.com/gguram/Olymging_Recipe/releases/tag/g62-v9g) | 2026-12-24 | g62 ✅ | v9g ✅ | – | – | – | – |

칸의 글자는 그 버전에 든 펌웨어 빌드입니다. ✅ 실제 카메라에서 확인 · 🧪 시험 지원(실제 카메라 확인 전이거나 일부만 확인) · – 없음

## 바뀐 점

### 1.4.1 (2026-12-30)
- E-M1 Mark I: 미드톤 시험판을 t3에서 t4로 바꿨습니다. 미드톤 화면의 이름표와 곡선을 순정 화면의 글자, 색, 굵기에 맞췄습니다. 에뮬레이터에서만 확인했고 실제 카메라에서는 한 번도 실행하지 않았습니다.
- README를 요약과 기종별 문서로 나눴습니다.
- 다른 판은 그대로입니다.
- [릴리스 노트](https://github.com/gguram/Olymging_Recipe/releases/tag/v1.4.1)

### 1.4 (2026-12-30)
- 도구에서 만들 판을 확인 완료(실제 카메라에서 확인한 판)와 시험판(확인하지 않은 판)으로 나눠 고릅니다. 시험 지원 기종은 시험판만 있습니다.
- E-M1 Mark I: 시험판 t3 추가. 하이라이트·섀도 계조 창에서 INFO를 누르면 미드톤(-7~+7)을 조절합니다. 에뮬레이터에서만 확인했고 실제 카메라에서는 한 번도 실행하지 않았습니다.
- 도구 화면은 영어로 열립니다. 창 오른쪽 위에서 한국어로 바꾸면 기억합니다.
- 명령줄의 --preview는 --test [판 이름]으로 바뀌었습니다(--preview도 그대로 됩니다).
- 다른 판은 그대로입니다.
- [릴리스 노트](https://github.com/gguram/Olymging_Recipe/releases/tag/v1.4)

### 1.3 (2026-12-30)
- 시험 지원 기종 추가: E-M5 Mark III(t5), E-M1 Mark I(t2), E-M5 Mark I(t1). 에뮬레이터에서만 확인했고 실제 카메라에서는 확인하지 않았습니다.
- E-M10 Mark II: 시험판 v3을 도구에서 따로 고를 수 있습니다(기본은 v1g).
- 도구가 펌웨어를 내려받지 않습니다. 공식 파일을 직접 넣습니다.
- E-M1 Mark II hs3, E-M5 Mark II v9g는 그대로입니다. 레시피는 다시 가져오지 않아도 됩니다.
- 이 버전부터 릴리스 이름이 도구 버전입니다. ZIP 하나에 모든 기종이 들어 있습니다.
- [릴리스 노트](https://github.com/gguram/Olymging_Recipe/releases/tag/v1.3)

### hs3 (2026-12-28)
- E-M1 Mark II: 하이브리드 셔터(단사에서 셔터 속도에 따라 전자 선막, 기계식, 전자셔터 자동 전환).
- [릴리스 노트](https://github.com/gguram/Olymging_Recipe/releases/tag/hs3)

### hv12 (2026-12-25)
- E-M1 Mark II: Heavy 약 4초, Super Heavy 약 16초로 빨라짐.
- [릴리스 노트](https://github.com/gguram/Olymging_Recipe/releases/tag/hv12)

### hv6 (2026-12-25)
- E-M1 Mark II: 레시피 모드 Light / Heavy / Super Heavy, 레시피마다 그레인.
- 변환 도구가 Heavy용 값이 든 새 OMR을 만듭니다.
- E-M10 Mark II 시험 지원 추가(v1g).
- [릴리스 노트](https://github.com/gguram/Olymging_Recipe/releases/tag/hv6)

### g62-v9g (2026-12-24)
- 흑백 레시피, 새 그레인(S/M/L, 색 입자), 별점 버튼 설정 이동, 라이트룸 프리셋 변환.
- E-M1 Mark II: 첫 공개판부터 동영상 녹화 시간 제한 해제(29분 → 9시간)와 포커스 스태킹 렌즈 제한 해제가 들어 있습니다.
- [릴리스 노트](https://github.com/gguram/Olymging_Recipe/releases/tag/g62-v9g)
