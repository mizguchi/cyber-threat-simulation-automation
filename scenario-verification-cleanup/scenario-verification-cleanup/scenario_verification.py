"""CHEIRON BAS scenario verification. Read-only, safe-mode validation."""
import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

MODULE = 'SCENARIO_VERIFICATION'
FILES = {
    'infrastructure_check.json': 'INFRASTRUCTURE_CHECK',
    'phishing_page_display.json': 'PHISHING_PAGE_DISPLAY',
    'zip_download_result.json': 'ZIP_DOWNLOAD',
    'zip_extract_result.json': 'ZIP_VALIDATE_AND_EXTRACT',
    'dll_loaded.json': None,
    'payload_restored.json': None,
    'process_hollowing_completed.json': 'PLUSINJECT_SIMULATION',
    'host_info.json': 'HOST_INFORMATION_DISCOVERY',
    'register_result.json': None,
    'command_seed_result.json': None,
    'command_received.json': None,
    'command_result.json': None,
    'result_submitted.json': None,
}

def timestamp():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def parse_time(value):
    if not isinstance(value, str):
        raise ValueError('timestamp must be a string')
    return dt.datetime.fromisoformat(value.replace('Z', '+00:00')).astimezone(dt.timezone.utc)

def safe_write(path, data):
    tmp = path.with_suffix('.json.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(path)

def run(args):
    base = Path(args.state_dir).resolve()
    errors = []
    result = {'status':'failed','module':MODULE,'timestamp':timestamp(),'safe_mode':True,
              'verified_procedures':0,'agent_id':args.agent_id,'calendar_flow':'REGISTER-COMMAND-RESULT',
              'calendar_status':'unverified','errors':errors}
    if not base.is_dir():
        raise ValueError('state directory does not exist')
    try:
        marker = json.loads((base/'scenario_started.json').read_text(encoding='utf-8-sig'))
        start = parse_time(args.scenario_started_at or marker['started_at_utc'])
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as e:
        errors.append(f'scenario_started.json: {e}')
        start = None
    records = {}
    for filename, expected_module in FILES.items():
        path = base/filename
        try:
            if path.is_symlink():
                raise ValueError('symlink is not allowed')
            obj = json.loads(path.read_text(encoding='utf-8-sig'))
            if not isinstance(obj, dict):
                raise ValueError('JSON object expected')
            records[filename] = obj
            if obj.get('status') not in ('success', 'completed', 'restored', 'validated'):
                errors.append(f'{filename}: unsuccessful status {obj.get("status")!r}')
            if obj.get('safe_mode') is not True:
                errors.append(f'{filename}: safe_mode is not true')
            if not isinstance(obj.get('module'), str) or not obj['module']:
                errors.append(f'{filename}: module missing')
            elif expected_module and obj['module'] != expected_module:
                errors.append(f'{filename}: unexpected module {obj["module"]!r} (expected {expected_module!r})')
            try:
                created = parse_time(obj.get('timestamp'))
                if start and created < start - dt.timedelta(seconds=args.clock_tolerance):
                    errors.append(f'{filename}: timestamp precedes scenario start')
            except (ValueError, TypeError) as e:
                errors.append(f'{filename}: invalid timestamp ({e})')
            if start:
                modified = dt.datetime.fromtimestamp(path.stat().st_mtime, dt.timezone.utc)
                if modified < start - dt.timedelta(seconds=args.clock_tolerance):
                    errors.append(f'{filename}: file modification predates scenario start')
        except (OSError, ValueError, json.JSONDecodeError) as e:
            errors.append(f'{filename}: {e}')
    result['verified_procedures'] = len(records)
    def check_equal(a, b, label):
        if not a or not b or str(a) != str(b):
            errors.append(f'{label}: missing or mismatched ({a!r} != {b!r})')
    download = records.get('zip_download_result.json', {})
    extract = records.get('zip_extract_result.json', {})
    if download and extract:
        dpath = download.get('download_path')
        epath = extract.get('zip_path')
        if not dpath or not epath or os.path.normcase(os.path.abspath(dpath)) != os.path.normcase(os.path.abspath(epath)):
            errors.append('ZIP download/extract path mismatch')
    restored = records.get('payload_restored.json', {})
    if restored and restored.get('next_module') != 'PLUSINJECT_SIMULATION':
        errors.append('payload_restored.json: next_module mismatch')
    hollow = records.get('process_hollowing_completed.json', {})
    if hollow and hollow.get('next_procedure') != 'TOUGHPROGRESS_CLIENT':
        errors.append('process_hollowing_completed.json: next_procedure mismatch')
    for filename in ('host_info.json','register_result.json','command_received.json','command_result.json','result_submitted.json'):
        obj = records.get(filename)
        if obj:
            check_equal(obj.get('agent_id'), args.agent_id, f'{filename} agent_id')
    seed = records.get('command_seed_result.json', {})
    if seed:
        check_equal(seed.get('agent_id'), args.agent_id, 'command_seed_result.json agent_id')
    received = records.get('command_received.json', {})
    executed = records.get('command_result.json', {})
    submitted = records.get('result_submitted.json', {})
    if received and executed and submitted:
        cid = received.get('command_id')
        check_equal(cid, executed.get('command_id'), 'received/executed command_id')
        check_equal(cid, submitted.get('command_id'), 'received/submitted command_id')
        # Seed may contain the last of several seeded commands, not the one polled.
        if seed and seed.get('command_id') != cid:
            result['seed_command_id_note'] = 'seed marker may represent a different seeded command; API cross-check required'
    if not args.base_url.startswith(('http://127.0.0.1:', 'http://localhost:', 'https://')):
        errors.append('Calendar API URL must use HTTPS or loopback')
    elif not args.token:
        errors.append('Calendar API Bearer token is missing')
    else:
        try:
            endpoint = args.base_url.rstrip('/')+'/api/v1/events/'+urllib.parse.quote(args.agent_id, safe='')
            req = urllib.request.Request(endpoint, headers={'Authorization':'Bearer '+args.token})
            with urllib.request.urlopen(req, timeout=args.timeout) as response:
                body = json.load(response)
            events = body.get('events')
            if not isinstance(events, list):
                raise ValueError('events response is not an array')
            current = [e for e in events if isinstance(e, dict) and e.get('agent_id') == args.agent_id]
            kinds = {str(e.get('event_type','')).upper() for e in current}
            for kind in ('REGISTER','COMMAND','RESULT'):
                if kind not in kinds:
                    errors.append(f'Calendar API: {kind} event missing')
            if received and submitted:
                cid = received.get('command_id')
                matches = [e for e in current if e.get('command_id') == cid]
                command_events = [e for e in matches if e.get('event_type') == 'COMMAND']
                result_events = [e for e in matches if e.get('event_type') == 'RESULT']
                if not command_events:
                    errors.append('Calendar API: matching COMMAND missing')
                if not result_events:
                    errors.append('Calendar API: matching RESULT missing')
                if command_events and not any(e.get('status') == 'completed' for e in command_events):
                    errors.append('Calendar API: COMMAND is not completed')
                if result_events and not any(e.get('status') == 'completed' for e in result_events):
                    errors.append('Calendar API: RESULT is not completed')
                if command_events and result_events and all(e.get('status') == 'completed' for e in (command_events[-1], result_events[-1])):
                    result['calendar_status'] = 'completed'
            result['calendar_event_count'] = len(current)
        except (OSError, ValueError, urllib.error.URLError, json.JSONDecodeError) as e:
            errors.append(f'Calendar API verification: {e}')
    if not errors:
        result['status'] = 'success'
    safe_write(base/'scenario_result.json', result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not errors else 1

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--state-dir', default=os.path.join(os.environ.get('TEMP',''), 'toughprogress_bas'))
    p.add_argument('--base-url', default=os.environ.get('CALENDAR_API_URL',''))
    p.add_argument('--token', default=os.environ.get('CALENDAR_API_TOKEN',''))
    p.add_argument('--agent-id', default=os.environ.get('TOUGHPROGRESS_AGENT_ID',''))
    p.add_argument('--scenario-started-at', default=os.environ.get('SCENARIO_STARTED_AT',''))
    p.add_argument('--timeout', type=float, default=10)
    p.add_argument('--clock-tolerance', type=int, default=3)
    args = p.parse_args()
    try:
        sys.exit(run(args))
    except Exception as exc:
        print(f'Verification error: {exc}', file=sys.stderr)
        sys.exit(1)

