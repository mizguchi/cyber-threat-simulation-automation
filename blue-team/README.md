# 블루팀 Sigma 룰 및 1차 검증

## 목적

APT41 TOUGHPROGRESS 모의 시나리오에서 발생하는 호스트 행위를
Sysmon 로그와 Sigma 룰로 확인한다.

## 검증 환경

- Windows / Sysmon
- Chainsaw를 이용한 저장된 EVTX 분석
- 검증일: 2026-11-10

## 모듈별 룰 및 결과

| 룰 | 관련 모듈 | 탐지 조건 요약 | 모의 실행 적중 | 정상 작업 적중 |
|---|---|---|---:|---:|
| H01 | ZIP Download | Python의 임시 경로 .part 파일 생성 | 1 | 0 |
| H02 | Stage2 Safe Simulation | Python의 임시 경로 실행파일 실행 | 1 | 0 |
| H03 | Stage2 Safe Simulation | 임시 경로 실행파일의 임시 DLL 로드 | 2 | 0 |
| H04 | Process Hollowing Simulation | Python의 메모장 실행 | 1 | 0 |

## 수정 사항

H04는 최초 검사에서 0건이 적중했다.
실제 Sysmon 로그에서 메모장이 WindowsApps 경로로 실행됨을 확인하여
해당 경로를 조건에 추가했고, 동일 로그 재검사에서 1건이 적중했다.

## 검증 범위와 한계

- 모의 실행 로그에서 4개 룰이 총 5개 이벤트에 적중했다.
- 정상 작업 표본에서는 4개 룰 모두 적중하지 않았다.
- 정상 작업 표본의 수집 시간과 작업 범위는 추가 확인이 필요하다.
- 이번 결과만으로 일반적인 오탐률이나 탐지율을 산정하지 않는다.
- H01은 .part 파일 생성을 확인하며 다운로드 완료나 파일 내용을 입증하지 않는다.
- H03의 2건은 동일 프로세스와 DLL에 관한 별도 이벤트다.
- H04는 Python의 메모장 실행을 확인하며 실제 프로세스 할로잉을 입증하지 않는다.
- L룰, API 로그 룰, 상관분석 룰은 이번 검증에 포함하지 않았다.
- 개인정보가 포함된 원본 로그는 별도로 보관한다.
## L01~L16 모듈 실행 확인 검증

- 검증일: 2026-11-11
- 분석 대상: 2026-11-10 모의 실행 시 수집한 Sysmon 로그
- Chainsaw에서 L01~L16 총 16개 룰 정상 로드
- 16개 룰 모두 적중, 총 48개 프로세스 생성 이벤트 확인
- 이벤트 시간: 2026-11-10 19:07:29~19:16:19 (한국 시간)
- 모든 적중 이벤트가 기록된 실습 시간 안에 존재

### 이벤트 수 해석

48개 이벤트는 py.exe가 python.exe를 실행하는 부모·자식 24쌍이다.
Command Seed, Poll, Execute, Result는 각각 3회 호출되어 각 6건,
나머지 12개 모듈은 각각 1회 호출되어 각 2건이 적중했다.

### 룰 수정

L09, L12, L13, L14의 동작 옵션 조건을 단순 문자열 포함에서
옵션 앞뒤 경계를 확인하는 정규식으로 변경했다.
수정된 룰의 Chainsaw 로드 및 실제 실행 로그 적중을 확인했다.
유사 옵션만 포함한 경우의 비적중 검증은 추가로 필요하다.

### 해석상의 한계

- L룰은 실습 스크립트 실행 확인용이며 일반적인 공격 탐지 룰이 아니다.
- 프로세스 생성 기록만으로 모듈의 작업 성공을 판단하지 않는다.
- Cleanup은 --dry-run으로 실행되어 실제 삭제를 입증하지 않는다.
- ZIP Validate And Extract는 Python 3.14로 실행된 것이 확인됐다.
### 옵션 경계 비교 검사

