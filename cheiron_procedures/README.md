# CHEIRON BAS - APT41 TOUGHPROGRESS 초기 침투 시뮬레이션

## 1. 개요

APT41의 TOUGHPROGRESS 공격 시나리오를 기반으로 CHEIRON BAS 환경에서 초기 침투 과정을 재현하기 위한 모듈이다.

본 폴더는 전체 시나리오 중 **Procedure 1~3**을 담당하며, 인프라 상태 확인부터 피싱 페이지 표시, ZIP 다운로드 및 무결성 검증까지 수행한다.

실제 악성코드 실행이나 외부 대상 공격이 아닌 로컬 테스트 환경 기반의 시뮬레이션이다.

## 2. 파일 구성

```text
cheiron_procedures/
├── infrastructure_check.py
├── phishing_page_display.py
├── zip_download.py
└── README.md
```

| 파일 | 역할 |
|---|---|
| `infrastructure_check.py` | 테스트 인프라 상태 확인 |
| `phishing_page_display.py` | 피싱 메일 형태의 테스트 페이지 표시 |
| `zip_download.py` | ZIP 다운로드 및 SHA-256 무결성 검증 |
| `README.md` | 모듈 설명 및 실행 방법 |

## 3. 구현 내용

### Procedure 1. Infrastructure Check

**목적:** 시뮬레이션 실행에 필요한 인프라가 정상적으로 동작하는지 확인한다.

- 피싱 페이지 HTTP 서버 접근 가능 여부 확인
- 테스트 ZIP 다운로드 URL 접근 가능 여부 확인
- Calendar API 서버 접근 가능 여부 확인
- 점검 결과를 `infrastructure_check.json`으로 저장

### Procedure 2. Phishing Page Display

**목적:** 피해자 환경에서 피싱 메일 형태의 테스트 페이지를 표시한다.

- Procedure 1의 성공 결과 확인
- 피싱 페이지 URL 접근 가능 여부 확인
- 기본 브라우저에서 테스트 페이지 열기 요청
- 결과를 `phishing_page_display.json`으로 저장

실제 피싱 메일 발송이나 계정정보 수집은 수행하지 않는다.

### Procedure 3. ZIP Download

**목적:** 테스트 ZIP 파일을 자동 다운로드하고 무결성을 검증한다.

- 앞선 Procedure의 결과 확인
- HTTP 서버에서 `출경세관신고목록.zip` 다운로드
- `%TEMP%\toughprogress_bas\download\` 경로에 저장
- 다운로드 파일 크기 및 SHA-256 해시 확인
- 검증 결과를 `zip_download_result.json`으로 저장

ZIP 다운로드는 Python HTTP 요청으로 수행되며, Chrome 다운로드 목록 표시와는 별개이다.

본 단계에서는 ZIP 압축 해제나 내부 파일 실행을 수행하지 않는다.

## 4. 실행 흐름

```text
Procedure 1: Infrastructure Check
              ↓
Procedure 2: Phishing Page Display
              ↓
Procedure 3: ZIP Download
              ↓
SHA-256 Integrity Verification
              ↓
Result JSON 생성
```

CHEIRON에서 각 Procedure를 순서대로 실행하며, 이전 단계의 결과를 확인한 후 다음 단계를 진행한다.

## 5. 실행 환경 및 방법

- Windows 10/11
- Python 3.12
- CHEIRON Windows Agent
- 로컬 HTTP 서버 및 테스트 Calendar API 서버

각 Procedure의 실행 예시는 다음과 같다.

```powershell
py -3.12 infrastructure_check.py
py -3.12 phishing_page_display.py
py -3.12 zip_download.py
```

실행 전 CHEIRON 환경에 필요한 URL, Timeout, SHA-256 등의 환경변수를 설정해야 한다.

## 6. 결과 저장 경로

모든 실행 결과는 다음 공통 경로를 사용한다.

```text
%TEMP%\toughprogress_bas\
```

주요 결과 파일:

```text
toughprogress_bas/
├── infrastructure_check.json
├── phishing_page_display.json
├── zip_download_result.json
└── download/
    └── 출경세관신고목록.zip
```

## 7. 테스트 및 검증 결과

CHEIRON에서 Procedure 1 → 2 → 3 순서로 통합 실행한 결과:

| 항목 | 결과 |
|---|---|
| Infrastructure Check | SUCCESS |
| Phishing Page Display | SUCCESS |
| ZIP Download | SUCCESS |
| SHA-256 검증 | PASS |
| CHEIRON 실행 Procedure | 3 |
| 성공 | 3 |
| 실패 | 0 |

ZIP 다운로드 후 파일이 지정된 경로에 정상 저장되었으며, SHA-256 해시 일치도 확인하였다.

## 8. 안전성 및 제한 사항

- 승인된 로컬 테스트 환경에서만 사용한다.
- 실제 피싱 메일은 발송하지 않는다.
- 사용자 계정정보를 수집하지 않는다.
- ZIP 내부 파일을 실행하지 않는다.
- 악성코드 주입이나 실제 공격 행위는 수행하지 않는다.
- Procedure 4 이후의 동작은 별도 모듈에서 담당한다.
