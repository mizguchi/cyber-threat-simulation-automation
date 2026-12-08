# Red team 안전한 BAS 시뮬레이션

APT41 TOUGHPROGRESS 사례를 참고한 안전한 모의 시나리오의 레드팀 코드를 정리한다.
이번 이동 범위는 문다슬 담당 ZIP 개발 도구와 CHEIRON 실행 모듈이다.
다른 담당자의 폴더와 블루팀 코드는 이동하지 않았다.

## 현재 구조

```text
Red-team/
├─ README.md
├─ zip-simulation/          ZIP 제작과 검증, Stage2 개발 도구
└─ cheiron-procedures/
   ├─ README.md
   ├─ deploy_4_7.cmd        담당 실행 파일을 Agent 계정 TEMP에 복사
   ├─ main/                CHEIRON PowerShell Main
   └─ runtime/             담당 Python 4개와 테스트 DLL 및 Runner
```

저장소 루트의 `.gitignore`를 공통으로 사용한다.
캐시, 환경파일, 실행 DB와 로그를 커밋하지 않는다.
실행 결과 JSON과 필수 설정 및 manifest JSON은 구분한다.
tests의 ZIP은 검증 입력으로 사용하는 테스트 패키지이므로 유지한다.

## 담당 실행 파일 배치

저장소 루트의 CMD에서 실행한다.

```cmd
Red-team\cheiron-procedures\deploy_4_7.cmd
```

Agent와 같은 Windows 계정에서 실행해야 한다.
실제 실행 경로 `%TEMP%\toughprogress_bas\`는 변경하지 않았다.
서버 시작과 전체 시나리오 실행은 이 명령의 범위 밖이다.

## 팀 전체 정리 시 확인할 항목

피싱 웹페이지, Calendar API, 다른 담당자의 Procedure와 Bootstrap 소스는
각 담당자가 함께 정리한 뒤 전체 배포 경로를 맞춘다.
이 문서는 아직 없는 통합 폴더나 Bootstrap 제작 코드를 있다고 가정하지 않는다.

루트 `cheiron_procedures_4_7/`는 기존 배포와 Bootstrap 참조 여부를 확인할 때까지 보존한다.
기존 Bootstrap pyz의 내용은 이번 소스 이동만으로 갱신되지 않는다.
루트 `cheiron-procedures/`와 `zip-simulation/`을 참조하는 외부 제작 코드가 있으면
각각 `Red-team/cheiron-procedures/`, `Red-team/zip-simulation/`으로 반영한 뒤 재빌드 및 실행 검증한다.

이번 변경은 저장소 공개 전환을 포함하지 않는다.
공개 전에는 토큰, 개인 경로, 사용자 및 호스트 식별정보와 과거 커밋 이력을 별도로 확인한다.
