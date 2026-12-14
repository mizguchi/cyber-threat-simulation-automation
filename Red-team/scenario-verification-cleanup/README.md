# CHEIRON 시나리오 검증 및 정리

APT41 TOUGHPROGRESS 기반 BAS 실습의 마지막 두 단계인 Scenario Verification(Procedure 14)과 Scenario Cleanup(Procedure 15)을 정리한다.

## 파일 구성

| 파일 | 역할 |
| --- | --- |
| `scenario_verification.py` | 이전 단계의 실행 결과와 API 이벤트 흐름 검증 |
| `scenario_cleanup.py` | 지정된 테스트 작업 경로의 임시 산출물 정리 및 결과 기록 |
| [scenario_result.json](examples/scenario_result.json) | 시나리오 검증 결과 예시 |
| [cleanup_result.json](examples/cleanup_result.json) | 정리 대상 점검 결과 예시 |

## 검증 항목

- 앞선 13개 Procedure의 JSON 결과 파일과 실행 상태, 모듈명 및 `safe_mode` 값
- 시나리오 시작 시각과 단계별 기록 시각의 순서, 파일 처리 단계 간 경로 일치 여부
- 에이전트·명령 식별자의 일관성과 자체 Calendar API의 등록 → 명령 전달 → 결과 접수 흐름

통합 검증에서는 시작 시각 기록과 단계별 결과의 순서, 그리고 API 환경 설정이 검증 결과에 영향을 준다는 점을 확인하였다.

## 통합 테스트 기록

예시 JSON의 기록을 기준으로 정리하였다.

| 항목 | 결과 |
| --- | --- |
| Scenario Verification | 성공, Procedure 13개 확인, Calendar API 이벤트 39개, 오류 0건 |
| Scenario Cleanup | 정리 대상 점검 성공, 삭제된 파일 및 디렉터리 0개, 종료된 테스트 프로세스 0개, 오류 0건 |

Cleanup의 통합 검증 범위는 실제 삭제 없이 정리 대상을 확인하는 dry-run이다. 실제 파일 삭제와 테스트 프로세스 종료는 추가 검증 항목이다. 시나리오 결과와 Cleanup 결과는 최종 검증 증거로 보존한다.
