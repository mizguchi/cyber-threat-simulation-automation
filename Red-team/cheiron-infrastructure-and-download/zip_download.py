"""Safe BAS ZIP download and SHA-256 verification; does not extract or execute."""
import hashlib
import json
import os
import sys
import tempfile
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(tempfile.gettempdir()) / 'toughprogress_bas'
RESULT = BASE / 'zip_download_result.json'
FILENAME = '출경세관신고목록.zip'
DEFAULT_URL = 'http://127.0.0.1:8080/files/' + urllib.parse.quote(FILENAME)
DEFAULT_SHA256 = 'EFB90B5B6D2D09AF8C8673E195C2F3DAE2E6C276963BAF2B56AC0CCD0955AC8B'

def main():
    BASE.mkdir(parents=True, exist_ok=True)
    data = {'status': 'failed', 'module': 'ZIP_DOWNLOAD', 'safe_mode': True,
            'timestamp': datetime.now(timezone.utc).isoformat(), 'extraction_performed': False,
            'execution_performed': False}
    tmp = None
    try:
        for name, module in [('infrastructure_check.json', 'INFRASTRUCTURE_CHECK'),
                             ('phishing_page_display.json', 'PHISHING_PAGE_DISPLAY')]:
            p = BASE / name
            previous = json.loads(p.read_text(encoding='utf-8'))
            if previous.get('status') != 'success' or previous.get('module') != module or previous.get('safe_mode') is not True:
                raise ValueError(f'Prerequisite not successful: {name}')
        url = os.environ.get('TEST_ZIP_URL', DEFAULT_URL)
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme != 'http' or parsed.hostname not in ('127.0.0.1', 'localhost') or parsed.port != 8080:
            raise ValueError('Only the local test ZIP server on port 8080 is allowed')
        # urllib requires an ASCII URL; encode non-ASCII path characters safely.
        request_url = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, urllib.parse.quote(urllib.parse.unquote(parsed.path), safe='/'), parsed.query, parsed.fragment))
        expected = os.environ.get('EXPECTED_ZIP_SHA256', DEFAULT_SHA256).strip().lower()
        if len(expected) != 64 or any(c not in '0123456789abcdef' for c in expected):
            raise ValueError('Invalid expected SHA-256')
        max_bytes = int(os.environ.get('MAX_ZIP_SIZE', str(50 * 1024 * 1024)))
        timeout = float(os.environ.get('DOWNLOAD_TIMEOUT', '30'))
        if not 1 <= max_bytes <= 200 * 1024 * 1024 or not 1 <= timeout <= 300:
            raise ValueError('Invalid download size or timeout')
        output_dir = BASE / 'download'
        output_dir.mkdir(parents=True, exist_ok=True)
        dest = output_dir / FILENAME
        digest = hashlib.sha256()
        total = 0
        fd, tmp_name = tempfile.mkstemp(prefix='zip_download_', suffix='.part', dir=output_dir)
        tmp = Path(tmp_name)
        with os.fdopen(fd, 'wb') as out:
            with urllib.request.urlopen(request_url, timeout=timeout) as response:
                if response.geturl() != request_url:
                    raise ValueError('Unexpected redirect')
                while True:
                    chunk = response.read(65536)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_bytes:
                        raise ValueError('ZIP exceeds MAX_ZIP_SIZE')
                    out.write(chunk)
                    digest.update(chunk)
        actual = digest.hexdigest()
        data.update({'zip_url': url, 'expected_sha256': expected, 'actual_sha256': actual,
                     'size_bytes': total, 'sha256_verified': actual == expected})
        if actual != expected:
            raise ValueError('SHA-256 mismatch')
        os.replace(tmp, dest)
        tmp = None
        data.update({'status': 'success', 'download_path': str(dest)})
    except Exception as exc:
        data['error'] = str(exc)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)
        RESULT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0 if data['status'] == 'success' else 1

if __name__ == '__main__':
    sys.exit(main())
