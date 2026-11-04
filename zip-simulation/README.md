# ZIP 기반 Stage2 복원 BAS 시뮬레이션

## 1. 프로젝트 개요

본 프로젝트는 APT 공격 시나리오의 초기 전달 및 Stage2 복원 과정을 안전하게 재현하기 위한 BAS(Breach and Attack Simulation) 실습이다.

원본 시나리오는 PDF 파일로 위장한 Windows LNK 파일, DLL 실행, 암호화된 Stage2 데이터 복원, 무결성 검증, 후속 모듈 실행 준비로 구성된다.

본 구현에서는 실제 악성 행위를 수행하지 않도록 새로운 테스트 DLL을 직접 제작하고, 정상적인 DLL 호출 및 Python 기반 복원 시뮬레이션으로 주요 기능을 대체하였다.

이를 통해 DLL 함수 호출, 실행 결과 기록, 설정 데이터 암호화·복호화, SHA-256 무결성 검증, `safe_mode` 확인, 후속 모듈 연동용 마커 생성까지 검증하였다.

## 2. 구현 목표

이번 주 구현 목표는 다음과 같다.

1. PDF로 위장한 LNK 전달 시나리오 및 디코이 PDF 표시 재현
2. DLL의 `plus` 함수 실행 및 실행 결과 기록
3. Stage2 설정 데이터 암호화·복호화 및 복원
4. 복원 파일의 SHA-256 무결성 및 `safe_mode` 검증
5. `dll_loaded.json`, `payload_restored.json` 생성
6. 후속 CHEIRON 및 PLUSINJECT 시뮬레이션 연동을 위한 실행 결과 제공

실제 공격용 DLL 로딩이나 프로세스 인젝션은 수행하지 않으며, 실행 결과를 확인할 수 있는 안전한 시뮬레이션 방식으로 구현하였다.

## 3. 원본 시나리오와 시뮬레이션 구현 방식

| 원본 시나리오 | 시뮬레이션 구현 방식 | 상태 |
|---|---|---|
| PDF 위장 LNK 실행 및 디코이 표시 | 정상 PDF를 여는 테스트용 LNK와 CMD 실행 파일 제작 | 디코이 표시 구현 완료 |
| LNK 내부에서 `rundll32.exe` 호출 | 별도 `TestDllRunner.exe`로 테스트 DLL 실행 | 대체 시뮬레이션 완료 |
| `7.jpg`에 포함된 DLL의 `plus` 실행 | 새로 제작한 `test.dll`의 `plus()` 호출 | 구현 완료 |
| DLL 로딩 결과 기록 | `dll_loaded.json` 생성 | 구현 완료 |
| `6.jpg` 암호화 데이터 복호화 | 안전한 JSON 설정 데이터의 암호화·복호화 테스트 | 대체 시뮬레이션 완료 |
| Stage2 설정 파일 복원 | ZIP에서 설정 파일 추출 및 복원 | 구현 완료 |
| SHA-256 및 `safe_mode` 검증 | Python 검증 로직 적용 | 구현 완료 |
| 최종 복원 마커 생성 | `payload_restored.json` 생성 | 구현 완료 |

**참고:** `rundll32.exe`를 통한 JPG 위장 DLL 로딩과 DLL 내부 복호화는 실제로 실행하지 않았다. 해당 기능의 목적을 독립 DLL 테스트 및 안전한 데이터 복원 시뮬레이션으로 대체하였다.

## 4. 프로젝트 구성

주요 파일 및 역할은 다음과 같다.

