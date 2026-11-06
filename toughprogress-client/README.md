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

