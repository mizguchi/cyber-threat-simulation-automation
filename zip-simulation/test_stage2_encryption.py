import hashlib
import json
from pathlib import Path

from cryptography.fernet import Fernet

BASE = Path(__file__).resolve().parent
TEST_DIR = BASE / "tests" / "encryption_demo"
TEST_DIR.mkdir(parents=True, exist_ok=True)

# 실행 기능이 없는 안전한 설정 데이터
config = {
    "module": "PLUSINJECT_SIMULATION",
    "safe_mode": True,
    "execution_mode": "simulation",
    "process_injection": False
}

original = json.dumps(
    config, ensure_ascii=False, sort_keys=True
).encode("utf-8")

# 테스트용 암호화 키 생성
key = Fernet.generate_key()
cipher = Fernet(key)

encrypted = cipher.encrypt(original)
(TEST_DIR / "stage2_config.enc").write_bytes(encrypted)

# 복호화 및 무결성 검증
decrypted = cipher.decrypt(encrypted)

original_hash = hashlib.sha256(original).hexdigest()
restored_hash = hashlib.sha256(decrypted).hexdigest()

assert original_hash == restored_hash

restored_config = json.loads(decrypted.decode("utf-8"))
assert restored_config["safe_mode"] is True
assert restored_config["process_injection"] is False

(TEST_DIR / "stage2_config_restored.json").write_text(
    json.dumps(restored_config, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("[SUCCESS] Stage2 설정 데이터 암호화 및 복호화 완료")
print("[SUCCESS] SHA-256 무결성 검증 완료")
print("[SUCCESS] safe_mode 검증 완료")