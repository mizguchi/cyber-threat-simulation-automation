# CHEIRON 실행 모듈 — ZIP 검증 및 Stage2 시뮬레이션

## 담당 범위

이 폴더의 문다슬 담당 모듈은 ZIP 검증·압축 해제, 테스트 DLL 호출·JSON 설정 복원,
복원 결과 확인, 실제 주입 없는 프로세스 중지 상태 생성·재개를 수행한다.
기존 번호는 Procedure 4–7이며 Bootstrap 추가 후 설명 순서에서는 5–8에 해당한다.
파일명 procedure_4_main.ps1 등은 기존 번호를 유지한다.
다른 담당자의 런타임 파일은 팀 전체 구조 정리 시 runtime에 합친다.

## 파일 구조

```text
cheiron-procedures/
├─ README.md
├─ deploy_4_7.cmd
├─ main/
│  ├─ procedure_4_main.ps1
│  ├─ procedure_5_main.ps1
│  ├─ procedure_6_main.ps1
│  └─ procedure_7_main.ps1
└─ runtime/
   ├─ zip_validate_extract.py
   ├─ stage2_safe_simulation.py
   ├─ restore_marker_check.py
   ├─ plusinject_sim.py
   ├─ TestDllRunner.exe
   └─ test.dll
```

Python 4개는 서로 import하므로 같은 runtime 폴더에 둔다.
DLL과 Runner도 stage2_safe_simulation.py 옆에 둔다.

## 실행 환경 및 배치

Windows, Python 3.12, Python Launcher(py), 테스트 Runner에 필요한 .NET 실행 환경을 사용한다.
아래 명령은 저장소 루트에서 CMD로 실행한다.

```cmd
py -3.12 --version
cheiron-procedures\deploy_4_7.cmd
```