PowerShell에서 register, poll, execute, result 정규식을 비교했다.
네 옵션 모두 정확한 옵션은 일치하고 유사 옵션은 일치하지 않았다.

- 정확한 옵션: 4개 모두 True
- 유사 옵션: 4개 모두 False
- 검사 범위: 정규식 자체의 동작 확인
- 한계: Chainsaw에 유사 옵션 이벤트를 입력한 비적중 검증은 아님

## 2026-12-02 L룰 호출 조건 보완

L01~L16은 프로세스 생성 이벤트에서 Python이 직접 호출한 스크립트를 확인한다. 파일명이 다른 스크립트의 인자로만 등장하는 경우를 제외하도록 변경했다. 기존 실행 프로세스 조건과 L09·L12·L13·L14의 동작 옵션 조건을 함께 사용한다.

후속 수정은 `-uX utf8`처럼 짧은 옵션이 `-W`·`-X`와 결합된 직접 호출을 포함한다. `-m`·`-c`나 다른 스크립트의 인자로 전달된 파일명은 제외한다. L09·L12·L13·L14는 스크립트 뒤의 Windows 인자 경계를 따라 독립된 동작 옵션을 찾는다. 옵션 전체를 큰따옴표로 감싸도 적중하며, 다른 인자의 값이나 스크립트의 `--` 뒤에 들어간 문자열은 제외한다. 동작 옵션 뒤에 오는 `--`는 제외 조건에 쓰지 않는다. 명령줄이 공백으로 시작하면 Windows C 런타임이 `argv[0]`을 빈 문자열로 읽고 `python`을 스크립트로 해석하므로 적중하지 않는다. [CPython 명령줄 문서](https://docs.python.org/3.14/using/cmdline.html) · [Windows C 런타임의 인자 파싱 규칙](https://learn.microsoft.com/en-us/cpp/c-language/parsing-c-command-line-arguments?view=msvc-170)

| 합성 명령줄 예시 | 수정 후 기대 결과 |
|---|---|
| `python -uX utf8 infrastructure_check.py` | L01 적중 |
| `python toughprogress_client.py "--register"` | L09 적중 |
| `python toughprogress_client.py --register -- extra` | L09 적중 |
| `python toughprogress_client.py -- --register` | L09 비적중 |
| `python toughprogress_client.py --check --agent-id "sample --register value"` | L09 비적중 |
| `python -m compileall infrastructure_check.py` | L01 비적중 |

저장소 루트에서 `python blue-team/scripts/check_lab_invocations.py`를 실행한다(Python 3.9 이상 및 PyYAML 필요). 기존 252개 사례, 회귀 사례 24개, 인용·역슬래시·`--` 경계 사례 460개를 합쳐 736개를 검사하고, 하나라도 기대 결과와 다르면 종료 코드 1을 반환한다. 경계 사례에는 이전에 임시로 확인한 176개가 포함된다.

기대값은 Windows CPython 3.12(`py -3.14` 사례는 3.14)에서 실행 파일을 지정해 명령줄을 원문 그대로 전달한 결과와 대조했다. 실행 파일 경로·명령줄이 없거나 Python이 아닌 48개를 뺀 688개를 실행했다. 각 사례에서 `__main__`으로 실행된 스크립트와 실제 클라이언트 파서가 동작 옵션을 읽었는지를 기록했다. 736개 모두 기대값과 일치했다. 동작 옵션은 파서가 옵션으로 읽는지를 기준으로 판정했다. 따라서 `--quiet`처럼 알 수 없는 인자가 있거나 동작 옵션 뒤에 `--`가 와서 인자 오류로 끝나는 호출도 적중으로 본다. `--register --`, `-- --register`, `--quiet --register`의 해석은 Python 3.12·3.13·3.14에서 같았다.

| 검증 입력 | 수정 전 `ce886e1` | 1차 수정 `0fcaebb` | 2차 수정 `e2e7c9e` | 최종 |
|---|---:|---:|---:|---:|
| 합성 사례 736건, Python 검사기 | 480/736 | 556/736 | 708/736 | 736/736, 종료 코드 0 |
| 동일 합성 이벤트 736건, Chainsaw JSON 입력 | 480/736 | 556/736 | 708/736 | 736/736 |
| 모의 실행 `sysmon-run1.evtx`, L룰 | 48건 적중 | 48건 적중 | 48건 적중 | 48건 적중 |
| 정상 작업 `sysmon-normal1.evtx`, 전체 룰 | 0건 적중 | 0건 적중 | 0건 적중 | 0건 적중 |
| 정상 작업 `sysmon-normal2.evtx`, 전체 룰 | 0건 적중 | 0건 적중 | 0건 적중 | 0건 적중 |

`e2e7c9e`의 28건 불일치는 공백으로 시작하는 명령줄 16건과 동작 옵션 뒤의 `--` 12건이다. 최종본에서 두 조건을 고쳤다.

세 EVTX는 Chainsaw 2.18.1과 동봉된 `sigma-event-logs-all.yml`로 각 버전의 전체 룰을 재생했다. 모의 실행에서는 L룰 48건과 H룰 5건이 모든 버전에서 같은 룰 ID·이벤트 레코드 ID로 적중했다. L룰 48건은 과거 CSV와도 일치했다. 모의 실행의 Python 프로세스 생성 이벤트 50건 중 적중하지 않은 2건은 `.pyz` 부트스트랩 실행과 `-c` 의존성 확인으로, L룰 대상이 아니다. 정상 표본 두 개에는 Python 프로세스 생성 이벤트와 Sysmon ID 7 이벤트가 없다. 따라서 정상 표본의 0건은 L룰과 H03의 오탐 여부를 판단하는 근거가 되지 않는다. 합성 JSON용 매핑은 EVTX 매핑에서 입력 형식만 `json`으로 바꿨다. [Chainsaw 2.18.1 릴리스](https://github.com/WithSecureOpenSource/chainsaw/releases/tag/v2.18.1)

룰은 원시 명령줄에서 호출 형태를 판정한다. 다음 형태는 지원하지 않으며, Windows CPython 3.12에서 실제 동작을 확인했다.

| 형태 | 예시 | 실제 동작 | 룰 결과 |
|---|---|---|---|
| 실행 파일·스크립트 경로의 부분 인용 | `python "lab"/infrastructure_check.py` | 스크립트 실행 | 비적중 |
| 닫히지 않은 따옴표 | `python "infrastructure_check.py` | 스크립트 실행 | 비적중 |
| 동작 옵션의 부분 인용 | `python toughprogress_client.py "--"register` | `--register`로 해석 | 비적중 |
| `argparse` 옵션 이름 축약 | `python toughprogress_client.py --res` | `--result`로 해석 | 비적중 |
| 목록 밖의 런처 옵션 | `py -V:3.12 infrastructure_check.py` | 스크립트 실행 | 비적중 |
| 값을 받는 옵션 바로 뒤의 동작 옵션 | `python toughprogress_client.py --agent-id --register` | 인자 오류로 종료 | 적중 |
| `--` 앞뒤에 같은 동작 옵션 반복 | `python toughprogress_client.py --register -- --register` | 앞쪽만 옵션으로 해석, 뒤따르는 인자로 오류 종료 | 비적중 |
| `runpy` 모듈을 통한 간접 실행 | `python -m runpy infrastructure_check.py` | 모듈로 import되어 코드 실행 | 비적중 |

인자 구문을 더 넓게 지원하려면 수집 후 Windows 방식으로 원시 명령줄을 `argv`로 정규화하고 스크립트와 동작 옵션을 각각 필드로 매핑하는 방식이 적합하다.

H03의 정상 작업 오탐 검증은 남아 있다. 실습 Sysmon 설정은 `ImageLoaded`가 `\AppData\Local\Temp\` 또는 `\Windows\Temp\`를 포함할 때만 ID 7을 기록한다. 정상 표본 두 개에서는 이 조건의 이벤트가 0건이었다. 검증하려면 동일한 Sysmon 설정에서 임시 경로에 압축을 풀고 DLL을 로드하는 정상 작업을 수집해야 한다. H03은 실행 파일과 DLL이 모두 임시 경로에 있어야 하므로, 임시 폴더에 압축을 풀고 그 안의 실행 파일이 DLL을 로드하는 설치·제거·업데이트 프로그램이 적합한 표본이다. CHEIRON 시뮬레이션을 실행하지 않은 상태에서 작업 내용과 수집 시작·종료 시간을 함께 기록한다.

## 2026-12-02 파일명·실행 경로 의존성 보완

기준은 origin/main `28dd7ba`이며 최종 L룰 호출 수정 `3725c23`을 포함한다. 작업 브랜치는 `feat/sigma-name-path-resilience`이다. 미추적 `blue-team-sigma.patch`는 적용하지 않고 보존했다. 레드팀 프로그램은 수정하지 않았다.

### 이전 작업에서 YAML을 보완하지 못한 원인

- **구현 미완료**: 대부분 이 원인에 해당한다. 이름과 무관한 근거는 이미 `sysmon-run1.evtx`에 있었다.
  - 모듈별 고정 이름의 상태 파일 생성(ID 11)
  - Runner의 `OriginalFileName`·`Hashes`(ID 1)
  - Python 인터프리터의 `OriginalFileName`(ID 1)
  - 이전 작업은 이 근거를 레드팀 코드와 대조하지 않았고, 룰로 구현하지도 않았다.
- **로그 부족**: 실습 Sysmon 설정은 FileCreate(ID 11)와 ImageLoad(ID 7)를 `\AppData\Local\Temp\`·`\Windows\Temp\` 경로에서만 기록한다. 상태 디렉터리나 runner가 Temp 밖에 있으면 해당 이벤트가 없다.
- **식별 근거 부족**:
  - `restore_marker_check.py`는 임의 이름의 임시 파일만 만든다.
  - 같은 이름의 다른 스크립트는 Sysmon이 스크립트 내용이나 해시를 기록하지 않아 구별할 수 없다.
  - 파일 생성 이벤트(ID 11)에는 `OriginalFileName`이 없어 이름이 바뀐 인터프리터를 식별할 수 없다.

### 수정한 탐지 YAML

| 룰 | 기존 문제 | 수정 조건 | 검증 결과 |
|---|---|---|---|
| L01~L16 | 인터프리터 실행 파일 이름이 `python.exe`·`pythonw.exe`·`py.exe`가 아니면 미탐 | `Image` 조건 또는 PE `OriginalFileName`(python.exe·pythonw.exe·py.exe) 조건. 스크립트 이름과 동작 옵션 조건은 유지 | 736/736 유지. 합성 "인터프리터 이름 변경" 0/16→16/16. 실제 `svc.exe` 실행에서 L01 적중 |
| H04 | 이름을 바꾸거나 옮긴 System32 Notepad 복사본은 미탐 | 기존 System32·SysWOW64·WindowsApps 조건을 유지하고 `OriginalFileName: NOTEPAD.EXE`를 OR로 추가 | 실제 `editor.exe`(Temp 밖) 실행에서 수정 전 미탐, 수정 후 적중. Explorer 부모와 이름 바꾼 where.exe는 비적중 |
| LA01~LA04, LA08~LA16 (신규, file_event) | 스크립트 이름을 바꾸면 L룰 미탐 | Python(`python.exe`·`pythonw.exe`)이 모듈 소스의 상수 이름으로 상태 파일을 생성. 경로 조건 없음 | 합성 "스크립트 이름 변경" 2/16→15/16. `sysmon-run1.evtx` 27건 추가. 실제 이름 변경 실행에서 LA01·LA08·LA16 적중 |
| LA05 (신규, process_creation) | Temp 밖의 runner는 H02·H03 미탐 | Python 부모와 runner 자체의 `OriginalFileName: TestDllRunner.exe` 또는 SHA256 | `sysmon-run1.evtx` 1건 추가. 실제 `helper.exe` 실행에서 Temp 안팎 모두 적중 |

LA 룰은 L룰과 같은 **실습 식별용**(`informational`)이다. 상태 파일이 생겼다는 것은 모듈 성공도, 악성 행위의 근거도 아니다. infrastructure_check·host_information_discovery 등은 실패해도 같은 파일을 쓴다.

| LA 룰 | 생성 파일(이름 끝부분) | 출처 |
|---|---|---|
| LA01 | `\infrastructure_check.json` | `infrastructure_check.py` |
| LA02 | `\phishing_page_display.json` | `phishing_page_display.py` |
| LA03 | `\zip_download_result.json`, `\zip_download_*.part` | `zip_download.py` (`mkstemp` 접두사) |
| LA04 | `\stage2\toughprogress_config.json`, `\stage2\plusinject_sim.json`, `\stage2\payload_manifest.json` | 실습 ZIP의 구성 파일명 (`zip_validate_extract.py`가 추출) |
| LA05 | 자식 프로세스 `OriginalFileName: TestDllRunner.exe` 또는 SHA256 `EB07BA0F…38EC2` | 저장소 runner와 로그의 해시 일치 |
| LA08 | `\host_info.json.tmp` | `host_information_discovery.py` |
| LA09 | `\register_result.json.tmp` | `toughprogress_client.py --register`·`--run-all` |
| LA10 | `\command_seed_result.json.tmp` | `calendar_command_seed.py` |
| LA11 | `\calendar_operator_display.json.tmp` | `calendar_operator_display.py` |
| LA12 | `\command_received.json.tmp` | `--poll`·`--run-all` |
| LA13 | `\command_result.json.tmp` | `--execute`·`--run-all` |
| LA14 | `\result_submitted.json.tmp`, `\toughprogress_ready.json.tmp` | `--result`·`--run-all` |
| LA15 | `\scenario_result.json.tmp` | `scenario_verification.py` |
| LA16 | `\cleanup_result.json.tmp` | `scenario_cleanup.py` |

다음 룰은 수정하지 않았고, 이유는 다음과 같다.
- **H01~H03**: Temp 경로가 탐지 의미의 일부이고, ID 7·11 수집도 Temp로 한정된다. 이 룰들은 Temp 안의 스크립트·runner·DLL 이름 변경을 이미 탐지했으므로 이번 개선으로 주장하지 않는다.
- **LA06·LA07은 만들지 않았다**:
  - `restore_marker_check.py`와 `plusinject_sim.py`는 `NamedTemporaryFile`의 임의 이름으로만 쓴다. Rename은 기록되지 않는다.
  - `plusinject_sim.py`의 Notepad 실행은 H04가 스크립트 이름과 무관하게 탐지한다.
- **브라우저 실행(L02·L11)은 쓰지 않았다**: Python이 localhost URL을 브라우저로 여는 것은 정상 개발 도구에서도 흔하기 때문이다.
- **동작 옵션 하나만으로 모듈을 판단하는 조건은 추가하지 않았다.**

### 검증 결과

| 구분 | 입력 | 수정 전 | 수정 후 |
|---|---|---:|---:|
| 기존 회귀 | `check_lab_invocations.py` 합성 736건 | 736/736 | 736/736 |
| 기존 한계 재현 | L룰 범위 검사 128건 | 128/128 재현 | 128/128 재현 |
| 기존 한계 재현 | 모듈 시나리오 중 목록화한 한계 | — | 52건 (아래 남은 의존성) |
| 새 탐지 | 모듈 행동 합성 112건 | 37/112 | 80/112 |
| 정상 작업 오탐 | 정상 유사 합성 11건 | 3건 적중 | 4건 적중 (LA08 1건 추가) |
| Chainsaw 대조 | 위 합성 이벤트 285건 | 60건, Python 평가와 동일 | 146건, Python 평가와 동일 |

모듈 시나리오별 합성 결과(16개 모듈, 해당 모듈의 L·LA 룰과 관련 H룰 중 하나라도 적중하면 탐지):

| 시나리오 | 수정 전 | 수정 후 | 남은 미탐 |
|---|---:|---:|---|
| 원본 이름·원본 경로 | 16/16 | 16/16 | — |
| 스크립트 이름만 변경 | 2/16 (H01·H04) | 15/16 | L06 |
| 스크립트 경로만 변경 | 16/16 | 16/16 | — (기존부터 지원) |
| 이름·경로 모두 변경 | 2/16 | 15/16 | L06 |
| 이름 변경, 스크립트·상태 디렉터리 모두 Temp 밖 | 1/16 | 2/16 (LA05 추가) | 14개 모듈: 상태 파일 미수집 |
| 인터프리터 이름 변경(원래 스크립트 이름) | 0/16 | 16/16 | — |
| 인터프리터·스크립트 이름 모두 변경 | 0/16 | 0/16 | 16개 모듈 |
| 이름만 같은 다른 스크립트(행동 없음) | 16/16 적중 | 16/16 적중 | 오탐 한계 유지 |
| 같은 동작 옵션을 쓰는 정상 스크립트 | 0/16 | 0/16 | — |

정상 유사 합성 11건 중 적중한 4건은 모두 알려진 한계다.
- H01: Python이 Temp에 쓴 `.part` 파일
- H02: Python이 Temp의 다른 실행 파일 실행
- H04: Python UI 자동화의 Notepad 실행
- LA08: 다른 프로그램이 같은 이름의 `host_info.json.tmp`를 생성(신규)

다음 사례는 적중하지 않았다.
- 접두사가 붙은 유사 이름
- `.tmp`가 없는 최종 JSON
- `stage2` 폴더 밖의 같은 이름 JSON
- Python이 아닌 프로세스가 쓴 같은 이름 상태 파일
- Explorer가 실행한 이름 바꾼 Notepad
- Temp 밖의 이름 바꾼 where.exe

#### 확보된 EVTX 재생 (Chainsaw 2.18.1, `sigma-event-logs-all.yml`, 수정 전 `HEAD` 룰 23개 / 수정 후 37개 로드)

| EVTX | 수정 전 | 수정 후 | 추가 | 소실 |
|---|---|---|---|---|
| `sysmon-run1.evtx` | 53 (L 48, H 5) | 81 (L 48, H 5, LA 28) | LA 28 | 0 |
| `sysmon-normal1.evtx` | 0 | 0 | 0 | 0 |
| `sysmon-normal2.evtx` | 0 | 0 | 0 | 0 |

L룰 48건과 H룰 5건은 룰 ID와 EventRecordID가 모두 그대로다. 추가된 28건은 다음과 같다.
- LA01 1907, LA02 1922
- LA03 1949·1950, LA04 1988~1990
- LA05 2010, LA08 2068, LA09 2082
- LA10 2100·2106·2112, LA11 2128
- LA12 2149·2202·2252, LA13 2163·2216·2302
- LA14 2177·2178·2231·2232·2329·2330
- LA15 2344, LA16 2361

모두 실습 모듈 프로세스가 쓴 상태 파일 또는 runner 실행이다. 부트스트랩(`scenario_bootstrap_v0.2.pyz`)이 스크립트를 복사하며 만든 파일에는 적중하지 않았다. 정상 EVTX 두 개에는 Python 이벤트와 ID 7이 없으므로, 0건만으로 오탐 검증이 끝났다고 보지 않는다.

#### 실제 실행 검증 (2026-12-02, 합성 검사와 별도)

**실행 환경**
- Windows Sysmon64 v15.22, 활성 설정은 `sysmon-lab.xml`과 같다(변경하지 않음).
- Windows CPython 3.12로 실행했다. 사례마다 별도 폴더와 `TEMP`/`TMP`를 지정해 기존 `toughprogress_bas` 상태를 건드리지 않았다.
- 실행 구간의 Sysmon 로그를 `wevtutil epl`로 내보내 수정 전후 룰로 재생했다.
- 실행 후 임시 폴더를 삭제하고, 이번 실행에서 연 Notepad만 종료했다.
- Calendar API·웹 서버는 실행하지 않았다. 따라서 infrastructure_check는 연결 실패 상태로 결과 파일을 썼다.

| 사례 | 수정 전 | 수정 후 |
|---|---|---|
| infrastructure_check: 원본 / 경로만 변경 | L01 | L01, LA01 |
| infrastructure_check: 이름만 변경 / 이름·경로 변경 | — | LA01 |
| infrastructure_check: 이름 변경, 스크립트·상태 모두 Temp 밖 | — | — (ID 11 미수집) |
| host_information_discovery: 원본 / 경로만 변경 | L08 | L08, LA08 |
| host_information_discovery: 이름만 변경 / 이름·경로 변경 | — | LA08 |
| host_information_discovery: 상태까지 Temp 밖 | — | — |
| scenario_cleanup `--dry-run`: 원본 / 경로만 변경 | L16 | L16, LA16 |
| scenario_cleanup: 이름만 변경 / 이름·경로 변경 | — | LA16 |
| scenario_cleanup: 상태까지 Temp 밖 | — | — |
| 인터프리터 `svc.exe`(OriginalFileName python.exe) + 원래 스크립트 이름 | — | L01 |
| 인터프리터 `svc.exe` + 이름 바꾼 스크립트 | — | — |
| runner를 `helper.exe`로 바꿔 Temp에서 실행 | H02, H03 | H02, H03, LA05 |
| runner를 `helper.exe`로 바꿔 Temp 밖에서 실행 | — | LA05 |
| System32 Notepad를 `editor.exe`로 복사해 Temp 밖에서 실행 | — | H04 |
| 정상: Python의 `settings.json` 원자적 저장 | — | — |
| 정상: 이름만 같은 `toughprogress_client.py --register` | L09 | L09 (오탐 한계) |
| 정상: 다른 스크립트의 같은 `--register` | — | — |
| 정상: Python이 System32 where.exe 실행 | — | — |
| 정상: Temp의 이름 바꾼 where.exe 실행 | H02 | H02 (기존 오탐) |
| 정상: Temp 밖의 이름 바꾼 where.exe 실행 | — | — |
| 정상: 다른 프로그램이 `host_info.json.tmp` 생성 | — | LA08 (신규 오탐 한계) |
| 정상: Python이 `.part`로 내려받은 뒤 이름 변경 | H01 | H01 (기존 오탐) |
| 정상: Python이 System32 Notepad 실행 | H04 | H04 (기존 오탐) |

이 실행 구간에서 수정 전에는 13건, 수정 후에는 30건이 적중했다. 추가 17건은 H04 1건, L01 1건, LA01·LA08·LA16·LA05 15건이고, 소실은 0건이다.

**실행하지 않은 검증(미검증)**
- runner·Notepad 사례는 stage2·plusinject 모듈이 아니라 이름이 무관한 검증용 헬퍼로 실행했다. `plusinject_sim.py`는 Notepad 경로를 `GetSystemDirectoryW`로 고정하므로, 이름 바꾼 Notepad를 쓰려면 코드 변경이 필요하다.
- `editor.exe`는 0.37초 뒤 종료되었고 Store Notepad를 띄우지 않았다. 따라서 H04 추가 조건이 확인한 것은 프로세스 생성 이벤트까지다.
- API가 필요한 LA09~LA14와 브라우저를 여는 LA02·LA11, ZIP 서버가 필요한 LA03·LA04, LA15는 실제 이름 변경 실행을 하지 않았다. 원본 이름의 `sysmon-run1.evtx` 적중과 합성 검사만 있다.
- 정상 설치·업데이트 프로그램의 Temp DLL 로드(H03) 수집은 이번에도 하지 않았다.
- `check_behavior_variants.py`(pySigma)는 이 환경에서 실행하지 않았다. 해당 H04 사례 이벤트에는 `OriginalFileName`이 없으므로 기대값은 바뀌지 않는다.

### 남은 파일명·경로 의존성과 필요한 수집

- **L01~L16**: 스크립트 basename에 의존한다. 같은 이름의 다른 스크립트가 적중하는 문제는 그대로다.
  - 구별하려면 실행 시점의 스크립트 파일 해시가 필요하다. Sysmon ID 1의 `Hashes`는 Python 실행 파일의 해시이므로 이를 대신 쓰면 안 된다.
  - 스크립트 해시를 얻으려면 EDR의 스크립트 수집이나 실행 직전 파일 해시 수집이 필요하다.
- **LA 룰**:
  - 상태 파일 이름(모듈 코드의 상수)에 의존한다. 코드에서 이 이름을 바꾸면 미탐이다.
  - 같은 이름을 쓰는 다른 Python 프로그램이 적중한다(LA08 실측).
  - 상태 디렉터리가 Temp 밖이면 수집 설정 때문에 미탐이다. 확인하려면 격리 실습 환경의 Sysmon FileCreate include에 대상 디렉터리를 추가하고, 같은 설정으로 정상 작업도 수집해야 한다.
- **인터프리터 이름 변경**:
  - L룰은 지원한다.
  - ID 11에는 `OriginalFileName`이 없어 LA 룰은 이름 바꾼 인터프리터가 쓴 파일을 놓친다.
  - H01·H02·H04·LA05의 `ParentImage` 조건도 같은 이유로 놓친다.
  - 보완하려면 ID 1의 `ProcessGuid`·`OriginalFileName`을 ID 11의 `ProcessGuid`, 자식의 `ParentProcessGuid`와 연결하는 다중 이벤트 분석이 필요하다. Chainsaw 2.18.1은 Sigma correlation 룰(C01)을 유효한 룰로 읽지 않으므로 다른 백엔드(SIEM 등)에서 구현해야 한다.
- **모듈별 한계**:
  - LA05: runner 해시는 다시 빌드하면 바뀐다. `OriginalFileName`은 어셈블리 이름을 바꿔 빌드하면 바뀐다.
  - H04: Store Notepad는 Sysmon이 `OriginalFileName`을 `-`로 기록하므로, 이름 바꾼 Store Notepad 복사본은 지원하지 않는다.
  - L06(`restore_marker_check.py`): 이름과 무관한 근거가 없다. 파일 rename을 기록하는 수집이나 결과 파일 내용 수집이 필요하다.
- **Calendar 모듈**: 동작 옵션만으로는 등록·명령 수행의 성공을 판단할 수 없다. 대신 Calendar API 서버의 요청·응답 기록에서 agent_id·command_id와 호스트 식별자를 수집해야 한다.

### 검증용 Python 변경 (탐지 YAML과 별도)

- `scripts/check_lab_invocations.py`:
  - 조건식의 `(a or b)` 묶음과 modifier 없는 필드(정확 일치) 평가를 추가했다.
  - 736건의 사례와 기대값은 바꾸지 않았다.
- `scripts/check_name_path_resilience.py`:
  - 기존 128건 L룰 범위 검사를 유지했다.
  - 모듈 시나리오 144건과 정상 유사 사례 11건을 추가했다.
  - 기대값은 "모듈 행동이 실제로 일어났는가"로 정한다. 룰이 이를 맞히지 못하는 사례는 `KNOWN_LIMITS`·`BENIGN_LIMITS`에 이유와 함께 적는다.
  - 목록 밖의 불일치가 생기거나 목록에 적은 한계가 더 이상 재현되지 않으면 종료 코드 1을 반환한다.
  - FileCreate·ImageLoad 이벤트에는 실습 Sysmon의 Temp include 필터를 적용한다.
  - `--rules`로 다른 룰 디렉터리를, `--events-json`으로 Chainsaw 입력을 지정할 수 있다.

```text
python blue-team/scripts/check_lab_invocations.py
python blue-team/scripts/check_name_path_resilience.py
```
