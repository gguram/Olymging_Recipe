# Olymging Recipe

OM-D E-M1 Mark II (펌웨어 3.7)에 컬러 레시피, 필름 그레인, 별점을 더하는 비공식 펌웨어 수정·레시피 변환 도구.

> [!WARNING]
> **설치와 사용으로 생기는 모든 문제(고장, 벽돌, 데이터 손실, 보증 불이익 등)는 사용자 본인 책임입니다.**
> 제작자는 어떠한 손해에도 책임지지 않습니다. 올림푸스/OM Digital Solutions와 관계없는 개인 프로젝트입니다.
> 만든 펌웨어 파일은 공유하지 마세요(OM 사용권 계약상 배포 금지).

## 기능

### 컬러 레시피
니콘 레시피(.NP3)를 카메라용 레시피(.OMR)로 바꿔, 화상효과 목록에서 바로 고릅니다. 카드에서 최대 32개를 불러오고, 슬롯 순서와 적용량을 정합니다.

![레시피 목록](docs/img/1_recipe_list.png)
![카드에서 가져오기](docs/img/2_recipe_import.png)

### 필름 그레인
강도 Off/1~6, 크기 S/M/L. 슈퍼 컨트롤 패널 필터 칸에서 조절합니다. JPEG에만 들어갑니다.

![슈퍼 컨트롤 패널 그레인](docs/img/3_grain_scp.png)
![촬영 정보 화면 그레인 아이콘](docs/img/4_grain_info.png)

### 별점
재생 화면에서 앞 버튼(Fn1/Fn2)으로 별점을 매깁니다. 라이트룸, 윈도우 탐색기에서 읽힙니다(JPG는 XMP, ORF는 .XMP 파일).

![재생 화면 별점](docs/img/5_rating.png)

## 준비물
- E-M1 Mark II 펌웨어 3.7, 완충 배터리, SD 카드
- [Python 3.10 이상](https://www.python.org/downloads/) (Windows는 설치 때 "Add python.exe to PATH" 체크)

## 설치
1. **Code > Download ZIP**으로 받아 압축을 풉니다.
2. `Olymging_Windows.bat` 실행 (macOS/Linux: `sh Olymging_Mac_Linux.sh`).
3. **펌웨어 탭**: 공식 펌웨어 `OLY_E_125_3700_0000_0000.BIN`을 불러오고 **펌웨어 만들기**. 파일이 없으면 비워 두면 OM 서버에서 받습니다.
4. 결과 폴더의 `DCOLYMP`, `EM1MOD`를 SD 카드 맨 위에 복사합니다. `restore`는 컴퓨터에 보관합니다.
5. 전원을 끈 카메라에 카드를 넣고 **OK 버튼을 누른 채 전원을 켭니다.** 끝날 때까지 전원을 끄거나 카드를 빼지 마세요.
6. 끝나면 카드에서 `DCOLYMP/E1259999.BIN`만 지웁니다.

## 레시피 추가
1. **레시피 탭**에서 NP3를 불러오고 **변환하기**.
2. 결과 `.OMR`을 카드 `EM1MOD` 폴더에 넣습니다.
3. 카메라: 메뉴 > 촬영 메뉴 1 > 화상효과 목록 > 레시피 관리 > 카드에서 가져오기.

기본 레시피 5개의 출처는 `recipes/README.md`.

## 순정으로 되돌리기
`restore/E1259999.BIN`을 카드의 `DCOLYMP/`에 넣고 설치 5번처럼 업데이트합니다.

## 라이선스
Apache License 2.0. [Caduceus](https://github.com/cakelesscoder/caduceus-ep7)와 [E-M1 Mark II 포트](https://github.com/emudojo/caduceus) 기반. 출처와 제3자 라이선스는 `tool/NOTICE`.
