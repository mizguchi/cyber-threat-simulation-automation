# CHEIRON Scenario Verification & Cleanup

## 1. 개요

본 모듈은 APT41 TOUGHPROGRESS 공격 흐름을 재현하는 CHEIRON 기반 BAS 시뮬레이션의 마지막 두 단계인 **Scenario Verification(14번)**과 **Scenario Cleanup(15번)**을 담당한다.

이전 13개 Procedure의 실행 결과를 검증하고, 시뮬레이션 종료 후 생성된 임시 산출물을 안전하게 정리하는 것을 목적으로 한다.

모든 과정은 `safe_mode` 기반의 테스트 환경에서 수행한다.

## 2. 파일 구성

```text
scenario-verification-cleanup/
├── scenario_verification.py
├── scenario_cleanup.py
├── README.md
└── examples/
    ├── scenario_result.json
    └── cleanup_result.json
```

- `scenario_verification.py`: 전체 시나리오 실행 결과 검증
- `scenario_cleanup.py`: 임시 테스트 파일 및 디렉터리 정리
- `examples/scenario_result.json`: 검증 성공 결과
- `examples/cleanup_result.json`: Cleanup dry-run 실행 결과

## 3. 구현 내용

### 3.1 Scenario Verification (Procedure 14)

이전 13개 Procedure에서 생성한 JSON 결과 파일을 검사하여 전체 시나리오의 정상 실행 여부를 검증한다.

**주요 검증 항목**

- 13개 Procedure의 실행 결과 파일 존재 여부 및 실행 상태
- 각 Procedure의 `status`, `module`, `safe_mode` 확인
- 시나리오 시작 시각과 개별 결과 파일의 Timestamp 비교
- ZIP 다운로드 및 압축 해제 단계의 경로 일치 여부
- Payload 복원 및 Process Hollowing 시뮬레이션의 단계 연결 확인
- Agent ID 및 Command ID의 일관성 확인
- Calendar API의 REGISTER → COMMAND → RESULT 흐름 검증

검증 결과는 `%TEMP%\toughprogress_bas\scenario_result.json`에 저장한다.

### 3.2 Scenario Cleanup (Procedure 15)

시뮬레이션 종료 후 생성된 임시 파일 및 디렉터리를 정리하는 모듈이다.

**주요 기능**

- `%TEMP%\toughprogress_bas\` 내부의 허용된 테스트 산출물 정리
- `download`, `extracted`, `restored_from_zip` 등 임시 디렉터리 정리 대상 확인
- 중간 단계에서 생성한 JSON 결과 파일 정리
- 최종 결과 파일인 `scenario_result.json`, `cleanup_result.json` 보존
- 테스트 프로세스 종료 전 식별 정보 확인
- `--dry-run` 옵션을 통한 실제 삭제 없는 정리 대상 점검

정리 결과는 `%TEMP%\toughprogress_bas\cleanup_result.json`에 저장한다.

## 4. 실행 방법

### 4.1 실행 환경

- Windows
- Python 3.12
- CHEIRON BAS 테스트 환경
- 로컬 Calendar API 서버
- 이전 Procedure에서 생성한 JSON 결과 파일

### 4.2 Scenario Verification 실행

PowerShell에서 다음 명령어를 실행한다.

```powershell
py -3.12 "$env:TEMP\toughprogress_bas\scenario_verification.py"
```

실행 전 Calendar API 주소, 인증 토큰, Agent ID 등의 환경변수가 설정되어 있어야 한다.

### 4.3 Scenario Cleanup 실행

실제 파일 삭제 없이 정리 대상을 확인하는 방법은 다음과 같다.

```powershell
py -3.12 "$env:TEMP\toughprogress_bas\scenario_cleanup.py" --dry-run
```

실제 Cleanup을 수행할 때는 `--dry-run` 옵션을 제거한다. 단, 실제 삭제 기능은 별도 검증이 필요하다.

## 5. 통합 테스트 결과

**테스트 일자:** 2026년 11월 9일 (한국 시간)

### Scenario Verification

| 검증 항목 | 결과 |
|---|---|
| 실행 상태 | Success |
| 검증한 Procedure | 13개 |
| safe_mode | true |
| Agent ID | victim-001 |
| Calendar 흐름 | REGISTER → COMMAND → RESULT |
| Calendar 상태 | completed |
| Calendar 이벤트 | 39개 |
| 검증 오류 | 0개 |

### Scenario Cleanup

| 검증 항목 | 결과 |
|---|---|
| 실행 상태 | Success |
| 실행 모드 | dry-run |
| 삭제된 파일 | 0개 |
| 삭제된 디렉터리 | 0개 |
| 종료된 테스트 프로세스 | 0개 |
| 오류 | 0개 |

Cleanup은 dry-run 모드에서 정리 대상을 정상적으로 식별했으며, 실제 파일 삭제는 수행하지 않았다.

## 6. 통합 과정에서 수정한 사항

### 시나리오 시작 시각 관리

초기 통합 테스트에서 `infrastructure_check.json`과 `phishing_page_display.json`의 실행 시각이 `scenario_started.json`보다 앞서는 문제가 발생하였다.

이를 해결하기 위해 다음과 같이 수정하였다.

1. Infrastructure Check 실행 전에 `scenario_started.json` 생성
2. ZIP Validate/Extract 단계에서 기존 시작 시각 파일을 덮어쓰지 않도록 수정
3. 전체 시나리오 재실행 후 Timestamp 검증 통과 확인

### Calendar API 환경변수

CHEIRON 실행 시 일부 환경변수가 Python 프로세스에 전달되지 않아 Agent ID 및 Calendar API 검증이 실패하였다.

테스트 환경의 Procedure Main 설정을 수정하여 Agent ID, API URL, 인증 토큰이 정상적으로 전달되도록 구성하였다.

## 7. 주의사항

- 본 모듈은 BAS 안전 시뮬레이션을 위한 코드이다.
- API 인증 토큰 등 민감정보를 GitHub에 업로드하지 않는다.
- 실제 Cleanup은 허용된 테스트 경로 내부에서만 수행해야 한다.
- 실제 삭제 기능 및 실패 시 Cleanup 실행 보장은 추가 검증이 필요하다.
- CHEIRON의 ATT&CK 분류 필수 입력으로 지정한 기술은 Verification 및 Cleanup의 실제 동작을 의미하지 않는다.

## 8. 최종 결과

CHEIRON 시나리오의 1~15번 통합 실행을 수행하였으며, Scenario Verification에서 이전 13개 Procedure의 실행 결과와 Calendar API 흐름을 정상적으로 검증하였다.

Scenario Cleanup은 dry-run 모드에서 정상적으로 실행되었고, 최종 검증 결과 파일을 보존하도록 구성하였다.

**최종 검증 결과: Scenario Verification 성공 / Scenario Cleanup dry-run 성공**
