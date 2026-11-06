"""Procedure 4: validate Procedure 3's ZIP and extract data without executing it."""
import argparse
from datetime import datetime, timezone
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import tempfile
import zipfile


def obj(data):
    value = json.loads(data.decode('utf-8-sig'))
    if not isinstance(value, dict):
        raise ValueError('JSON must be an object')
    return value


def save(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode='w', encoding='utf-8', delete=False) as f:
        temp = Path(f.name)
        json.dump(value, f, ensure_ascii=False, indent=2)
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def hashes(manifest, contents, names, prefix=''):
    if manifest.get('safe_mode') is not True:
        raise ValueError('Manifest safe_mode must be true')
    entries = manifest.get('files')
    if not isinstance(entries, list) or len(entries) != len(names):
        raise ValueError('Manifest file count mismatch')
    seen = set()
    for item in entries:
        if not isinstance(item, dict):
            raise ValueError('Invalid manifest entry')
        name, digest = item.get('name'), item.get('sha256')
        if not isinstance(name, str) or name not in names or name in seen:
            raise ValueError('Unexpected or duplicate manifest name')
        if not isinstance(digest, str) or not re.fullmatch('[a-fA-F0-9]{64}', digest):
            raise ValueError('Invalid manifest SHA-256')
        if hashlib.sha256(contents[prefix + name]).hexdigest() != digest.lower():
            raise ValueError('SHA-256 mismatch: ' + name)
        seen.add(name)
    if seen != names:
        raise ValueError('Manifest names mismatch')
    return len(seen)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=Path(tempfile.gettempdir()) / 'toughprogress_bas')
    parser.add_argument('--local-test', action='store_true', help='Accept explicitly labeled local fixtures in the isolated local-test folder only')
    args = parser.parse_args()
    base = args.base.resolve()
    base.mkdir(parents=True, exist_ok=True)
    output = base / 'zip_extract_result.json'
    result = {'status': 'failed', 'module': 'ZIP_VALIDATE_AND_EXTRACT',
              'safe_mode': True, 'timestamp': datetime.now(timezone.utc).isoformat(),
              'execution_performed': False}
    try:
        save(output, result)
        marker_path = base / 'zip_download_result.json'
        if marker_path.stat().st_size > 1024 * 1024:
            raise ValueError('Download marker too large')
        marker = obj(marker_path.read_bytes())
        expected_module = 'LOCAL_ZIP_TEST_FIXTURE' if args.local_test else 'ZIP_DOWNLOAD'
        if args.local_test:
            if base.name != 'toughprogress_bas_localtest' or marker.get('test_fixture') is not True:
                raise ValueError('Local fixtures require the isolated toughprogress_bas_localtest folder')
            result['test_fixture'] = True
            result['cheiron_integration_verified'] = False
        elif marker.get('test_fixture'):
            raise ValueError('Test fixtures are not accepted in the integrated scenario')
        if (marker.get('status') != 'success' or marker.get('module') != expected_module
                or marker.get('safe_mode') is not True or marker.get('sha256_verified') is not True):
            raise ValueError('Procedure 3 did not succeed')
        stamp = datetime.fromisoformat(marker['timestamp'])
        if stamp.tzinfo is None or not 0 <= (datetime.now(timezone.utc) - stamp).total_seconds() <= 86400:
            raise ValueError('Download marker must be from the last 24 hours; rerun Procedure 3')
        source = Path(os.environ.get('ZIP_INPUT_PATH', marker['download_path'])).resolve()
        if source != Path(marker['download_path']).resolve() or not source.is_relative_to(base / 'download'):
            raise ValueError('ZIP must match download_path inside the common download folder')
        if source.stat().st_mtime < stamp.timestamp() - 2:
            raise ValueError('ZIP predates the download attempt')
        if source.stat().st_size > 50 * 1024 * 1024:
            raise ValueError('ZIP compressed size exceeds 50 MiB')
        raw = source.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        expected = os.environ.get('EXPECTED_ZIP_SHA256', marker.get('expected_sha256', '')).strip().lower()
        if not re.fullmatch('[a-f0-9]{64}', expected) or digest != expected or digest != marker.get('actual_sha256', '').lower():
            raise ValueError('ZIP hash does not match Procedure 3 or configured expectation')
        limit_files = int(os.environ.get('MAX_ZIP_FILES', '100'))
        limit_size = int(os.environ.get('MAX_UNCOMPRESSED_SIZE', str(10 * 1024 * 1024)))
        if not 1 <= limit_files <= 1000 or not 1 <= limit_size <= 100 * 1024 * 1024:
            raise ValueError('Invalid ZIP size limits')
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            infos = z.infolist()
            if len(infos) > limit_files or sum(i.file_size for i in infos) > limit_size:
                raise ValueError('ZIP file count or uncompressed size exceeds limit')
            seen = set()
            for info in infos:
                name = info.filename
                parts = name.split('/')
                key = name.casefold()
                if (not name or info.is_dir() or PurePosixPath(name).is_absolute()
                        or '\\' in name or ':' in name or any(p in ('', '.', '..') for p in parts)
                        or any(p.endswith((' ', '.')) for p in parts)
                        or any(re.fullmatch(r'(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\..*)?', p, re.I) for p in parts)
                        or key in seen or info.flag_bits & 1
                        or stat.S_ISLNK(info.external_attr >> 16)
                        or info.external_attr & 0x400):
                    raise ValueError('Unsafe or duplicate ZIP entry: ' + name)
                seen.add(key)
            contents = {i.filename: z.read(i) for i in infos}
        required = {'decoy.pdf', 'package_manifest.json', 'image/6.json', 'image/7.json',
                    'stage2/plusinject_sim.json', 'stage2/toughprogress_config.json',
                    'stage2/payload_manifest.json'} | {f'image/{i}.jpg' for i in range(1, 6)}
        extras = {'신고물품목록_실습.lnk', 'open_pdf.cmd', 'README_실행방법.txt'}
        if not required <= contents.keys() or set(contents) - required - extras:
            raise ValueError('ZIP file list differs from the supported BAS packages')
        checked = hashes(obj(contents['package_manifest.json']), contents, set(contents) - {'package_manifest.json'})
        checked += hashes(obj(contents['stage2/payload_manifest.json']), contents,
                          {'plusinject_sim.json', 'toughprogress_config.json'}, 'stage2/')
        for name in ('image/6.json', 'image/7.json', 'stage2/plusinject_sim.json', 'stage2/toughprogress_config.json'):
            if obj(contents[name]).get('safe_mode') is not True:
                raise ValueError('Unsafe configuration: ' + name)
        if not contents['decoy.pdf'].startswith(b'%PDF-'):
            raise ValueError('Invalid PDF header')
        destination = Path(os.environ.get('ZIP_EXTRACT_PATH', str(base / 'extracted'))).absolute()
        # Only this dedicated child directory is allowed. Never delete an existing tree.
        if destination != base / 'extracted' or destination.is_symlink():
            raise ValueError('ZIP_EXTRACT_PATH must be the common extracted folder')
        if destination.exists():
            if not destination.is_dir() or getattr(destination.lstat(), 'st_file_attributes', 0) & 0x400:
                raise ValueError('Extract destination is a link/reparse point')
            archive = base / ('extracted_previous_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f'))
            destination.rename(archive)
        destination.mkdir()
        for name, data in contents.items():
            target = destination.joinpath(*name.split('/'))
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        result.update(status='success', zip_path=str(source), extract_path=str(destination),
                      zip_sha256=digest, validated_files=len(contents), checked_hashes=checked,
                      extracted_files=len(contents), download_timestamp=marker['timestamp'],
                      freshness_policy='matching_download_and_maximum_24_hours',
                      scenario_started_at_utc=marker['timestamp'])
        save(base / 'scenario_started.json', {'started_at_utc': marker['timestamp']})
    except Exception as exc:
        result['error'] = f'{type(exc).__name__}: {exc}'
    result['timestamp'] = datetime.now(timezone.utc).isoformat()
    try:
        save(output, result)
    except OSError as exc:
        print('Cannot save result:', exc, file=sys.stderr)
        return 3
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['status'] == 'success' else 1


if __name__ == '__main__':
    sys.exit(main())
