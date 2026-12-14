"""Procedure 5: independent test DLL call and restoration of JSON data only."""
import argparse
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from plusinject_sim import read_object, require, write_marker
from zip_validate_extract import hashes, obj


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=Path(tempfile.gettempdir()) / 'toughprogress_bas')
    parser.add_argument('--module-dir', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--local-test', action='store_true')
    args = parser.parse_args()
    base = args.base.resolve()
    base.mkdir(parents=True, exist_ok=True)
    payload_marker = base / 'payload_restored.json'
    result_path = base / 'zip_restore_result.json'
    result = {'status': 'failed', 'module': 'ZIP_STAGE2_RESTORE_SIMULATION',
              'safe_mode': True, 'timestamp': datetime.now(timezone.utc).isoformat(),
              'checked_hashes': 0, 'errors': [], 'test_fixture': args.local_test,
              'cheiron_integration_verified': False}
    try:
        payload_marker.unlink(missing_ok=True)
        # Invalidate downstream readiness before starting a new attempt.
        for name in ('dll_loaded.json', 'restore_marker_check.json', 'process_hollowing_completed.json'):
            (base / name).unlink(missing_ok=True)
        write_marker(result_path, result)
        extract = read_object(base / 'zip_extract_result.json')
        require(extract, {'status': 'success', 'module': 'ZIP_VALIDATE_AND_EXTRACT',
                         'safe_mode': True}, 'Procedure 4')
        if bool(extract.get('test_fixture')) != args.local_test:
            raise ValueError('Local-test flag must match Procedure 4')
        if args.local_test and base.name != 'toughprogress_bas_localtest':
            raise ValueError('Local tests require the isolated local-test folder')
        stamp = datetime.fromisoformat(extract['timestamp'])
        if stamp.tzinfo is None or not 0 <= (datetime.now(timezone.utc)-stamp).total_seconds() <= 86400:
            raise ValueError('Procedure 4 result is stale; rerun it')
        extracted = Path(extract['extract_path']).resolve()
        if extracted != base / 'extracted':
            raise ValueError('Unexpected extraction path')
        stage = extracted / 'stage2'
        manifest_bytes = (stage / 'payload_manifest.json').read_bytes()
        manifest = obj(manifest_bytes)
        names = {'plusinject_sim.json', 'toughprogress_config.json'}
        contents = {name: (stage / name).read_bytes() for name in names}
        result['checked_hashes'] = hashes(manifest, contents, names)
        for name, data in contents.items():
            require(obj(data), {'safe_mode': True}, name)
        require(obj(contents['plusinject_sim.json']), {
            'module': 'PLUSINJECT_SIMULATION', 'next_action': 'PROCESS_HOLLOWING_TEST',
            'target_process': 'notepad.exe', 'next_procedure': 'TOUGHPROGRESS_CLIENT'}, 'PLUSINJECT config')

        modules = args.module_dir.resolve()
        runner, dll = modules / 'TestDllRunner.exe', modules / 'test.dll'
        if not runner.is_file() or not dll.is_file():
            raise FileNotFoundError('TestDllRunner.exe and test.dll must be deployed alongside the scripts')
        # Existing C# runner appends toughprogress_bas to its TEMP directory.
        # Use a private per-call TEMP so local tests cannot write production markers.
        with tempfile.TemporaryDirectory(dir=base, prefix='dll_call_') as bridge:
            environment = os.environ.copy()
            environment.update(TEMP=bridge, TMP=bridge)
            call = subprocess.run([str(runner)], cwd=modules, env=environment,
                                  timeout=30, check=False)
            if call.returncode != 0:
                raise RuntimeError(f'Test DLL runner failed with code {call.returncode}')
            evidence = read_object(Path(bridge) / 'toughprogress_bas' / 'dll_test_result.json')
            require(evidence, {'status': 'success', 'module': 'TEST_DLL',
                               'safe_mode': True, 'execution_mode': 'independent_test',
                               'function': 'plus', 'result': 8}, 'DLL result')
        timestamp = datetime.now(timezone.utc).isoformat()
        evidence.update(timestamp=timestamp, test_fixture=args.local_test)
        write_marker(base / 'dll_test_result.json', evidence)
        write_marker(base / 'dll_loaded.json', {
            'status': 'success', 'module': 'TEST_DLL', 'function': 'plus',
            'execution_mode': 'independent_test', 'loader': 'TestDllRunner.exe',
            'rundll32_loaded': False, 'safe_mode': True, 'timestamp': timestamp,
            'test_fixture': args.local_test, 'result': 8,
            'runner_sha256': hashlib.sha256(runner.read_bytes()).hexdigest(),
            'dll_sha256': hashlib.sha256(dll.read_bytes()).hexdigest()})
        restored = base / 'restored_from_zip'
        if restored.is_symlink() or (restored.exists() and getattr(restored.lstat(), 'st_file_attributes', 0) & 0x400):
            raise ValueError('Restore directory cannot be a reparse point')
        restored.mkdir(exist_ok=True)
        for name, data in {**contents, 'payload_manifest.json': manifest_bytes}.items():
            target = restored / name
            if target.is_symlink() or (target.exists() and getattr(target.lstat(), 'st_file_attributes', 0) & 0x400):
                raise ValueError('Restore file cannot be a reparse point')
            # Replace links rather than overwriting an existing hard-linked file.
            with tempfile.NamedTemporaryFile(dir=restored, delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(data)
            try:
                os.replace(temporary, target)
            finally:
                temporary.unlink(missing_ok=True)
        result.update(status='restored', restored_files=sorted(names),
                      extract_path=str(extracted), restored_path=str(restored))
        result['timestamp'] = datetime.now(timezone.utc).isoformat()
        write_marker(result_path, result)
        write_marker(payload_marker, {
            'status': 'restored', 'module': 'ZIP_STAGE2_RESTORE_SIMULATION',
            'next_module': 'PLUSINJECT_SIMULATION', 'safe_mode': True,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'restored_files': sorted(names), 'test_fixture': args.local_test})
    except Exception as exc:
        result['status'] = 'failed'
        result['errors'].append(f'{type(exc).__name__}: {exc}')
        payload_marker.unlink(missing_ok=True)
        result['timestamp'] = datetime.now(timezone.utc).isoformat()
        try:
            write_marker(result_path, result)
        except OSError as failure:
            print('Cannot save failure:', failure, file=sys.stderr)
            return 3
    import json
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result['status'] == 'restored' else 1


if __name__ == '__main__':
    raise SystemExit(main())
