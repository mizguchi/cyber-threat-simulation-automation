# Red Team

레드팀은 APT41 TOUGHPROGRESS 사례를 참고하여 통제된 BAS 실습의 모의 시나리오와 단계별 예상 실행 흔적을 정리했다. 퍼플티밍에서는 별도 실행 환경에서 수집한 Sysmon 및 Calendar API 로그를 블루팀의 Sigma 규칙과 대조하였다.

- [프로젝트 개요](../docs/project-overview.md)
- [Scenario Bootstrap 배포 기록](scenario-bootstrap/README.md)
- [APT41 TOUGHPROGRESS 사례 분석](../docs/apt41-toughprogress-analysis.md)
- [블루팀 탐지 규칙 및 검증 자료](../blue-team/README.md)

실행 성공, 로그 수집 및 규칙 적중은 서로 다른 검증 항목으로 기록한다. 결과를 공유할 때는 사용한 규칙 버전과 로그 시간 범위를 함께 명시한다.
