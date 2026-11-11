"""Validate existing safe BAS artifacts; never fabricate upstream success."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
from plusinject_sim import read_object, require, write_marker


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path,
                        default=Path(os.environ.get('TEMP', '.')) / 'toughprogress_bas')
    parser.add_argument('--begin', action='store_true',
                        help='Record the start of a new local simulation, before rerunning Stage2')
    parser.add_argument('--local-test', action='store_true')
    args = parser.parse_args()
    base = args.base.resolve()
    base.mkdir(parents=True, exist_ok=True)
    output = base / 'restore_marker_check.json'
    start_file = base / 'scenario_started.json'
    now = datetime.now(timezone.utc).isoformat()
    result = {'status': 'failed', 'module': 'RESTORE_MARKER_CHECK',
              'safe_mode': True, 'ready_for_next_procedure': False,
              'hashes_verified': 0, 'timestamp': now,
              'test_fixture': args.local_test, 'cheiron_integration_verified': False}
    try:
        write_marker(output, result)
        if args.local_test and base.name != 'toughprogress_bas_localtest':
            raise ValueError('Local tests require the isolated local-test folder')
        if args.begin:
            write_marker(start_file, {'started_at_utc': now})
            print('Simulation start recorded. Rerun Stage2, then run this checker without --begin.')
            return 0
        start = datetime.fromisoformat(read_object(start_file)['started_at_utc'])
        if start.tzinfo is None or start > datetime.now(timezone.utc):
            raise ValueError('Invalid scenario start time')
        expected = {
            'dll_loaded.json': {'status': 'success', 'module': 'TEST_DLL',
                                'execution_mode': 'independent_test',
                                'rundll32_loaded': False, 'safe_mode': True},
            'zip_restore_result.json': {'status': 'restored',
                                       'module': 'ZIP_STAGE2_RESTORE_SIMULATION',
                                       'safe_mode': True, 'checked_hashes': 2, 'errors': []},
            'payload_restored.json': {'status': 'restored',
                                      'module': 'ZIP_STAGE2_RESTORE_SIMULATION',
                                      'next_module': 'PLUSINJECT_SIMULATION', 'safe_mode': True},
        }
        paths = []
        timestamp_sources = {}
        for name, fields in expected.items():
            path = base / name
            value = read_object(path)
            require(value, fields, name)
            if bool(value.get('test_fixture')) != args.local_test:
                raise ValueError(f'Local-test flag does not match {name}')
            paths.append(path)
            if 'timestamp' in value:
                stamp = datetime.fromisoformat(value['timestamp'])
                if stamp.tzinfo is None or not start <= stamp <= datetime.now(timezone.utc):
                    raise ValueError(f'Stale or invalid timestamp: {name}')
                timestamp_sources[name] = 'json_timestamp_and_file_mtime'
            else:
                # Existing Stage2 scripts do not emit JSON timestamps.
                timestamp_sources[name] = 'file_mtime_only_legacy_format'
        restored = base / 'restored_from_zip'
        manifest_path = restored / 'payload_manifest.json'
        manifest = read_object(manifest_path)
        require(manifest, {'safe_mode': True}, 'manifest')
        entries = manifest.get('files')
        names = {'plusinject_sim.json', 'toughprogress_config.json'}
        if (not isinstance(entries, list) or len(entries) != 2
                or any(not isinstance(e, dict) for e in entries)
                or {e.get('name') for e in entries} != names):
            raise ValueError('Manifest must list exactly the two allowed configuration files')
        paths.append(manifest_path)
        for entry in entries:
            path = restored / entry['name']
            config = read_object(path)
            require(config, {'safe_mode': True}, path.name)
            if hashlib.sha256(path.read_bytes()).hexdigest() != entry.get('sha256'):
                raise ValueError(f'SHA-256 mismatch: {path.name}')
            paths.append(path)
            result['hashes_verified'] += 1
        for path in paths:
            modified = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc)
            if not start <= modified <= datetime.now(timezone.utc):
                raise ValueError(f'File predates this simulation or has a future date: {path.name}')
        result.update(status='success', restored_payload='PLUSINJECT_SIMULATION',
                      ready_for_next_procedure=True,
                      scenario_started_at_utc=start.isoformat(),
                      timestamp_sources=timestamp_sources,
                      integrity_scope='local_manifest_consistency_not_provenance')
    except (OSError, ValueError, TypeError, KeyError) as exc:
        result['error'] = f'{type(exc).__name__}: {exc}'
    try:
        result['timestamp'] = datetime.now(timezone.utc).isoformat()
        write_marker(output, result)
    except OSError as exc:
        print(f'Cannot write check result: {exc}', file=sys.stderr)
        return 3
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['status'] == 'success' else 1


if __name__ == '__main__':
    raise SystemExit(main())
