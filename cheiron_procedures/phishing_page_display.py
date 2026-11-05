#!/usr/bin/env python3
"""CHEIRON BAS Procedure 2: local simulated phishing-page display."""
import ipaddress
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(os.environ.get('TEMP') or os.environ.get('TMP') or '.') / 'toughprogress_bas'
OUTPUT = BASE / 'phishing_page_display.json'
PREVIOUS = BASE / 'infrastructure_check.json'
MODULE = 'PHISHING_PAGE_DISPLAY'


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def save(data):
    BASE.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(data, ensure_ascii=False, indent=2))


def main():
    data = {'status': 'failed', 'module': MODULE, 'page_url': None,
            'url_accessible': False, 'browser_launch_requested': False,
            'browser_display_confirmed': False, 'email_sent': False,
            'reproduction_level': 'context', 'timestamp': timestamp(), 'safe_mode': True}
    try:
        if os.name != 'nt':
            raise RuntimeError('This procedure requires Windows.')
        if not PREVIOUS.is_file():
            raise RuntimeError(f'Missing prerequisite: {PREVIOUS}')
        prev = json.loads(PREVIOUS.read_text(encoding='utf-8-sig'))
        if not (prev.get('status') == 'success' and prev.get('module') == 'INFRASTRUCTURE_CHECK' and prev.get('safe_mode') is True):
            raise RuntimeError('Infrastructure Check prerequisite did not pass.')

        url = os.environ.get('PHISHING_PAGE_URL', 'http://127.0.0.1:8080/index.html').strip()
        data['page_url'] = url
        parsed = urllib.parse.urlsplit(url)
        host = parsed.hostname
        if parsed.scheme not in ('http', 'https') or not host or parsed.username or parsed.password:
            raise ValueError('Invalid page URL.')
        if parsed.scheme == 'http':
            if host != 'localhost':
                try:
                    if not ipaddress.ip_address(host).is_loopback:
                        raise ValueError('HTTP permitted only for local loopback test URLs.')
                except ValueError as exc:
                    raise ValueError('HTTP permitted only for local loopback test URLs.') from exc
        if parsed.scheme == 'https' and host not in ('localhost', '127.0.0.1', '::1'):
            raise ValueError('Remote HTTPS hosts require an explicitly reviewed allowlist.')

        timeout = float(os.environ.get('BROWSER_LAUNCH_TIMEOUT', '10'))
        if not 1 <= timeout <= 60:
            raise ValueError('BROWSER_LAUNCH_TIMEOUT must be between 1 and 60 seconds.')
        req = urllib.request.Request(url, headers={'User-Agent': 'CHEIRON-BAS-Safe-Check/1.0'})
        with urllib.request.urlopen(req, timeout=timeout) as response:
            if response.status != 200:
                raise RuntimeError(f'Page returned HTTP {response.status}')
            # Limit reading to a small sample; no archive or additional resource fetching.
            response.read(512)
        data['url_accessible'] = True
        # webbrowser.open returns whether a browser accepted the request, not whether a visible window appeared.
        launched = bool(webbrowser.open(url, new=2, autoraise=False))
        data['browser_launch_requested'] = True
        data['browser_launch_accepted'] = launched
        data['status'] = 'success'
        save(data)
        return 0
    except Exception as exc:
        data['error'] = f'{type(exc).__name__}: {exc}'
        save(data)
        return 1


if __name__ == '__main__':
    sys.exit(main())
