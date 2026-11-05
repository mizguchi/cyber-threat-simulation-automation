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

- 앞선
