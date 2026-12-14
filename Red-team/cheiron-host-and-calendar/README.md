# TOUGHPROGRESS Calendar CHEIRON Procedures

## 배치 파일

다음 세 파일을 피해 Windows 단말의 `%TEMP%\toughprogress_bas\`에 배치한다.

```text
host_information_discovery.py
calendar_command_seed.py
toughprogress_client.py
```

## 공통 환경값

```text
CALENDAR_API_URL=http://127.0.0.1:8000
CALENDAR_API_TOKEN=테스트용 토큰
TOUGHPROGRESS_AGENT_ID=victim-001
REGISTER_SLOT_DATE=2023-05-30
COMMAND_SLOT_DATE=2023-07-30
TOUGHPROGRESS_COMMAND=GET_HOST_INFO
```

`CALENDAR_API_TOKEN`은 Procedure 코드나 결과 JSON에 저장하지 않는다.

## Procedure 실행 순서

각 Main은 CHEIRON에서 `powershell` 타입으로 등록한다. 현재 피해 단말에서 정상 동작한 Python Launcher(`py -3.12`)를 사용한다.

### 8. Host Information Discovery

```powershell
$base = Join-Path $env:TEMP "toughprogress_bas"
$python = Get-Command py -ErrorAction Stop
& $python.Source -3.12 (Join-Path $base "host_information_discovery.py")
exit $LASTEXITCODE
```

결과: `host_info.json`

### 9. Calendar Register

```powershell
$base = Join-Path $env:TEMP "toughprogress_bas"
$python = Get-Command py -ErrorAction Stop
& $python.Source -3.12 (Join-Path $base "toughprogress_client.py") --register --state-dir $base
exit $LASTEXITCODE
```

결과: `register_result.json`

### 10. Calendar Command Seed

```powershell
$base = Join-Path $env:TEMP "toughprogress_bas"
$python = Get-Command py -ErrorAction Stop
& $python.Source -3.12 (Join-Path $base "calendar_command_seed.py") --state-dir $base
exit $LASTEXITCODE
```

결과: `command_seed_result.json`

### 11. Calendar Command Poll

```powershell
$base = Join-Path $env:TEMP "toughprogress_bas"
$python = Get-Command py -ErrorAction Stop
& $python.Source -3.12 (Join-Path $base "toughprogress_client.py") --poll --state-dir $base --poll-attempts 3 --poll-interval 1
exit $LASTEXITCODE
```

결과: `command_received.json`

### 12. Safe Command Execution

```powershell
$base = Join-Path $env:TEMP "toughprogress_bas"
$python = Get-Command py -ErrorAction Stop
& $python.Source -3.12 (Join-Path $base "toughprogress_client.py") --execute --state-dir $base
exit $LASTEXITCODE
```

결과: `command_result.json`

### 13. Calendar Result

```powershell
$base = Join-Path $env:TEMP "toughprogress_bas"
$python = Get-Command py -ErrorAction Stop
& $python.Source -3.12 (Join-Path $base "toughprogress_client.py") --result --state-dir $base
exit $LASTEXITCODE
```

결과: `result_submitted.json`, `toughprogress_ready.json`

## 허용 COMMAND

```text
GET_HOST_INFO
GET_CURRENT_USER
GET_CURRENT_TIME
```

클라이언트는 임의 문자열을 셸에 전달하지 않고, 위 명령을 내부 Python 함수에만 매핑한다.
