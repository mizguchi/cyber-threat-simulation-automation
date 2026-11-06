# TOUGHPROGRESS BAS Client

자체 Calendar API의 `REGISTER → COMMAND → RESULT` 흐름을 Windows CHEIRON Agent에서 안전하게 재현하는 클라이언트다.

## 안전 범위

- 허용 명령은 `GET_HOST_INFO`, `GET_CURRENT_USER`, `GET_CURRENT_TIME` 세 개뿐이다.
- 서버가 전달한 문자열을 CMD, PowerShell 또는 셸에 넘기지 않는다.
- 임의 파일 실행, 원격 셸, 자격증명 수집 및 실제 악성 행위는 수행하지 않는다.
- API 토큰은 코드에 저장하지 않고 환경변수 또는 CHEIRON의 비밀 인자로 전달한다.

## 입력 파일

기본 작업 경로는 `%TEMP%\toughprogress_bas\`이다.

```text
host_info.json
restored_from_zip\toughprogress_config.json
```

`host_info.json` 예시:

```json
{
  "status": "success",
  "module": "HOST_INFORMATION_DISCOVERY",
  "agent_id": "victim-001",
  "payload": {
    "hostname": "TEST-PC",
    "os": "Windows 11",
    "username": "test-user"
  },
  "safe_mode": true
}
```

## 환경변수

```powershell
$env:CALENDAR_API_URL = "http://127.0.0.1:8000"
$env:CALENDAR_API_TOKEN = "테스트용 토큰"
$env:TOUGHPROGRESS_AGENT_ID = "victim-001"
$env:REGISTER_SLOT_DATE = "2023-05-30"
```

## CHEIRON Procedure 실행 순서

```powershell
python toughprogress_client.py --check
python toughprogress_client.py --register
python toughprogress_client.py --poll
python toughprogress_client.py --execute
python toughprogress_client.py --result
```

운영자 COMMAND는 `--poll` 전에 Calendar API 서버의 `seed_command.py` 또는 별도의 CHEIRON Attacker Procedure에서 등록한다.

로컬 통합 시험에서는 다음 명령도 사용할 수 있다.

```powershell
python toughprogress_client.py --run-all
```

단, `--run-all` 실행 전에 조회 가능한 COMMAND가 등록돼 있어야 한다.

## 출력 파일

```text
register_result.json
command_received.json
command_result.json
result_submitted.json
toughprogress_ready.json
```

클라이언트가 생성한 마커만 정리하려면 다음을 실행한다.

```powershell
python toughprogress_client.py --cleanup
```


