# CHEIRON BAS — APT41 TOUGHPROGRESS 초기 침투 시뮬레이션

## 1. 개요

APT41의 TOUGHPROGRESS 공격 시나리오를 기반으로 CHEIRON BAS 환경에서 초기 침투 단계를 재현하기 위한 Python 모듈이다.

본 폴더는 전체 시나리오 중 **Procedure 1~3**을 담당하며, 인프라 상태 확인, 피싱 페이지 표시, 테스트 ZIP 다운로드 및 무결성 검증을 수행한다.

모든 작업은 승인된 로컬 테스트 환경에서 안전하게 진행한다.

## 2. 파일 구성

GitHub 저장소 구조:

```text
ajou_cortis/
└── cheiron_procedures/
    ├── infrastructure_check.py
    ├── phishing_page_display.py
    ├── zip_download.py
    └── README.md
```

| 파일 | 역할 |
|---|---|
| `infrastructure_check.py` | 테스트 인프라 연결 상태 확인 |
| `phishing_page_display.py` | 피싱 메일 형태의 테스트 페이지 표시 |
| `zip_download.py` | 테스트 ZIP 다운로드 및 SHA-256 검증 |
| `README.md` | 모듈 설명 및 실행 안내 |

## 3. Procedure별 구현 내용

### Procedure 1 — Infrastructure Check

**목적:** 시뮬레이션에 필요한 테스트 인프라가 정상적으로 동작하는지 확인한다.

- 피싱 페이지 HTTP 서버 접근 확인
- 테스트 ZIP 다운로드 URL 접근 확인
- Calendar API 서버 접근 확인
- 실행 결과를 `infrastructure_check.json`에 저장

### Procedure 2 — Phishing Page Display

**목적:** 피해자 역할의 테스트 환경에서 피싱 메일 형태의 웹페이지를 표시한다.

- Procedure 1 성공 결과 확인
- 피싱 페이지 URL 접근 가능 여부 확인
- Windows 기본 브라우저 실행 요청
- 실행 결과를 `phishing_page_display.json`에 저장

실제 피싱 메일 전송이나 계정정보 수집은 수행하지 않는다.

### Procedure 3 — ZIP Download

**목적:** 테스트 ZIP을 자동 다운로드하고 SHA-256으로 무결성을 검증한다.

- 앞선 Procedure 결과 확인
- 로컬 HTTP 서버에서 `출경세관신고목록.zip` 다운로드
- 다운로드 파일 크기 확인
- SHA-256 해시 비교
- 검증 결과를 `zip_download_result.json`에 저장

Python HTTP 요청으로 다운로드하므로 Chrome 다운로드 목록과는 별개로 동작한다.

본 단계에서는 ZIP 압축 해제나 내부 파일 실행을 수행하지 않는다.

## 4. 공통 작업 경로

Notion에 지정된 공통 작업 경로를 사용한다.

```text
%TEMP%\toughprogress_bas\
```

**Python 파일 3개를 이 경로에 직접 배치한다.** 별도의 `cheiron_procedures` 하위 폴더를 만들 필요는 없다.

최종 실행 환경:

```text
%TEMP%\toughprogress_bas\
├── infrastructure_check.py
├── phishing_page_display.py
├── zip_download.py
├── infrastructure_check.json
├── phishing_page_display.json
├── zip_download_result.json
└── download/
    └── 출경세관신고목록.zip
```

`%TEMP%`는 Windows 사용자 및 CHEIRON Agent 실행 계정에 따라 달라질 수 있다.

## 5. 실행 환경 및 준비

**필요 환경**

- Windows 10/11
- Python 3.12 및 Python Launcher (`py`)
- CHEIRON Windows Agent
- 로컬 피싱 페이지 HTTP 서버
- 테스트 ZIP 파일 제공 서버
- 테스트 Calendar API 서버

**실행 준비**

1. GitHub에서 `cheiron_procedures` 폴더의 Python 파일 3개를 다운로드한다.
2. CHEIRON Agent가 사용하는 `%TEMP%\toughprogress_bas\` 폴더에 Python 파일을 직접 복사한다.
3. 피싱 페이지 및 Calendar API 테스트 서버를 실행한다.
4. CHEIRON Procedure의 Environment에 필요한 URL, Timeout, SHA-256 값을 설정한다.
5. Procedure 1 → 2 → 3 순서로 실행한다.

**PowerShell 파일 배치 예시**

GitHub 저장소를 내려받은 위치에서 실행한다.

```powershell
$base = Join-Path $env:TEMP "toughprogress_bas"
New-Item -ItemType Directory -Force -Path $base | Out-Null
Copy-Item ".\cheiron_procedures\*.py" $base
```

## 6. CHEIRON Main 실행 코드

각 Procedure는 동일한 공통 작업 경로를 사용한다.

**Procedure 1**

```powershell
$script = Join-Path $env:TEMP "toughprogress_bas\infrastructure_check.py"
```

**Procedure 2**

```powershell
$script = Join-Path $env:TEMP "toughprogress_bas\phishing_page_display.py"
```

**Procedure 3**

```powershell
$script = Join-Path $env:TEMP "toughprogress_bas\zip_download.py"
```

위 코드는 각 Main의 스크립트 경로 설정 부분이며, 실제 Main에는 파일 존재 확인, Python Launcher 확인, 실행 및 종료 코드 반환 처리가 포함된다.

각 Procedure는 성공 시 종료 코드 `0`, 실패 시 `0`이 아닌 종료 코드를 반환한다.

## 7. 공통 결과 형식

모든 Procedure의 결과 JSON에는 다음 필드를 포함한다.

```json
{
  "status": "success",
  "module": "MODULE_NAME",
  "timestamp": "ISO-8601 timestamp",
  "safe_mode": true
}
```

모든 결과는 `%TEMP%\toughprogress_bas\` 아래에 저장한다.

## 8. 실행 흐름

```text
Procedure 1: Infrastructure Check
              |
              v
Procedure 2: Phishing Page Display
              |
              v
Procedure 3: ZIP Download
              |
              v
SHA-256 Integrity Verification
              |
              v
Result JSON 생성
```

## 9. 테스트 및 검증 결과

2026-11-05 CHEIRON 통합 테스트 결과:

| 항목 | 결과 |
|---|---|
| Infrastructure Check | SUCCESS |
| Phishing Page Display | SUCCESS |
| ZIP Download | SUCCESS |
| SHA-256 검증 | PASS |
| Executed | 3 |
| Succeeded | 3 |
| Failed | 0 |
| Skipped | 0 |

공통 작업 경로로 변경한 이후에도 Procedure 1~3 통합 실행에 성공하였다.

해당 결과는 테스트를 수행한 환경에서 확인한 것으로, 다른 팀원 PC에서는 서버 구성과 실행 환경에 따른 별도 검증이 필요하다.

## 10. 안전성 및 제한 사항

- 승인된 로컬 테스트 환경에서만 실행한다.
- 실제 피싱 메일을 발송하지 않는다.
- 사용자 계정정보를 수집하지 않는다.
- ZIP 내부 파일을 실행하거나 압축 해제하지 않는다.
- 실제 악성코드 주입을 수행하지 않는다.
- Procedure 4 이후 단계는 별도 모듈에서 담당한다.