| 파일 | 역할 |
|---|---|
| `README.md` | 프로젝트 설명 및 실행 방법 |
| `TestDll.cs` | `plus()` 함수를 포함한 테스트 DLL 소스 |
| `test.dll` | C#으로 제작한 테스트 DLL |
| `TestDllRunner.cs` | DLL 호출 테스트 실행 프로그램 소스 |
| `TestDllRunner.exe` | DLL 호출 테스트 실행 프로그램 |
| `create_dll_marker.py` | DLL 실행 검증 마커 생성 |
| `test_stage2_encryption.py` | Stage2 JSON 암호화·복호화 검증 |
| `run_bas_simulation.py` | 전체 시뮬레이션 통합 실행 |
| `create_test_images.py` | 테스트용 JPEG 이미지 생성 |
| `build_test_zip.py` | 기본 테스트 ZIP 생성 |
| `build_integrated_zip.py` | Stage2 설정 파일을 포함한 통합 ZIP 생성 |
| `validate_test_zip.py` | 기본 ZIP 검증 |
| `validate_integrated_zip.py` | 통합 ZIP 무결성 검증 |
| `prepare_stage2.py` | 안전한 Stage2 설정 파일 준비 |
| `validate_stage2.py` | Stage2 설정 및 무결성 검증 |
| `restore_stage2_sim.py` | Stage2 복원 시뮬레이션 |
| `restore_from_zip_sim.py` | ZIP 기반 Stage2 설정 파일 복원 |
| `finalize_zip_restore.py` | 최종 복원 마커 생성 |
| `create_restore_marker.py` | 복원 상태 기록용 마커 생성 |
| `create_safe_lnk.py` | 정상 PDF를 여는 테스트용 LNK 생성 |
| `출경세관신고목록.zip` | 최종 통합 테스트 ZIP |
| `신고물품목록_실습.lnk` | 디코이 PDF 열기 실습용 바로가기 |

일부 테스트 파일은 `tests/` 디렉터리에 저장된다.

## 5. DLL 제작 및 실행 검증

### 5.1 테스트 DLL 제작

Windows 환경에서 C#을 사용하여 `test.dll`을 제작하였다.

DLL에는 두 정수를 전달받아 합계를 반환하는 `plus()` 함수가 포함되어 있다.

```csharp
public class TestDll
{
    public static int plus(int a, int b)
    {
        return a + b;
    }
}
```

본 DLL은 .NET DLL이며, 네이티브 `rundll32.exe` 호출용 DLL이 아니다.

### 5.2 DLL 호출

`TestDllRunner.exe`를 이용하여 다음 함수를 호출하였다.

```text
plus(3, 5)
```

실행 결과:

```text
DLL plus(3, 5) 결과: 8
[SUCCESS] DLL 호출 성공
```

함수 호출이 성공하면 `%TEMP%\toughprogress_bas\dll_test_result.json`에 결과를 기록한다.

### 5.3 DLL 실행 마커

`create_dll_marker.py`는 독립 DLL 테스트 결과를 검증하고 다음 파일을 생성한다.

```text
%TEMP%\toughprogress_bas\dll_loaded.json
```

주요 기록 항목:

```json
{
  "status": "success",
  "module": "TEST_DLL",
  "function": "plus",
  "execution_mode": "independent_test",
  "loader": "TestDllRunner.exe",
  "rundll32_loaded": false,
  "safe_mode": true
}
```

실제 생성 파일에는 실행 시각을 나타내는 `timestamp`도 포함된다.

이 마커는 **독립 테스트 DLL 호출 성공**을 의미하며, `rundll32.exe` 실행 여부와 구분된다.

## 6. Stage2 설정 데이터 암호화·복호화

### 6.1 구현 방식

Stage2 복원 과정을 안전하게 검증하기 위해 실행 코드가 아닌 JSON 설정 데이터를 사용하였다.

설정 데이터 예시:

```json
{
  "module": "PLUSINJECT_SIMULATION",
  "safe_mode": true,
  "execution_mode": "simulation",
  "process_injection": false
}
```

Python `cryptography` 라이브러리의 Fernet 암호화를 이용하여 JSON 데이터를 암호화한 뒤 복호화하였다.

### 6.2 검증 과정

1. 안전한 Stage2 JSON 데이터 준비
2. Fernet 암호화 키 생성
3. JSON 데이터 암호화
4. 암호화 데이터 복호화
5. 원본과 복호화 결과의 SHA-256 비교
6. `safe_mode` 및 `process_injection` 값 확인

테스트 결과:

