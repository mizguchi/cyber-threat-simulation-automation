# CHEIRON Procedure 4~7 — 안전한 BAS 시뮬레이션

## 현재 상태

사용자가 제공한 2026-11-06 실행 결과 및 성공 확인에 따라 Procedure 4-7의 로컬 단독 테스트가 성공했다.
테스트 경로는 `%TEMP%\toughprogress_bas_localtest\`였다.
2026-11-06 20:13:02–20:15:39 (한국시간) 사용자 제공 CHEIRON 결과 화면에서 Procedure 1-7 통합 실행을 확인했다. Executed 7, Succeeded 7, Failed 0, Skipped 0, 소요 2분 37초. 이 결과는 사용자 PC BOOK-7NKGUEJ6M0의 해당 실행 환경에 한정된다. 다른 Agent에서는 실행 모듈 배치, Python 및 서버 연결을 다시 확인해야 한다. 탐지 성공이나 실제 Process Hollowing 수행을 뜻하지 않는다.
실제 악성코드 주입, 메모리 쓰기, 실행 이미지 교체, 셸 명령 전달은 수행하지 않는다.

## 파일과 배치

`deploy.cmd`는 Python 파일 4개와 기존 테스트 DLL/Runner를 Agent 계정의
`%TEMP%\toughprogress_bas\`에 복사한다. 기존 Procedure 1~3 파일은 수정하지 않는다.
PS1 파일은 CHEIRON Main에 붙여 넣을 실행 코드이며 자동 가져오기 템플릿이 아니다.
이름, Tactic, Technique 및 Stage 배정은 CHEIRON 화면에서 등록한다. Procedure 4 Main은 py -3, 최종 성공한 5~7 Main은 py -3.12 -u를 사용한다.

Python 3.12와 Python Launcher(`py`)를 동일한 Windows Agent 계정에서 사용할 수 있어야 한다.
이 묶음의 Python 코드에는 외부 라이브러리가 필요하지 않다. DLL Runner에는 Windows .NET 실행 환경이 필요하다.
테스트 DLL/Runner는 기존 프로젝트 파일을 그대로 복사한 것으로, 다운로드 ZIP 안의 실행 파일을 사용하지 않는다.

CMD:

```cmd
cd /d "C:\Users\daseu\daseu\Desktop\ajou_cortis\cheiron_procedures_4_7"
py -3.12 --version
deploy.cmd
```

실제 VM에서는 해당 VM의 저장소 위치로 cd 경로를 바꾼다.
CMD 사용자와 CHEIRON Agent 계정이 다르면 TEMP 경로도 달라진다.
반드시 Agent 계정에서 배치하고 Procedure 1~7을 같은 Victim Agent에서 실행한다.

## 등록 정보

Inspection Template: `[We-Meet] APT41 TOUGHPROGRESS`

| 순서 | Procedure Name | Platform/Role | Tactic / Technique | Main 코드 파일 |
|---|---|---|---|---|
| 4 | ZIP Validate and Extract | Windows / Victim | Stealth / T1140 (등록용 보조 검증 분류) | procedure_4_main.ps1 |
| 5 | Stage2 Safe Simulation | Windows / Victim | Stealth / T1140 (안전한 설정 복원 모사) | procedure_5_main.ps1 |
| 6 | Restore Marker Check | Windows / Victim | Stealth / T1140 (등록용 보조 검증 분류) | procedure_6_main.ps1 |
| 7 | Process Hollowing Simulation | Windows / Victim | Stealth / T1055.012 관련 제한적 생명주기 모사 | procedure_7_main.ps1 |

이 CHEIRON 화면은 Technique 선택이 필수이므로 4와 6은 T1140 관련 보조 검증으로 등록했다. 두 단계 자체의 성공을 복호화 또는 공격 기법 재현 성공으로 해석하지 않는다.
7의 중지 상태 생성·재개만으로 실제 Process Hollowing 탐지 검증 성공을 주장하지 않는다.

Description에 사용할 내용:

4: Procedure 3의 실제 다운로드 결과와 ZIP SHA-256, 내부 경로 및 manifest를 검증한 뒤 실행 없이 압축 해제한다.
5: 검증된 추출 경로에서 안전한 JSON 설정을 복원하고 독립 테스트 DLL의 plus(3,5)=8 결과를 확인한다. rundll32와 주입은 수행하지 않는다.
6: 현재 실행의 DLL/Stage2 마커, 안전 모드, 복원된 설정 2개의 해시 및 파일 시각을 재검증한다.
7: 고정된 시스템 notepad.exe를 중지 상태로 생성한 뒤 재개하고 직접 생성한 프로세스의 종료를 확인한다. 메모리 주입은 수행하지 않는다.

각 Main 파일 내용을 해당 Procedure의 PowerShell Main에 붙여 넣고 3 → 4 → 5 → 6 → 7 순서로 배치한다.
앞 단계 실패 시 다음 단계를 실행하지 않도록 설정한다. Main은 Python의 종료 코드를 그대로 반환한다.
사용자가 제공한 UI에서 Powershell / Timeout 300 / Stdin OFF로 등록하고, 각 Procedure를 해당 Windows Stage에 배정했다. 이후 순서대로 연결하여 템플릿을 저장했다. PS1의 내용 전체를 Main에 붙여 넣는다. notepad 명령은 로컬에서 파일을 여는 용도이며 Main에 넣지 않는다.

## Procedure별 입출력

모든 경로의 기준은 `%TEMP%\toughprogress_bas\`이다.

| 단계 | 입력 | 출력/성공 상태 |
|---|---|---|
| 4 | zip_download_result.json 및 download_path의 ZIP | zip_extract_result.json: success, extracted/, scenario_started.json |
| 5 | zip_extract_result.json, extracted/stage2/, 배치된 테스트 DLL/Runner | dll_loaded.json: success, zip_restore_result.json: restored, payload_restored.json: restored, restored_from_zip/ |
| 6 | 위 결과 및 restored_from_zip/payload_manifest.json | restore_marker_check.json: success, ready_for_next_procedure=true |
| 7 | restore_marker_check.json, payload_restored.json, restored_from_zip/plusinject_sim.json | process_hollowing_completed.json: completed |

Procedure 4는 실제 Procedure 3의 필드 `download_path`, `sha256_verified`, `expected_sha256`, `actual_sha256`을 사용한다.
다운로드 마커는 최근 24시간 이내여야 하며 파일 해시를 다시 계산한다.
이 시간 제한은 캠페인 ID 기반의 완전한 실행 연결을 대신하지 않으며, 최종 Scenario Verification에서 추가 연결 검증이 필요하다.
현재 검증은 소수의 지원된 테스트 ZIP 구성을 허용하고, LNK가 포함된 최종 ZIP도 실행 없이 검사한다.
manifest 외부의 파일은 허용하지 않으며 최종 ZIP은 15개 항목/16개 해시 비교가 정상이다.
기존 LNK 없는 ZIP은 12개 항목/13개 해시 비교가 정상이다. 해시 비교 수에는 Stage2 2개 재검사가 포함된다.

## 통합 실행

1. 같은 Agent 계정에 실행 모듈을 배치한다.
2. 팀원이 준비한 실제 테스트 서버 및 Procedure 1~3을 실행한다.
3. 실제 zip_download_result.json이 생성된 뒤 4 → 5 → 6 → 7을 실행한다.
4. 각 단계 종료 코드 0과 위 출력 상태를 확인한다.
5. CHEIRON 실행 이력/각 마커를 기록한 후 다음 담당자에게 전달한다.

통합 실행에서는 `--local-test`, `--begin`을 사용하지 않는다.
Procedure 4가 실제 다운로드 시각을 시작 기록으로 남긴다. 단독 테스트 마커를 공통 폴더로 복사하지 않는다.
실제 프로세스 재개 뒤 2초 안에 종료되지 않으면 직접 생성한 핸들만 강제 종료하고 cleanup_terminated_child=true로 기록한다.
현대 메모장은 다른 앱 프로세스에 위임할 수 있어 종료 확인은 직접 생성한 PID에 한정된다.

## 종료 및 안전한 재실행

성공은 0, 실패는 0이 아닌 종료 코드다. 결과에는 status/module/timestamp/safe_mode를 기록한다.
이전 추출 폴더는 검증 성공 이후 extracted_previous_*로 보존한다. 자동으로 기존 트리를 삭제하지 않는다.
Procedure 5는 이전 후속 마커를 무효화하고 실패하면 payload_restored.json을 남기지 않는다.
남은 테스트 파일 정리는 별도 Scenario Cleanup 담당 범위다.

## 별도 범위

피싱 페이지, Calendar 클라이언트, Procedure 8 이후 및 실제 CHEIRON UI 조작은 이 묶음에 포함하지 않는다.
LNK는 PDF 표시 보조 파일이며 이 4~7 실행 체인에 필요하지 않다.

## 이번 검증의 제외 범위

Calendar REGISTER–COMMAND–RESULT 및 Procedure 8 이후는 이번 1~7 성공 결과에 포함되지 않는다. Calendar API는 Infrastructure Check의 /health 응답까지만 확인했다. GitHub의 샘플 결과 JSON을 실제 실행 경로에 복사하지 않는다.
