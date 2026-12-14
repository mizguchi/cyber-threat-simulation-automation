# TOUGHPROGRESS Calendar BAS API

APT41 TOUGHPROGRESS의 Calendar 기반 C2 흐름을 안전하게 검증하기 위한 로컬 BAS 테스트 서버

## 구현 범위

- SQLite 기반 Agent 및 REGISTER/COMMAND/RESULT 이벤트 저장
- Bearer 토큰 인증
- 허용된 세 가지 테스트 명령만 등록
- COMMAND 상태 변화: `pending → delivered → completed/failed`
- RESULT 중복 전송 방지
- 로컬 운영자 조회 화면
- 테스트용 `mock_agent.py`, `seed_command.py`, `reset_db.py`
- pytest 자동 테스트

## Windows 설치

PowerShell에서 `calendar_api` 폴더로 이동한 후 실행

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

`.env`의 `CALENDAR_API_TOKEN`을 충분히 긴 테스트용 임의 문자열로 변경
실제 비밀번호나 서비스 토큰은 사용하지 않는다. 

## 서버 실행

```powershell
python app.py
```

기본 주소:

- API 문서: http://127.0.0.1:8000/docs
- 운영자 화면: http://127.0.0.1:8000/operator
- 상태 확인: http://127.0.0.1:8000/health

`/health`를 제외한 API는 Swagger의 **Authorize** 버튼에서 `.env`의 Bearer 토큰을 입력

## 전체 흐름 테스트

첫 번째 PowerShell에서 서버를 실행

```powershell
python app.py
```

두 번째 PowerShell에서 테스트 에이전트를 등록.
아직 명령이 없기 때문에 REGISTER 후 종료된다. 

```powershell
python mock_agent.py
```

운영자 테스트 명령을 등록

```powershell
python seed_command.py --agent-id victim-001 --command GET_HOST_INFO
```

다시 가상 에이전트를 실행하면 COMMAND를 조회하고 RESULT를 반환

```powershell
python mock_agent.py
```

운영자 화면에서 REGISTER, COMMAND, RESULT 이벤트와 `completed` 상태를 확인

## 허용된 명령

- `GET_HOST_INFO`
- `GET_CURRENT_USER`
- `GET_CURRENT_TIME`

API와 테스트 에이전트 양쪽에서 위 목록 외의 명령을 거부하며 CMD, PowerShell, 임의 셸 문자열은 실행하지 않는다. 

## 데이터 초기화

```powershell
python reset_db.py
```

확인 질문 없이 테스트 DB를 초기화하려면 다음 명령을 사용

```powershell
python reset_db.py --yes
```

## 자동 테스트

```powershell
pytest -q
```

테스트는 임시 SQLite 데이터베이스를 사용하며 실제 `calendar.db`를 변경하지 않는다. 

## VM 연결

기본값 `127.0.0.1`은 같은 PC에서만 접속할 수 있다.
Windows VM에서 호스트 PC의 서버에 접속할 때는 Host-only 또는 NAT 테스트 네트워크를 구성한 뒤 `.env`의 호스트 값을 테스트 인터페이스 주소로 변경

```text
CALENDAR_API_HOST=0.0.0.0
```

이 경우 Windows 방화벽에서는 VM 테스트 네트워크에서 오는 8000번 포트만 허용하고 외부 인터넷에는 공개하지 않는다. VM의 `mock_agent.py`에는 `--base-url http://호스트의_VM용_IP:8000`을 전달한다. 
