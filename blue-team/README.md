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
