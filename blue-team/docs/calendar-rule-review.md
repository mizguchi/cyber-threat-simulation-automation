# Calendar API 룰 조건 검토

## 분석 자료

2026-11-10 실습 구간에서 추출한 Calendar API 이벤트 10건을 분석했다.
이번 작업은 로그 필드와 룰 조건을 직접 비교한 것이며,
Sigma 실행 엔진을 통한 검증은 수행하지 않았다.

## A룰 조건 비교

| 룰 | 조건 | 일치 건수 |
|---|---|---:|
| A01 | REGISTER / registered | 1 |
| A02 | COMMAND / delivered | 3 |
| A03 | RESULT / completed / duplicate=False | 3 |

명령 생성 상태인 COMMAND / pending 3건은 위 조건에서 제외된다.
duplicate는 원본 로그의 문자열 False를 기준으로 비교했다.

## C01 부분 조건 비교

같은 agent_id와 command_id를 가진 명령 전달 및 결과 접수 3쌍을 확인했다.

| 명령 ID 앞부분 | 전달부터 결과 접수까지 |
|---|---:|
| 6869280e | 49.854초 |
| 91d238e0 | 49.906초 |
| 07108b51 | 50.477초 |

세 쌍 모두 전달 이후 결과가 접수됐으며 간격은 5분 이내였다.

## 한계 및 후속 작업

- 원본 로그에는 C01의 그룹 필드 Computer가 없다.
- 수집 과정에서 확인 가능한 서버 식별 정보를 추가하고 매핑해야 한다.
- 현재 C01 전체 조건의 검증 완료로 판단하지 않는다.
- A01~A03도 Sigma 엔진 실행 검증은 미수행 상태다.
- 이 룰은 실습용 Calendar API 이벤트를 대상으로 한다.
- 실제 Google Calendar C2 탐지 성능을 입증하지 않는다.
- 원본 로그는 저장소에 포함하지 않는다.
## 후속 확인: 서버 식별 정보 보완 및 조건 재현

부트스트랩 코드에서 로컬 API 프로세스를 실행하고 stdout/stderr를
파일로 저장하는 구성을 확인했다.

원본 로그는 보존하고 분석용 JSONL에 다음 수집 메타데이터를 추가했다.

- Computer: 로그 생성 서버의 컴퓨터 이름
- ComputerSource: collector_local_host
- SourceFile: 분석에 사용한 원본 이벤트 파일 경로

Computer는 원본 API 이벤트에 존재했던 값이 아니라
로그 출처를 바탕으로 수집 단계에서 보완한 값이다.
다른 서버에서 가져온 로그에는 분석 PC의 이름을 넣어서는 안 된다.

### C01 조건 재현 결과

PowerShell로 같은 Computer, agent_id, command_id를 가진
COMMAND/delivered와 RESULT/completed/duplicate=False를 연결했다.

| 명령 ID 앞부분 | 시간 간격 | 전달 이후 5분 이내 |
|---|---:|---|
| 6869280e | 49.854초 | True |
| 91d238e0 | 49.906초 | True |
| 07108b51 | 50.477초 | True |

### 현재 검증 상태

- 원본 로그에서는 Computer가 없어 C01 전체 조건 비교가 불가능했다.
- 메타데이터를 보완한 분석용 로그에서는 조건에 맞는 3쌍을 확인했다.
- 이번 결과는 PowerShell로 조건을 재현한 비교 검사다.
- Sigma 상관분석 엔진의 변환·실행 검증은 수행하지 않았다.
- 다른 서버·명령, 역순 이벤트, 5분 초과 사례의 비적중 검사는 미수행이다.
- 실제 Google Calendar C2 탐지 성능을 입증하지 않는다.