```text
[SUCCESS] Stage2 설정 데이터 암호화 및 복호화 완료
[SUCCESS] SHA-256 무결성 검증 완료
[SUCCESS] safe_mode 검증 완료
```

암호화 테스트 파일은 다음 위치에 생성된다.

```text
tests/encryption_demo/stage2_config.enc
tests/encryption_demo/stage2_config_restored.json
```

**구현 범위:** 암호화·복호화는 독립 테스트로 수행하며, 현재 통합 ZIP에 포함된 Stage2 설정 파일의 복원 과정과는 별도이다. 테스트 키는 실행 중 생성되며 외부 복호화용으로 저장하지 않는다.

## 7. ZIP 패키지 제작

### 7.1 기본 ZIP 생성

`build_test_zip.py`를 이용하여 디코이 PDF, 테스트 이미지, 안전한 JSON 설정 및 무결성 검증용 manifest를 포함한 ZIP을 생성하였다.

이미지 파일은 Pillow를 이용하여 정상적인 JPEG 형식으로 제작하였다.

### 7.2 통합 ZIP 생성

`build_integrated_zip.py`를 통해 Stage2 설정 파일을 포함하는 통합 ZIP을 제작하였다.

최종 ZIP 파일명:

```text
출경세관신고목록.zip
```

통합 ZIP에는 다음과 같은 데이터가 포함된다.

- 디코이 PDF
- 테스트 JPEG 이미지
- 안전한 JSON 테스트 데이터
- Stage2 시뮬레이션 설정 파일
- Stage2 무결성 검증용 manifest
- ZIP 전체 무결성 검증용 manifest

기존 `출경세관신고목록.zip`은 manifest를 포함해 12개 항목이며, package_manifest.json이 검증하는 파일은 11개이다. `출경세관신고목록_최종실습.zip`은 15개 항목이며 검증 대상은 14개이다.

### 7.3 디코이 PDF 및 LNK 테스트

`create_safe_lnk.py`로 정상 PDF 파일을 여는 테스트용 Windows LNK를 제작하였다.

테스트 결과 LNK 실행 시 디코이 PDF가 정상적으로 표시되는 것을 확인하였다.

또한 `open_pdf.cmd`를 이용하여 같은 폴더의 PDF를 여는 방식도 검증하였다.

테스트용 LNK는 로컬 절대 경로를 사용하므로 다른 PC에서 실행하려면 대상 경로를 다시 설정해야 한다.

## 8. ZIP 기반 Stage2 복원

### 8.1 복원 방식

`restore_from_zip_sim.py`는 통합 ZIP에 포함된 Stage2 설정 파일을 읽어 복원한다.

복원된 파일은 다음 디렉터리에 저장된다.

```text
%TEMP%\toughprogress_bas\restored_from_zip\
```

복원 과정에서 manifest에 기록된 SHA-256 해시와 복원된 파일의 해시를 비교한다.

### 8.2 검증 결과

```text
ZIP 기반 복원 결과: restored
SHA-256 검증 파일 수: 2
```

검증 결과는 다음 파일에 기록된다.

```text
%TEMP%\toughprogress_bas\zip_restore_result.json
```

## 9. 최종 복원 마커 생성

DLL 독립 실행 테스트, Stage2 설정 검증 및 복원 과정을 통과하면 `finalize_zip_restore.py`를 통해 최종 마커를 생성한다.

생성 경로:

```text
%TEMP%\toughprogress_bas\payload_restored.json
```

마커 내용:

```json
{
  "status": "restored",
  "module": "ZIP_STAGE2_RESTORE_SIMULATION",
  "next_module": "PLUSINJECT_SIMULATION",
  "safe_mode": true
}
```

해당 마커는 안전한 Stage2 복원 시뮬레이션이 완료되었음을 나타낸다.

후속 CHEIRON 모듈은 이 마커를 확인하여 다음 단계의 시뮬레이션을 진행할 수 있다.

## 10. 전체 통합 실행

### 10.1 실행 환경

- Windows
- Python 3
- .NET Framework 실행 환경
- Python `cryptography` 라이브러리
- 통합 ZIP 및 관련 Python 스크립트
- `test.dll`, `TestDllRunner.exe`

