"""Conservative CHEIRON BAS cleanup: explicit artifacts only, no process killing."""
import argparse
import datetime as dt
import json
import os
import shutil
import stat
import sys
from pathlib import Path

MODULE = 'SCENARIO_CLEANUP'
DIRS = ('download','extracted','restored_from_zip','stage2','encryption_demo')
MARKERS = (
 'infrastructure_check.json','phishing_page_display.json','zip_download_result.json',
 'zip_extract_result.json','dll_loaded.json','payload_restored.json',
 'process_hollowing_completed.json','host_info.json','register_result.json',
 'command_seed_result.json','command_received.json','command_result.json',
 'result_submitted.json','scenario_started.json','restore_marker_check.json',
 'zip_restore_result.json','dll_test_result.json','toughprogress_client_error.json'
)

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def write_result(base, result):
    target = base/'cleanup_result.json'
    temp = base/'cleanup_result.json.tmp'
    temp.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    temp.replace(target)

def run(args):
    base = Path(args.state_dir).absolute()
    expected = (Path(os.environ['TEMP'])/'toughprogress_bas').absolute()
    if os.path.normcase(str(base)) != os.path.normcase(str(expected)):
        raise ValueError('state-dir must be exactly %TEMP%\\toughprogress_bas')
    if not base.is_dir() or base.is_symlink() or base.resolve() != base:
        raise ValueError('state-dir missing, symlinked, or redirected')
    result = {'status':'success','module':MODULE,'timestamp':now(),'safe_mode':True,
              'removed_files':0,'removed_directories':0,'terminated_test_processes':0,
              'preserved_files':['scenario_result.json','cleanup_result.json'],
              'errors':[], 'skipped':[]}
    def is_reparse(path):
        attrs = getattr(path.lstat(), 'st_file_attributes', 0)
        return path.is_symlink() or bool(attrs & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400))
    def safe_path(path):
        if path.parent != base:
            raise ValueError('only immediate children of state directory may be targeted')
        if is_reparse(path):
            raise ValueError('reparse point or symbolic link blocked')
        if path.resolve().parent != base:
            raise ValueError('path resolves outside state directory')
    for name in DIRS:
        path = base/name
        try:
            if not path.exists() and not path.is_symlink():
                continue
            safe_path(path)
            if not path.is_dir():
                raise ValueError('expected a directory')
            # Never traverse a directory containing symlinks or reparse points.
            for root, dirs, files in os.walk(path, followlinks=False):
                for child in dirs+files:
                    entry = Path(root)/child
                    if is_reparse(entry):
                        raise ValueError(f'unsafe nested reparse point: {entry}')
            file_count = sum(len(files) for _, _, files in os.walk(path))
            dir_count = 1 + sum(len(dirs) for _, dirs, _ in os.walk(path))
            if not args.dry_run:
                shutil.rmtree(path)
                result['removed_files'] += file_count
                result['removed_directories'] += dir_count
            else:
                result['skipped'].append(f'dry-run directory: {path}')
        except (OSError, ValueError) as e:
            result['errors'].append(f'{name}: {e}')
    for name in MARKERS:
        path = base/name
        try:
            if not path.exists() and not path.is_symlink():
                continue
            safe_path(path)
            if not path.is_file():
                raise ValueError('expected a file')
            if not args.dry_run:
                path.unlink()
                result['removed_files'] += 1
            else:
                result['skipped'].append(f'dry-run file: {path}')
        except (OSError, ValueError) as e:
            result['errors'].append(f'{name}: {e}')
    # Deliberately do not terminate processes: PID/name/time provenance must be verified
    # against live OS process creation times before termination is safe.
    result['skipped'].append('process termination not attempted (requires verified PID/name/start-time match)')
    if result['errors']:
        result['status'] = 'failed'
    write_result(base, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not result['errors'] else 1

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--state-dir', default=os.path.join(os.environ.get('TEMP',''), 'toughprogress_bas'))
    p.add_argument('--dry-run', action='store_true')
    a = p.parse_args()
    try:
        sys.exit(run(a))
    except Exception as e:
        print(f'Cleanup error: {e}', file=sys.stderr)
        sys.exit(1)