deploy_4_7.cmd는 runtime의 6개 파일을 `%TEMP%\toughprogress_bas\`에 복사한다.
CHEIRON Agent와 같은 Windows 계정에서 실행한다.
다른 계정이나 PC에 자동 배치되는 것은 아니다. 실제 실행 경로는 저장소 재구성과 관계없이 유지한다.
이 배치 파일은 서버나 Procedure 1–3을 실행하지 않는다.

## CHEIRON Main

main의 PS1 파일 내용 전체를 해당 Procedure의 Powershell Main에 붙여 넣는다.
메모장으로 파일을 여는 notepad 명령을 Main에 넣지 않는다.
Timeout 300초, Stdin OFF. 다음 단계가 결과를 사용하므로 Cleanup은 비워 둔다.
각 Procedure를 Windows Stage에 배정하고 순서대로 연결한다.
Main 파일은 자동 가져오기 템플릿이 아니다.

| Main 파일 | Procedure | Python 실행 |
|---|---|---|
| procedure_4_main.ps1 | ZIP Validate and Extract | py -3 |
| procedure_5_main.ps1 | Stage2 Safe Simulation | py -3.12 -u |
| procedure_6_main.ps1 | Restore Marker Check | py -3.12 -u |
| procedure_7_main.ps1 | Process Hollowing Simulation | py -3.12 -u, --safe-mode |

통합 실행에서는 --local-test, --begin을 추가하지 않는다.
같은 Victim Agent에서 이전 다운로드 단계와 연속 실행해야 한다.

## 입출력 및 역할

공통 경로: `%TEMP%\toughprogress_bas\`

| 모듈 | 주요 입력 | 출력 및 성공 기준 |
|---|---|---|
| zip_validate_extract.py | zip_download_result.json 및 download_path의 실제 ZIP | zip_extract_result.json: success, extracted/, scenario_started.json |
| stage2_safe_simulation.py | zip_extract_result.json, extracted/stage2의 설정·manifest, 테스트 DLL/Runner | dll_loaded.json: success, zip_restore_result.json: restored, payload_restored.json: restored, restored_from_zip/ |
| restore_marker_check.py | DLL·복원 결과, 복원 설정 및 manifest, 실행 시작 시각 | restore_marker_check.json: success, hashes_verified=2, ready_for_next_procedure=true |
| plusinject_sim.py | 검증 마커, 복원 마커, plusinject_sim.json | process_hollowing_completed.json: completed, suspended_process_created=true, process_resumed=true, process_terminated=true |

모든 단계는 성공 시 종료 코드 0, 실패 시 0이 아닌 값을 반환한다.
결과 JSON에는 status, module, timestamp, safe_mode를 기록한다.
결과 JSON은 실행 PC에서 새로 생성하며 GitHub에 올라간 다른 실행의 결과를 복사하지 않는다.

ZIP 다운로드 마커의 실제 필드는 download_path, sha256_verified, expected_sha256, actual_sha256이다.
검증 단계에서 해시를 다시 계산한다. 결과는 최근 24시간 이내여야 한다.
이 신선도 검사는 완전한 campaign/run ID 검증을 대체하지 않는다.
최종 실습 ZIP 기준 항목 15개, manifest와 Stage2 재검사를 합해 해시 비교 16건이다.
기존 LNK 없는 ZIP은 항목 12개, 해시 비교 13건이다.
기존 extracted 폴더는 extracted_previous_*로 보존하며 자동 삭제하지 않는다.

## 안전한 시뮬레이션의 범위

- test.dll의 plus(3,5)=8을 별도 TestDllRunner.exe로 확인한다.
- rundll32.exe로 위장 DLL을 실행하지 않는다.
- Stage2는 이미 JSON인 설정을 검증·복사한다. 통합 모듈에서 악성 실행 코드를 복호화하지 않는다.
- 시스템 notepad.exe를 CREATE_SUSPENDED로 생성한 뒤 ResumeThread로 재개한다.
- 메모리 쓰기, 실제 주입, 실행 이미지 교체는 하지 않는다.
- 재개 후 2초 이내 종료하지 않으면 직접 만든 프로세스 핸들로 종료를 요청한다.
- 강제 종료는 cleanup_terminated_child로 기록하며, 정상 종료와 구분한다.
- 현대 메모장은 실행을 다른 앱 프로세스에 위임할 수 있어 종료 확인은 직접 생성한 PID에 한정된다.

T1140은 ZIP/설정 복원과 관련된 보조 분류로 사용했다.
검증만 수행하는 단계의 성공을 실제 복호화 행위 성공으로 해석하지 않는다.
T1055.012는 제한적 생명주기 시뮬레이션 분류다. 실제 hollowing이나 탐지 성공을 뜻하지 않는다.

## 확인한 검증 결과

기존 구조에서 2026-11-06 20:13:02–20:15:39 한국시간 CHEIRON 결과:
Executed 7, Succeeded 7, Failed 0, Skipped 0, 소요 2분 37초.
해당 검증 PC는 BOOK-7NKGUEJ6M0이었다.

2026-11-10 촬영 영상에서는 Bootstrap과 Calendar 흐름을 포함한
전체 Procedure 23개 성공, 실패 0개 결과를 확인했다.
이 관측 결과가 이번 저장소 재배치 후의 재검증을 대신하지는 않는다.

이번 정리는 실행 파일의 저장소 위치를 runtime으로 모으는 작업이다.
실제 공통 실행 경로는 유지한다. 새 배치 스크립트 실행 및 CHEIRON 재검증을 구분해 기록한다.

## 정리 이후 경로와 Bootstrap

실행 코드와 테스트 DLL/Runner는 runtime 한 곳에서 관리한다.
기존 cheiron_procedures_4_7에는 이전 경로 사용자를 위한 배치/Main 연결 파일과 안내만 남겼다.
CHEIRON Main에 복사할 내용은 반드시 새 main/ 파일을 사용한다.
zip-simulation의 제작 소스·개발 도구는 유지하고 중복 실행 파일 6개는 제거했다.
기존 개발 harness와 실행 CMD도 새 runtime 경로를 사용하도록 수정했다.

실행됐던 Bootstrap의 진입점은 scenario-bootstrap/__main__.py에 복구했다.
재패키징 도구는 새 runtime을 반영하고 manifest를 갱신한다. 상세는 [Bootstrap README](../scenario-bootstrap/README.md)를 참조한다.
기존 배포 pyz와 CHEIRON 첨부물은 자동 교체되지 않는다. 새 패키지의 통합 재실행 결과는 별도 기록한다.

.env, SQLite 실행 DB, 캐시, 로그, 실행 결과 JSON, 과거 추출 폴더는 커밋하지 않는다.
설정·manifest JSON과 테스트 소스/필수 실행 파일은 구분해 보관한다.

## 예상 실행 흔적

[담당 Procedure 실행 흔적표](../docs/daseul-procedure-artifacts.md)를 참고한다.
