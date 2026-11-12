# 문다슬 담당 Procedure 예상 실행 흔적

아래는 기존 Procedure 4–7(설명상 Bootstrap 포함 순서 5–8)의 구현 코드 기준 예상이다.
탐지 제품에서 모든 API 호출이 기본 로그로 보인다는 뜻이 아니다.
기준 경로는 `%TEMP%\toughprogress_bas\`이며 CHEIRON Agent 계정에 따라 달라진다.

| Procedure | Technique ID | 예상 프로세스·행위 | 주요 생성 파일 | 정리·삭제 | 네트워크 | 성공 확인 |
|---|---|---|---|---|---|---|
| ZIP Validate and Extract | T1140 Deobfuscate/Decode Files or Information (보조 검증 분류) | CheironAgent.exe → powershell.exe → py.exe → python.exe 예상. ZIP/manifest/경로·크기 검증 및 압축 해제. 내부 파일 실행 없음 | zip_extract_result.json, scenario_started.json, extracted/의 패키지 파일 | 기존 extracted는 extracted_previous_*로 이름 변경. JSON 저장 임시 파일 교체 | 모듈 직접 통신 없음 | 종료 0, status=success, safe_mode=true |
| Stage2 Safe Simulation | T1140 Deobfuscate/Decode Files or Information (설정 복원 모사) | PowerShell/Python에서 TestDllRunner.exe 자식 생성, test.dll plus(3,5)=8 확인. JSON 검증·복사. rundll32 미사용 | dll_test_result.json, dll_loaded.json, zip_restore_result.json, payload_restored.json, restored_from_zip/ | 기존 후속 마커 무효화. dll_call_* 임시 폴더 정리. 실패 시 payload_restored.json 제거 | 모듈 직접 통신 없음 | 종료 0, DLL 결과 8, restored, checked_hashes=2, errors=[] |
| Restore Marker Check | T1140 Deobfuscate/Decode Files or Information (후속 검증 분류) | PowerShell/Python에서 마커 상태·모듈·safe_mode와 설정 2개 해시·파일 시각 검사 | restore_marker_check.json | 입력 파일 삭제 없음. 결과 저장 임시 파일 교체 | 모듈 직접 통신 없음 | 종료 0, status=success, hashes_verified=2, ready_for_next_procedure=true |
| Process Hollowing Simulation | T1055.012 Process Injection: Process Hollowing (실제 주입 없는 제한적 모사) | Python에서 시스템 notepad.exe를 CREATE_SUSPENDED로 생성, ResumeThread로 재개. 기존 PID 검색·이름별 종료 없음 | process_hollowing_completed.json | 파일 삭제 없음. 2초 내 종료되지 않으면 직접 생성한 핸들로 종료 요청 | 모듈 직접 통신 없음 | 종료 0, completed, suspended_process_created/process_resumed/process_terminated=true, injection_performed/process_hollowing_performed=false |

예상 부모 관계와 DLL 로드 흔적은 실제 EDR/Sysmon 등 수집 설정에 따라 대조해야 한다.
CREATE_SUSPENDED와 ResumeThread는 일반 프로세스 생성 이벤트만으로 직접 증명되지 않을 수 있다.
메모장의 다른 앱 프로세스 위임은 추적 범위 밖이며 종료 확인은 직접 만든 PID에 한정된다.
이 문서는 예상 흔적이며 새 v0.3의 CHEIRON 실행 결과표가 아니다.