필요한 Python 라이브러리 설치:

```cmd
python -m pip install cryptography
```

ZIP 생성 과정에서 테스트 이미지를 새로 제작하는 경우 Pillow도 필요하다.

```cmd
python -m pip install Pillow
```

### 10.2 실행 명령어

프로젝트 폴더에서 CMD를 열고 실행한다.

```cmd
python run_bas_simulation.py
```

### 10.3 통합 실행 순서

```text
run_bas_simulation.py
        |
        v
TestDllRunner.exe
        |
        v
test.dll의 plus() 호출
        |
        v
dll_test_result.json 생성 및 검증
        |
        v
dll_loaded.json 생성 및 검증
        |
        v
Stage2 JSON 암호화·복호화 테스트
        |
        v
SHA-256 및 safe_mode 검증
        |
        v
통합 ZIP에서 Stage2 설정 파일 복원
        |
        v
복원 파일 SHA-256 검증
        |
        v
payload_restored.json 생성
        |
        v
BAS 시뮬레이션 완료
```

### 10.4 최종 실행 결과

```text
DLL plus(3, 5) 결과: 8
[SUCCESS] DLL 호출 성공
[OK] 테스트 DLL 호출 검증
[SUCCESS] DLL 독립 실행 마커 생성 완료
[OK] DLL 테스트 마커 검증
[SUCCESS] Stage2 설정 데이터 암호화 및 복호화 완료
[SUCCESS] SHA-256 무결성 검증 완료
[SUCCESS] safe_mode 검증 완료
[OK] Stage2 암호화·복호화 검증
ZIP 기반 복원 결과: restored
SHA-256 검증 파일 수: 2
[OK] Stage2 복원 검증
최종 복원 마커 생성 완료
[SUCCESS] BAS 시뮬레이션 완료
```

실제 Windows CMD 환경에서 위 통합 테스트의 성공을 확인하였다.

## 11. 추가 무결성 검증

### 통합 ZIP 검증

```cmd
python validate_integrated_zip.py
```

검증 결과:

```text
통합 ZIP 검증 결과: validated
SHA-256 검증 파일 수: 11
```

### Stage2 복원 검증

```cmd
python restore_from_zip_sim.py
```

검증 결과:

```text
ZIP 기반 복원 결과: restored
SHA-256 검증 파일 수: 2
```

### 재실행 검증

기존 마커 파일을 삭제한 뒤 `run_bas_simulation.py`를 다시 실행하여 마커가 재생성되는 것을 확인하였다.

이를 통해 이전 실행 결과에만 의존하지 않고 시뮬레이션을 반복 실행할 수 있음을 검증하였다.

## 12. 안전성 및 구현 범위

본 프로젝트는 교육 및 보안 검증 목적의 BAS 시뮬레이션이다.

다음과 같은 안전장치를 적용하였다.

- 새로운 테스트 DLL을 직접 제작하여 사용
- DLL 함수는 두 정수의 덧셈만 수행
- 실제 프로세스 인젝션 수행하지 않음
- Stage2는 실행 파일이 아닌 JSON 설정 데이터로 구성
- `safe_mode` 활성화 확인
- SHA-256을 통한 파일 무결성 검증
- 각 단계의 성공 여부를 JSON 마커로 기록

원본 시나리오의 PDF 위장 LNK → `rundll32.exe` → JPG 위장 DLL 로딩 및 DLL 내부 복호화는 동일한 방식으로 구현하지 않았다.

대신 **정상 PDF 표시, 독립 DLL 함수 실행, 안전한 JSON 암호화·복호화, Stage2 복원, 마커 생성**으로 각 단계의 주요 기능을 분리하여 재현하였다.

따라서 본 프로젝트의 완료 범위는 **안전한 대체 BAS 시뮬레이션 구현 및 검증 완료**이다.

## 13. 후속 모듈 연동

이번 주 시뮬레이션의 최종 결과물은 다음 파일이다.

```text
%TEMP%\toughprogress_bas\payload_restored.json
```

후속 CHEIRON 모듈은 해당 파일의 다음 값을 확인할 수 있다.

