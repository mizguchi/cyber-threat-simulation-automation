# 사이버 위협 시뮬레이션 자동화

**2026학년도 2학기 아주대학교 파란학기제 기업제안 프로그램 · 제안 6번**

| 항목 | 내용 |
| --- | --- |
| 연계 기업 | 주식회사 쏘마 |
| 분야 | APT 위협 시뮬레이션 |
| 지도교수 | 곽진 교수 · 사이버보안학과 |
| 기업 멘토 | 노용환 전무이사 · 주식회사 쏘마 |
| 학점 | 3학점 |

## 프로젝트 목표

기업 제안 과제의 목표는 상용 BAS(Breach and Attack Simulation) 솔루션을 활용해 APT 사례의 단계별 행위를 모의하고, 관찰한 흔적을 바탕으로 각 기법에 대한 탐지 전략을 수립하는 것이다. 본 팀은 **APT41 TOUGHPROGRESS**를 분석 사례로 선정하고, CHEIRON으로 통제된 모의 시나리오를 실행하였다. Windows Sysmon과 자체 Calendar API에서 수집한 로그를 활용하여 시나리오의 각 단계가 어떤 탐지 근거로 이어지는지 검증하였다.

## 수행 내용

- **사례 분석과 시나리오 설계:** 공개된 사례를 분석하고 MITRE ATT&CK을 기준으로 단계별 행위와 예상 실행 흔적을 정리하였다.
- **레드팀:** CHEIRON Procedure로 모의 시나리오를 구성하고, 예상 프로세스·파일·로그 필드와 성공 확인 기준을 문서화하였다.
- **블루팀:** 행위 기반 H룰 4개, 모듈 실행 확인용 L룰 16개, API 이벤트 A룰 3개, 상관분석 C룰 1개로 구성된 Sigma 규칙 24개를 작성하고 검증하였다.
- **퍼플티밍:** 레드팀의 별도 실행 로그에도 기존 규칙을 적용하였다. Sysmon의 적중 차이를 Python 실행 파일명과 로그 내보내기 범위에서 확인하였다. 두 요인을 반영한 확인용 재검사에서 H룰 5건과 L룰 48건이 블루팀 기준과 일치하였다.
- **후속 실험:** 원본에서 적중한 L룰 이벤트 25건의 스크립트명만 바꾼 합성 로그에서는 적중이 0건이었다. 새 이름을 명시한 확인용 룰에서는 기존 이름과 새 이름이 각각 25건 적중했고, 시험한 유사 이름 두 유형은 각각 0건 적중하였다.

## 저장소 구조

```text
.
├─ README.md
├─ .gitignore
├─ blue-team/                            # Sigma 규칙과 검증 자료
├─ docs/                                 # 프로젝트 개요와 APT41 사례 분석
└─ Red-team/
   ├─ README.md
   ├─ calendar_api/
   ├─ cheiron-host-and-calendar/
   ├─ cheiron-infrastructure-and-download/
   ├─ cheiron-stage-simulation/
   ├─ phishing-web/
   ├─ scenario-bootstrap/
   ├─ scenario-verification-cleanup/
   ├─ toughprogress-client/
   └─ zip-simulation/
```

## 관련 문서

- [프로젝트 개요](docs/project-overview.md)
- [APT41 TOUGHPROGRESS 사례 분석](docs/apt41-toughprogress-analysis.md)
- [레드팀 자료](Red-team/README.md)
- [블루팀 탐지 규칙 및 검증 자료](blue-team/README.md)

과제 정보와 목표는 아주대학교 「2026-2학기 파란학기제 기업제안 프로그램 세부내용」 제안 6번(22~25쪽)을 참고하였다.
