"""Repackage a verified, extracted lab bundle with the canonical BAS runtime.

This tool never starts servers or executes BAS procedures. Other teams' files
and vendored dependencies are reused from a verified reference bundle.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path, PurePosixPath
import tempfile
import os
from zipfile import ZipFile, ZIP_DEFLATED

RUNTIME = ('zip_validate_extract.py', 'stage2_safe_simulation.py',
           'restore_marker_check.py', 'plusinject_sim.py',
           'TestDllRunner.exe', 'test.dll')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def build(reference, repository, output):
    reference, repository, output = reference.resolve(), repository.resolve(), output.resolve()
    manifest = json.loads((reference / 'package_manifest.json').read_text(encoding='utf-8-sig'))
    if manifest.get('package') != 'TOUGHPROGRESS_INFRASTRUCTURE' or manifest.get('safe_mode') is not True:
        raise ValueError('Not a safe infrastructure reference bundle')
    files = {}
    entries = manifest.get('files')
    if not isinstance(entries, list) or not entries:
        raise ValueError('Missing reference manifest entries')
    names = set()
    for entry in entries:
        name = entry['name']
        parts = name.split('/')
        if (PurePosixPath(name).is_absolute() or '\\' in name or ':' in name
                or any(part in ('', '.', '..') for part in parts)
                or name.casefold() in names or name == 'package_manifest.json'):
            raise ValueError('Unsafe or duplicate reference path')
        names.add(name.casefold())
        path = reference.joinpath(*parts).resolve()
        if not path.is_relative_to(reference):
            raise ValueError('Reference path escapes bundle')
        data = path.read_bytes()
        if len(data) != entry['size'] or sha(data).lower() != entry['sha256'].lower():
            raise ValueError('Reference integrity failure: ' + name)
        if path.name == '.env' or path.suffix.lower() in ('.db', '.log'):
            raise ValueError('Runtime secret/database/log in reference: ' + name)
        files[name] = data
    for name in RUNTIME:
        files['bas/' + name] = (repository / 'cheiron-procedures' / 'runtime' / name).read_bytes()
    files['__main__.py'] = (repository / 'scenario-bootstrap' / '__main__.py').read_bytes()
    for name, data in files.items():
        if name == '__main__.py' or name.startswith('bas/') and name.endswith('.py'):
            compile(data.decode('utf-8-sig'), name, 'exec')
    result = {
        'package': 'TOUGHPROGRESS_INFRASTRUCTURE', 'version': '0.3', 'safe_mode': True,
        'created_at_utc': datetime.now(timezone.utc).isoformat(),
        'reference_manifest_sha256': sha((reference / 'package_manifest.json').read_bytes()),
        'runtime_source': 'cheiron-procedures/runtime',
        'files': [{'name': name, 'size': len(data), 'sha256': sha(data)}
                  for name, data in sorted(files.items())],
    }
    files['package_manifest.json'] = (json.dumps(result, ensure_ascii=False, indent=2)+'\n').encode()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, suffix='.pyz', delete=False) as stream:
        temporary = Path(stream.name)
    try:
        with ZipFile(temporary, 'w', ZIP_DEFLATED) as archive:
            for name, data in sorted(files.items()):
                archive.writestr(name, data)
        with ZipFile(temporary) as archive:
            if archive.testzip() is not None:
                raise ValueError('Built ZIP CRC verification failed')
            if set(archive.namelist()) != set(files):
                raise ValueError('Built ZIP member list mismatch')
            for entry in result['files']:
                if sha(archive.read(entry['name'])) != entry['sha256']:
                    raise ValueError('Built ZIP hash verification failed')
        os.replace(temporary, output)
    finally:
        temporary.unlink(missing_ok=True)
    digest = sha(output.read_bytes())
    output.with_suffix(output.suffix + '.sha256').write_text(digest+'  '+output.name+'\n', encoding='utf-8')
    return {'package': str(output), 'sha256': digest, 'verified_files': len(result['files']),
            'servers_started': False, 'cheiron_retest_completed': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference-root', type=Path, required=True)
    parser.add_argument('--repository', type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    output = args.output or args.repository / 'scenario-bootstrap' / 'dist' / 'scenario_bootstrap_v0.3.pyz'
    print(json.dumps(build(args.reference_root, args.repository, output), indent=2))


if __name__ == '__main__':
    main()