```json
{
  "status": "restored",
  "next_module": "PLUSINJECT_SIMULATION",
  "safe_mode": true
}
```

PLUSINJECT 중지 상태 생성·재개 시뮬레이션은 구현 및 로컬 실행 검증을 완료했다. 최신 실행 방법과 확인 범위는 아래 15절을 따른다.

## 14. 최종 결과

이번 주 작업에서 다음 기능을 구현하고 실행 검증하였다.

1. 테스트용 ZIP 패키지 제작
2. 디코이 PDF 표시 테스트
3. 신규 테스트 DLL 제작 및 `plus()` 함수 호출
4. DLL 독립 실행 마커 생성
5. Stage2 JSON 암호화·복호화 테스트
6. SHA-256 및 `safe_mode` 검증
7. ZIP 기반 Stage2 설정 파일 복원
8. 최종 `payload_restored.json` 생성
9. 전체 시뮬레이션 통합 실행
10. 재실행 및 무결성 검증

**최종 결과: 안전한 ZIP 기반 Stage2 복원 BAS 시뮬레이션 구현 및 검증 성공.**

## 15. PLUSINJECT 중지 상태 생성·재개 시뮬레이션

### 완료 범위

2026-11-04 사용자가 제공한 Windows 실행 로그에서 다음을 확인했다.

- Stage2 DLL 독립 테스트 및 안전한 JSON 복원 성공
- restore_marker_check.py로 설정 2개의 SHA-256 및 안전 모드 검증 성공
- 시스템 notepad.exe를 CREATE_SUSPENDED로 생성
- ResumeThread의 이전 중지 카운트 1 확인 및 재개 성공
- 이번에 생성한 프로세스의 종료 코드 0 확인
- process_hollowing_completed.json 저장 및 스크립트 종료 코드 0 확인

실제 코드 주입, 메모리 쓰기, 실행 이미지 교체 및 Process Hollowing은 수행하지 않는다.
중지 상태 생성·재개라는 제한된 프로세스 생명주기만 재현한다.
CHEIRON에서 실제 Procedure를 등록하고 실행하는 검증은 아직 완료하지 않았다.
Calendar 연결 및 TOUGHPROGRESS 내부 복원 단계는 이 모듈에 포함하지 않는다.

### 파일 구성

| 파일 | 역할 |
|---|---|
| restore_marker_check.py | 기존 DLL/Stage2 결과, 설정 해시 및 현재 실행의 파일 시각 검증 |
| plusinject_sim.py | 고정된 시스템 메모장 프로세스의 중지 상태 생성·재개·종료 확인 |
| run_plusinject_sim.cmd | 새 실행 시작 기록 → Stage2 재실행 → 검증 → PLUSINJECT 실행 |

세 파일은 기존 run_bas_simulation.py와 같은 zip-simulation 폴더에 둔다.
추가 외부 라이브러리는 필요하지 않으나, 기존 Stage2 테스트에는 cryptography가 필요하다.

### CMD 실행

프로젝트의 zip-simulation 폴더에서 실행한다. Python 최적화 옵션(-O)은 사용하지 않는다.
기존 Stage2 코드에는 assert 검증이 있으므로 최적화 옵션으로 실행하지 않는다.

```cmd
python -m pip install cryptography
run_plusinject_sim.cmd
echo %ERRORLEVEL%
type "%TEMP%\toughprogress_bas\process_hollowing_completed.json"
```

run_plusinject_sim.cmd는 각 단계의 0이 아닌 종료 코드에서 중단한다.
성공은 0, 실패는 0이 아닌 종료 코드다. Python 스크립트의 결과 쓰기 실패는 3이다.

단계별 실행이 필요하면 다음 순서로 실행한다. 오류가 나면 후속 단계를 실행하지 않는다.

```cmd
python restore_marker_check.py --begin
python run_bas_simulation.py
python restore_marker_check.py
python plusinject_sim.py --safe-mode
```

--begin은 실행 시작 시각을 기록하고 이전 검증 성공을 무효화한다.
이후 Stage2를 재실행해야 한다. 오래된 결과를 승인하는 옵션이 아니다.

