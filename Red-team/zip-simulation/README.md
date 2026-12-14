# ZIP 기반 Stage2 복원 BAS 시뮬레이션

## 폴더 역할

이 폴더는 문다슬 담당의 안전한 ZIP 제작·검증과 Stage2 설정 복원 개발 자료를 보관한다.
CHEIRON에서 사용하는 실행 코드 4개는 `../cheiron-stage-simulation/runtime/`에서 관리한다.
Bootstrap 제작·서버 설정·다른 담당자의 Procedure 변경은 이 정리 범위에 포함하지 않는다.

## 파일 구성

| 파일 | 역할 |
|---|---|
| build_test_zip.py | PDF, JPG 이미지 5개, 안전한 JSON 2개와 manifest로 기본 tests/test_package.zip 생성 |
| build_integrated_zip.py | 기본 ZIP에 Stage2 설정 2개와 manifest를 추가해 tests/출경세관신고목록.zip 생성 |
| validate_test_zip.py | 기본 ZIP 구조·경로·파일 해시 검증 |
| validate_integrated_zip.py | 기존 통합 ZIP의 필수 파일·manifest·설정 안전 모드 검증 |
| prepare_stage2.py | TEMP 작업 폴더에 안전한 Stage2 JSON 설정과 payload_manifest.json 생성 |
| validate_stage2.py | 준비한 Stage2 설정의 해시와 safe_mode 검증 |
| restore_stage2_sim.py | 별도 Base64 설정 복원 실험. 실행 코드가 아닌 JSON 사용 |
| restore_from_zip_sim.py | 통합 ZIP의 설정 파일을 검증한 뒤 restored_from_zip에 복원 |
| finalize_zip_restore.py | ZIP 복원 결과와 설정 해시를 재확인해 최종 복원 마커 생성 |
| create_test_images.py | Pillow로 실제 JPEG 테스트 이미지 5개 생성 |
| TestDll.cs | 두 정수를 더하는 무해한 테스트 DLL 소스 |
| TestDllRunner.cs | test.dll의 plus(3,5)를 호출하고 결과 8을 기록하는 독립 Runner 소스 |
| test.dll, TestDllRunner.exe | 기존 독립 DLL 테스트 및 run_bas_simulation.py에 필요한 실행 파일 |
| create_dll_marker.py | DLL 테스트 결과를 확인하고 dll_loaded.json 생성 |
| test_stage2_encryption.py | Fernet 기반 JSON 암호화·복호화의 별도 실험 |
| create_restore_marker.py | 별도 Base64 복원 실험 결과로 개발용 마커 생성 |
| run_bas_simulation.py | 기존 독립 DLL·암호화 실험·ZIP 복원 개발 흐름 실행 |
| prepare_local_zip_test.py | 실제 다운로드와 구분된 단독 테스트 입력 준비 |
| 신고물품목록_실습.lnk | PDF만 여는 보조 실습 파일. ZIP 제작·검증에 필수 아님 |
| tests/ | 기본·통합 테스트 ZIP 등 입력/패키지 자료 |

기존 중복 CHEIRON 실행 코드 4개와 run_plusinject_sim.cmd는 이 폴더에서 제거했다.
ZIP 개발 harness가 사용하는 test.dll과 TestDllRunner.exe, C# 소스는 유지했다.

## 실행 환경

Windows, Python 3 및 독립 Runner용 .NET 실행 환경을 사용한다.
이미지 생성과 독립 암호화 실험에는 각각 Pillow와 cryptography가 필요하다.

```cmd
cd /d "C:\Users\daseu\daseu\Desktop\ajou_cortis\zip-simulation"
py -3.12 -m pip install Pillow cryptography
```

다른 PC에서는 저장소 위치에 맞게 cd 경로를 바꾼다.
Python -O 옵션은 사용하지 않는다. 기존 개발 도구 일부가 assert 검증을 사용한다.

## ZIP 제작 순서

이 명령들은 저장소의 tests/test_package.zip 및 tests/출경세관신고목록.zip을 다시 생성한다.
배포 중인 패키지를 유지해야 한다면 별도 작업 사본에서 실행한다.

```cmd
py -3.12 create_test_images.py
py -3.12 build_test_zip.py
py -3.12 validate_test_zip.py
py -3.12 prepare_stage2.py
py -3.12 validate_stage2.py
py -3.12 build_integrated_zip.py
py -3.12 validate_integrated_zip.py
```

