"""Prepare a labeled local fixture for Procedure 4; does not simulate Procedure 1-3 success."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zip', required=True, type=Path)
    args = parser.parse_args()
    base = Path(tempfile.gettempdir()) / 'toughprogress_bas_localtest'
    base.joinpath('download').mkdir(parents=True, exist_ok=True)
    source = args.zip.resolve()
    if source.stat().st_size > 50 * 1024 * 1024:
        raise ValueError('ZIP exceeds 50 MiB')
    raw = source.read_bytes()
    destination = base / 'download' / 'local_test_package.zip'
    destination.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    marker = {
        'status': 'success', 'module': 'LOCAL_ZIP_TEST_FIXTURE',
        'safe_mode': True, 'test_fixture': True,
        'procedure_3_executed': False, 'download_performed': False,
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'download_path': str(destination), 'source_path': str(source),
        'expected_sha256': digest, 'actual_sha256': digest,
        'sha256_verified': hashlib.sha256(destination.read_bytes()).hexdigest() == digest,
        'hash_scope': 'copied_file_consistency_not_trusted_distribution_hash',
    }
    (base / 'zip_download_result.json').write_text(
        json.dumps(marker, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Local fixture ready:', base)
    print('Procedure 1-3 were not executed. Production scenario artifacts were not changed.')


if __name__ == '__main__':
    main()