### 공통 작업 경로

```text
%TEMP%\toughprogress_bas\
├─ scenario_started.json
├─ dll_loaded.json
├─ zip_restore_result.json
├─ payload_restored.json
├─ restored_from_zip\
│  ├─ plusinject_sim.json
│  ├─ toughprogress_config.json
│  └─ payload_manifest.json
├─ restore_marker_check.json
└─ process_hollowing_completed.json
```

기존 Stage2 결과 일부에는 timestamp가 없어 해당 파일은 파일 수정 시각으로 현재 실행 여부를 검사한다.
검증 결과의 timestamp_sources에 이 한계를 기록한다.
manifest 검증은 파일과 로컬 manifest 사이의 일치 여부를 뜻하며 배포자의 신뢰성을 증명하지 않는다.

### 결과 필드 해석

| 필드 | 의미 |
|---|---|
| suspended_process_created | CREATE_SUSPENDED 생성 성공 |
| process_resumed / resume_performed | 생성한 스레드 재개 성공 |
| suspend_performed | 실행 중인 프로세스를 별도로 중지했는지 여부. 현재 false |
| process_terminated / process_exited | 직접 생성한 프로세스 핸들의 종료 확인 |
| cleanup_terminated_child | 제한 시간 후 해당 프로세스를 강제 종료했는지 여부 |
| normal_exit_observed | 강제 종료 없이 직접 생성한 프로세스 종료가 확인됐는지 여부 |
| injection_performed / process_hollowing_performed | 항상 false |

메모장이 2초 안에 종료하지 않으면 직접 생성한 프로세스 핸들에 한해 종료를 요청한다.
강제 종료 코드가 0이어도 normal_exit_observed는 false로 기록한다.
현대 Windows 메모장은 다른 앱 프로세스에 실행을 위임할 수 있다. 따라서 위 종료 결과는 직접 생성한 PID에 한정되며,
화면에 보이는 모든 메모장 창이나 관련 프로세스의 종료를 보장하지 않는다. 기존 메모장을 이름으로 일괄 종료하지 않는다.

### CHEIRON 등록 시 사용할 실행 정보

아래는 실행 규약이며 특정 CHEIRON 버전의 가져오기 가능한 템플릿 파일은 아니다.

- 이름: Process Hollowing Simulation
- 플랫폼/역할: Windows / Victim
- 실행 폴더: 등록된 Python 모듈이 있는 zip-simulation 폴더
- 실행 명령: python plusinject_sim.py --safe-mode
- 선행 조건: Stage2와 Restore Marker Check가 같은 시나리오에서 성공
- 실행 모듈: plusinject_sim.py (웹사이트 배포 ZIP에 넣지 않음)
- 분류: T1055.012 관련 제한적 생명주기 시뮬레이션. 실제 hollowing 탐지 성공으로 기록하지 않음
- 성공 판정: 종료 코드 0, status=completed, safe_mode=true,
  suspended_process_created=true, process_resumed=true, process_terminated=true,
  injection_performed=false, process_hollowing_performed=false

### 배포 ZIP 및 LNK 구분

최종 ZIP과 별도 LNK는 PDF 표시 실습용이다. LNK는 DLL이나 Python 실행 체인을 수행하지 않는다.
최종 ZIP의 LNK 대상은 C:\BAS\toughprogress_bas\decoy.pdf로 고정돼 있다.
이 위치는 PDF 표시용 배포 경로이며 Python 모듈의 공통 결과 경로인 %TEMP%\toughprogress_bas\와 다르다.
팀의 CHEIRON ZIP 추출 경로와 함께 쓰려면 경로를 조정해야 하며 전체 체인 통합 완료로 간주하지 않는다.
image/6.json, image/7.json은 테스트 데이터이며 JPG나 DLL로 이름을 바꾸지 않는다.
기존 build_integrated_zip.py는 LNK가 없는 기존 ZIP을 만드는 코드다. 최종실습 ZIP을 재생성하는 코드로 간주하지 않는다.
