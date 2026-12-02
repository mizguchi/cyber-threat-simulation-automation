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

후속 수정은 `-uX utf8`처럼 짧은 옵션이 `-W`·`-X`와 결합된 직접 호출을 포함한다. `-m`·`-c`나 다른 스크립트의 인자로 전달된 파일명은 제외한다. L09·L12·L13·L14는 스크립트 뒤의 Windows 인자 경계를 따라 독립된 동작 옵션을 찾는다. 옵션 전체를 큰따옴표로 감싸도 적중하며, 다른 인자의 값이나 스크립트의 `--` 뒤에 들어간 문자열은 제외한다. [CPython 명령줄 문서](https://docs.python.org/3.14/using/cmdline.html) · [Windows C 런타임의 인자 파싱 규칙](https://learn.microsoft.com/en-us/cpp/c-language/parsing-c-command-line-arguments?view=msvc-170)

| 합성 명령줄 예시 | 수정 후 기대 결과 |
|---|---|
| `python -uX utf8 infrastructure_check.py` | L01 적중 |
| `python toughprogress_client.py "--register"` | L09 적중 |
| `python toughprogress_client.py --check --agent-id "sample --register value"` | L09 비적중 |
| `python -m compileall infrastructure_check.py` | L01 비적중 |

저장소 루트에서 `python blue-team/scripts/check_lab_invocations.py`를 실행한다(Python 3.9 이상 및 PyYAML 필요). 기존 252개 사례와 회귀 사례 24개를 함께 검사한다. Windows CPython 3.12에서 임시 스크립트와 실제 클라이언트의 인자 파서로 `-uX utf8`, 인용된 옵션, 다른 값에 포함된 옵션의 의미를 확인했다.

| 검증 입력 | 수정 전 `0fcaebb` | 수정 후 |
|---|---:|---:|
| 합성 사례 276건, Python 검사기 | 252/276 일치, 종료 코드 1 | 276/276 일치, 종료 코드 0 |
| 동일 합성 이벤트 276건, Chainsaw JSON 입력 | 252/276 일치 | 276/276 일치 |
| 모의 실행 `sysmon-run1.evtx` | 48건 적중 | 48건 적중 |
| 정상 작업 `sysmon-normal1.evtx` | 0건 적중 | 0건 적중 |
| 정상 작업 `sysmon-normal2.evtx` | 0건 적중 | 0건 적중 |

세 EVTX는 Chainsaw 2.18.1과 동봉된 `sigma-event-logs-all.yml`로 수정 전후를 각각 재생했다. 모의 실행의 룰 ID와 이벤트 레코드 ID 조합 48개는 과거 CSV와도 일치했다. 정상 표본 두 개에서도 추가·누락 적중은 0건이었다. 합성 JSON용 매핑은 EVTX 매핑에서 입력 형식만 `json`으로 바꿨다. 역슬래시·따옴표와 `--` 경계 등을 다룬 임시 합성 사례 176건도 수정 후 두 검사에서 모두 기대 결과와 일치했다. [Chainsaw 2.18.1 릴리스](https://github.com/WithSecureOpenSource/chainsaw/releases/tag/v2.18.1)

룰은 원시 명령줄에서 호출 형태를 판정한다. 실행 파일·스크립트 경로·옵션 이름의 부분 인용, 닫히지 않은 따옴표, `argparse`의 옵션 이름 축약, 기존 목록 밖의 런처·인터프리터 옵션은 검증 범위 밖이다. 인자 구문을 더 넓게 지원하려면 수집 후 Windows 방식으로 원시 명령줄을 `argv`로 정규화하고 스크립트와 동작 옵션을 각각 필드로 매핑하는 방식이 적합하다.