prepare_stage2.py의 설정 위치는 `%TEMP%\toughprogress_bas\stage2\`이다.
build_integrated_zip.py는 그 설정을 읽어 tests/출경세관신고목록.zip에 포함한다.

## ZIP 기반 설정 복원 개발 테스트

```cmd
py -3.12 restore_from_zip_sim.py
py -3.12 finalize_zip_restore.py
```

검증할 결과:

- `%TEMP%\toughprogress_bas\zip_restore_result.json`: status=restored, checked_hashes=2, errors=[]
- `%TEMP%\toughprogress_bas\payload_restored.json`: status=restored, safe_mode=true
- `%TEMP%\toughprogress_bas\restored_from_zip\`: 설정 2개 및 manifest

실패 시 후속 단계를 실행하지 않는다. 기존 개발 스크립트 일부는 실패를 출력한 뒤에도
종료 코드가 0일 수 있으므로 결과 JSON의 상태와 errors를 확인한다.
CHEIRON 통합용의 정상 종료 코드 처리는 별도 runtime 모듈을 기준으로 한다.

## DLL 및 암호화 실험

```cmd
TestDllRunner.exe
py -3.12 create_dll_marker.py
py -3.12 test_stage2_encryption.py
```

또는 기존 전체 개발 테스트를 실행한다.

```cmd
py -3.12 run_bas_simulation.py
```

test.dll은 .NET DLL이며 rundll32용 네이티브 DLL이 아니다.
DLL 호출은 두 정수의 덧셈만 수행하며 실제 악성코드 주입은 하지 않는다.
독립 암호화 실험은 통합 ZIP의 JSON 복원과 별도다.
통합 ZIP 복원에서는 이미 JSON인 설정을 검증·저장한다.
create_restore_marker.py의 개발용 마커는 ZIP 통합 마커와 모듈 정보가 다르므로 혼용하지 않는다.

## ZIP 버전 및 파일 형식

- tests/test_package.zip: 기본 ZIP. manifest 포함 9개 항목
- tests/출경세관신고목록.zip: 기존 통합 ZIP. manifest 포함 12개 항목
- tests/출경세관신고목록_최종실습.zip: PDF 열기 보조 LNK·CMD·설명이 추가된 배포 실습 버전. 15개 항목
- tests/integrated_test_package.zip: 과거 개발 참고 패키지. 현재 기본 통합 빌드 출력은 아님

기본 ZIP에는 manifest 검증 대상 8개, 기존 통합 ZIP에는 11개가 있다.
통합 validator의 해시 비교는 Stage2 2개 재검사를 포함해 13건이다.
최종 실습 ZIP을 runtime validator로 검사하면 14개+2개로 16건이다.
이 숫자는 현재 코드/파일 구성 기준이며 설정 변경 시 실제 결과를 사용한다.

image/6.json과 image/7.json은 안전한 데이터이므로 JPG로 이름을 바꾸지 않는다.
Stage2 plusinject_sim.json과 toughprogress_config.json도 실행 파일이 아닌 설정이다.
기존 build_integrated_zip.py는 LNK 없는 통합 ZIP을 생성한다.
최종 실습 ZIP의 LNK는 C:\BAS\toughprogress_bas\decoy.pdf를 여는 고정 경로 보조 파일이며,
다운로드·DLL 호출·Stage2 복원을 자동 실행하지 않는다.

패키지를 다시 만들면 SHA-256이 달라질 수 있다. 기존 해시를 재사용하지 말고
배포한 ZIP의 해시와 CHEIRON EXPECTED_ZIP_SHA256을 일치시킨다.

## CHEIRON 실행 코드와 구분

CHEIRON ZIP 검증·Stage2·마커 확인·프로세스 시뮬레이션 실행 파일은
[cheiron-stage-simulation/runtime](../cheiron-stage-simulation/runtime/)을 사용한다.
해당 폴더의 README와 Main을 기준으로 배치한다.
이 개발 폴더의 run_bas_simulation.py는 실제 다운로드 결과를 입력으로 하는 Procedure 5를 대체하지 않는다.

## 저장소에서 제외할 자료

실행 결과 JSON, DB, 로그, 캐시, 가상환경, 과거 압축 해제 폴더,
tests/encryption_demo/ 산출물은 커밋하지 않는다.
설정·manifest JSON과 ZIP 안의 필수 JSON을 일괄 삭제하지 않는다.
ZIP 패키지와 C# 소스·필수 테스트 실행 파일은 역할에 맞게 유지한다.

## 검증 기록

기존 CHEIRON 1–7 성공은 2026-11-06 실행 결과이며, 폴더 정리 이후 검증과 구분한다.
이번 변경은 zip-simulation 폴더 정리 전용이며 Bootstrap 재패키징 작업을 포함하지 않는다.

### 이번 ZIP 정리 검증

2026-11-12 별도 작업 사본과 전용 TEMP에서 다음을 확인했다.

- 기본 ZIP 생성·검증 성공
- Stage2 설정 생성·해시 검증 성공
- 통합 ZIP 생성·내부 manifest 검증 성공
- ZIP 기반 설정 복원·최종 마커 생성 성공
- 실제 안전한 DLL 덧셈 호출과 DLL 마커 생성 성공
- 내부 JSON을 변조한 ZIP이 검증 실패로 판정됨

테스트 중 build_integrated_zip.py의 출력명이 검증·복원 코드와 달랐던 문제를 수정했다.
출력은 tests/출경세관신고목록.zip으로 통일했다.
Pillow 이미지 재생성과 독립 cryptography 실험은 이번 정리 검증에서 재실행하지 않았다.
기존 검증된 JPEG 입력을 사용했으며 실제 배포 ZIP과 사용자 공통 TEMP는 변경하지 않았다.
