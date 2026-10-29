# APT/BAS ZIP Package Simulation

## 1. 프로젝트 개요

APT/BAS 프로젝트의 ZIP 패키징 및 무결성 검증 모듈입니다.

안전한 테스트 ZIP을 생성하고, ZIP 내부의 JSON 설정 파일을 검증 및 복원한 뒤 단계별 결과를 JSON 파일로 기록합니다.

실제 LNK 실행, DLL 로딩, 페이로드 실행, 프로세스 주입, 방어 우회 및 원격 명령 실행은 구현하지 않았습니다.

## 2. 개발 환경

- OS: Windows
- Language: Python 3
- 외부 Python 라이브러리 불필요
- 실행 방식: Windows CMD

## 3. 주요 구현 기능

- ZIP 자동 생성
- 테스트 JPG 파일 5개 포함
- ZIP 파일 개수 및 압축 해제 크기 제한
- ZIP 경로 조작 및 심볼릭 링크 검사
- SHA-256 기반 무결성 검증
- JSON 설정 파일의 `safe_mode` 검증
- Stage2 설정 파일 및 manifest 생성
- Base64 기반 인코딩·복원 시뮬레이션
- 통합 ZIP 생성 및 검증
- ZIP 내부 Stage2 JSON 복원
- 최종 복원 성공 마커 생성

## 4. 통합 ZIP 내부 구조

```text
integrated_test_package.zip
├── decoy.pdf
├── image/
│   ├── 1.jpg
│   ├── 2.jpg
│   ├── 3.jpg
│   ├── 4.jpg
│   ├── 5.jpg
│   ├── 6.json
│   └── 7.json
├── stage2/
│   ├── plusinject_sim.json
│   ├── toughprogress_config.json
│   └── payload_manifest.json
└── package_manifest.json
```

총 12개 파일로 구성됩니다.

`1.jpg`~`5.jpg`는 테스트용 이미지 데이터이며, 실제 이미지 뷰어 호환성은 별도 검증이 필요합니다.

`6.json`, `7.json`은 실행 기능이 없는 안전한 JSON 테스트 데이터입니다.

## 5. 실행 방법

프로젝트 폴더에서 Windows CMD를 실행합니다.

아래 명령어를 순서대로 입력합니다.

### Step 1. 기본 ZIP 생성

```cmd
python build_test_zip.py
```

### Step 2. 기본 ZIP 검증

```cmd
python validate_test_zip.py
```

예상 결과:

```text
검증 결과: validated
해시 검사 파일 수: 8
```

### Step 3. Stage2 설정 파일 생성

```cmd
python prepare_stage2.py
```

### Step 4. Stage2 설정 파일 검증

```cmd
python validate_stage2.py
```

### Step 5. 독립적인 복원 시뮬레이션

```cmd
python restore_stage2_sim.py
```

### Step 6. 통합 ZIP 생성

```cmd
python build_integrated_zip.py
```

### Step 7. 통합 ZIP 검증

```cmd
python validate_integrated_zip.py
```

예상 결과:

```text
통합 ZIP 검증 결과: validated
SHA-256 검증 파일 수: 13
```

13회는 ZIP 전체 manifest의 11회와 Stage2 manifest의 2회를 합한 값으로, 중복 검증이 포함됩니다.

### Step 8. ZIP 내부 Stage2 데이터 복원

```cmd
python restore_from_zip_sim.py
```

### Step 9. 최종 복원 마커 생성

```cmd
python finalize_zip_restore.py
```

예상 결과:

```text
최종 복원 마커 생성 완료
```

`create_restore_marker.py`는 이전 독립 복원 시뮬레이션에서 사용한 코드로, 최종 ZIP 기반 실행 순서에는 포함하지 않습니다.

## 6. 결과 파일

모든 주요 실행 결과는 다음 폴더에 저장됩니다.

```text
%TEMP%\toughprogress_bas\
```

주요 결과 파일:

| 파일 | 역할 |
|---|---|
| zip_validation_result.json | 기본 ZIP 검증 결과 |
| stage2_validation_result.json | Stage2 설정 파일 검증 결과 |
| restore_simulation_result.json | 독립 복원 시뮬레이션 결과 |
| integrated_zip_validation_result.json | 통합 ZIP 검증 결과 |
| zip_restore_result.json | ZIP 기반 Stage2 복원 결과 |
| payload_restored.json | 최종 복원 성공 마커 |

복원된 Stage2 파일은 다음 경로에 저장됩니다.

```text
%TEMP%\toughprogress_bas\restored_from_zip\
```

## 7. 성공 조건

최종 성공 조건은 다음과 같습니다.

1. 통합 ZIP 생성 성공
2. 통합 ZIP 검증 결과 `validated`
3. SHA-256 검사 13회 통과
4. ZIP 기반 복원 결과 `restored`
5. 복원된 설정 파일 2개의 SHA-256 일치
6. `safe_mode: true` 확인
7. `payload_restored.json` 생성

최종 마커 예시:

```json
{
  "status": "restored",
  "module": "ZIP_STAGE2_RESTORE_SIMULATION",
  "next_module": "PLUSINJECT_SIMULATION",
  "safe_mode": true
}
```

이 마커는 안전한 JSON 데이터 복원 시뮬레이션의 성공을 나타냅니다. DLL 실행이나 후속 모듈 실행을 증명하지 않습니다.

## 8. 현재 구현 범위와 한계

현재 완료한 범위는 ZIP 패키징, 무결성 검증, 안전한 JSON 설정 데이터 복원 및 결과 기록입니다.

원래 APT 시나리오의 PDF 위장 LNK, `rundll32.exe`, DLL 로딩, 암호화된 `6.jpg` 복호화, Process Hollowing 및 Calendar API 기반 C2 통신은 구현하지 않았습니다.

현재 Base64 복원은 암호학적 복호화가 아닙니다.

또한 현재 구현은 여러 스크립트를 정해진 순서대로 수동 실행하는 방식이며, 통합 실행 자동화와 실패 시 이전 실행 결과의 처리 방식은 추가 개선이 필요합니다.

## 9. 향후 연동 계획

다른 BAS 모듈에서는 `zip_restore_result.json`과 `payload_restored.json`을 통해 ZIP 복원 시뮬레이션의 결과를 확인할 수 있습니다.

단, 후속 모듈에서는 마커 파일의 존재만 신뢰하지 않고 실행 시점, 무결성 및 성공 조건을 별도로 검증해야 합니다.
