import json
import os
from datetime import datetime, timezone
from pathlib import Path

result_dir = Path(os.environ["TEMP"]) / "toughprogress_bas"

source = result_dir / "dll_test_result.json"
target = result_dir / "dll_loaded.json"

data = json.loads(source.read_text(encoding="utf-8"))

assert data["status"] == "success"
assert data["safe_mode"] is True
assert data["result"] == 8
assert data["execution_mode"] == "independent_test"

marker = {
    "status": "success",
    "module": "TEST_DLL",
    "function": "plus",
    "execution_mode": "independent_test",
    "loader": "TestDllRunner.exe",
    "rundll32_loaded": False,
    "safe_mode": True,
    "timestamp": datetime.now(timezone.utc).isoformat()
}

target.write_text(
    json.dumps(marker, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("[SUCCESS] DLL 독립 실행 마커 생성 완료")
print("마커 파일:", target)