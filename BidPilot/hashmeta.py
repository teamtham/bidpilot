"""Owner-authorized connection to the website drafting service."""
import base64
import email.message
import shutil
import subprocess
import tempfile
import hashlib
import json
import os
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

MCP = 'https://app.hashmeta.ai/api/mcp'
AUTHORIZE = 'https://app.hashmeta.ai/oauth/mcp'
TOKEN = 'https://app.hashmeta.ai/api/mcp-oauth/token'
REGISTER = 'https://app.hashmeta.ai/api/mcp-oauth/register'


class ConnectionError(Exception):
    pass


def _curl_request(curl, url, body, headers):
    """POST with the system curl (what worked from the owner's Mac). Headers,
    including the token, go in through stdin so they never show in ps."""
    config = ''.join('header = "%s: %s"\n' % (k, str(v).replace('\\', '').replace('"', '')) for k, v in headers.items())
    with tempfile.NamedTemporaryFile(delete=False) as f:
        f.write(body)
        body_path = f.name
    try:
        done = subprocess.run([curl, '--disable', '--silent', '--show-error', '--proto', '=https', '--max-time', '20',
                               '--dump-header', '-', '--config', '-', '--request', 'POST',
                               '--data-binary', '@' + body_path, url],
                              input=config.encode(), capture_output=True, timeout=30)
    finally:
        os.unlink(body_path)
    if done.returncode:
        raise ConnectionError('curl %d: %s' % (done.returncode, done.stderr.decode(errors='replace').strip()[:160]))
    out = done.stdout.replace(b'\r\n', b'\n')
    head, _, text = out.partition(b'\n\n')
    while text.startswith(b'HTTP/'):  # 100 Continue or a proxy's CONNECT reply came first
        head, _, text = text.partition(b'\n\n')
    lines = head.decode(errors='replace').split('\n')
    status = int(lines[0].split()[1])
    message = email.message.Message()
    for line in lines[1:]:
        if ':' in line:
            k, v = line.split(':', 1)
            message[k.strip()] = v.strip()
    if status >= 400:
        raise urllib.error.HTTPError(url, status, text.decode(errors='replace')[:160], message, None)
    return text, message


def parse_response(raw, request_id):
    text = raw.decode() if isinstance(raw, bytes) else raw
    try:
        message = json.loads(text)
        return message
    except ValueError:
        for line in text.splitlines():
            if line.startswith('data:'):
                try:
                    message = json.loads(line[5:].strip())
                    if message.get('id') == request_id:
                        return message
                except (ValueError, AttributeError):
                    continue
    raise ConnectionError('Invalid service response')


class Client:
    def __init__(self, db_path):
        self.token_file = Path(os.environ.get('HASHMETA_TOKEN_FILE') or Path(db_path).parent / 'hashmeta_token.json')
        self.pending = {}
        self.lock = threading.RLock()
        self.session = None
        self.counter = 0
        self.reconnect = False

    def _load(self):
        try:
            return json.loads(self.token_file.read_text())
        except (OSError, ValueError):
            return {}

    def _save(self, data):
        self.token_file.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(self.token_file), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w') as f:
            os.fchmod(f.fileno(), 0o600)
            json.dump(data, f)

    def connected(self):
        return bool(os.environ.get('HASHMETA_API_TOKEN') or (not self.reconnect and self._load().get('refresh_token')))

    @staticmethod
    def _request(url, data, headers=None, form=False):
        raw = urllib.parse.urlencode(data).encode() if form else json.dumps(data).encode()
        headers = dict(headers or {})
        headers['Content-Type'] = 'application/x-www-form-urlencoded' if form else 'application/json'
        headers.setdefault('User-Agent', 'BidPilot/1.0')
        curl = shutil.which('curl')
        if curl and os.environ.get('HASHMETA_CURL', '1') != '0':
            return _curl_request(curl, url, raw, headers)
        req = urllib.request.Request(url, raw, headers)
        with urllib.request.urlopen(req, timeout=20) as response:
            return response.read(), response.headers

    def start_login(self):
        base = os.environ.get('BIDPILOT_PUBLIC_URL', '').rstrip('/')
        parts = urllib.parse.urlsplit(base)
        if parts.scheme != 'https' or not parts.hostname or parts.path or parts.query or parts.fragment:
            raise ConnectionError('Set BIDPILOT_PUBLIC_URL to the public HTTPS origin')
        redirect = base + '/hashmeta/callback'
        with self.lock:
            token = self._load()
            client_id = token.get('client_id') if token.get('redirect_uri') == redirect else None
            if not client_id:
                raw, _ = self._request(REGISTER, {'client_name': 'BidPilot', 'redirect_uris': [redirect],
                    'grant_types': ['authorization_code', 'refresh_token'], 'response_types': ['code'],
                    'token_endpoint_auth_method': 'none', 'scope': 'mcp'})
                client_id = json.loads(raw)['client_id']
            state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(64)
            self.pending = {state: (time.time() + 600, verifier, client_id, redirect)}
            challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
            return AUTHORIZE + '?' + urllib.parse.urlencode({'response_type': 'code', 'client_id': client_id,
                'redirect_uri': redirect, 'scope': 'mcp', 'state': state, 'code_challenge': challenge,
                'code_challenge_method': 'S256', 'resource': MCP})

    def finish_login(self, query):
        with self.lock:
            state = (query.get('state') or [''])[0]
            pending = self.pending.pop(state, None)
            if not pending or pending[0] < time.time():
                raise ConnectionError('Invalid or expired authorization state')
            code = (query.get('code') or [''])[0]
            if not code:
                raise ConnectionError('Missing authorization code')
            _, verifier, client_id, redirect = pending
            raw, _ = self._request(TOKEN, {'grant_type': 'authorization_code', 'code': code,
                'client_id': client_id, 'redirect_uri': redirect, 'code_verifier': verifier, 'resource': MCP}, form=True)
            data = json.loads(raw)
            self._save({'client_id': client_id, 'redirect_uri': redirect, 'access_token': data['access_token'],
                        'refresh_token': data.get('refresh_token'), 'expires_at': time.time() + data.get('expires_in', 3600)})
            self.reconnect = False
            self.session = None

    def _token(self, refresh=False):
        api = os.environ.get('HASHMETA_API_TOKEN')
        if api:
            return api
        data = self._load()
        if refresh or data.get('expires_at', 0) <= time.time() + 60:
            try:
                raw, _ = self._request(TOKEN, {'grant_type': 'refresh_token', 'client_id': data['client_id'],
                    'refresh_token': data['refresh_token'], 'resource': MCP}, form=True)
                result = json.loads(raw)
                data.update(access_token=result['access_token'], refresh_token=result.get('refresh_token', data['refresh_token']),
                            expires_at=time.time() + result.get('expires_in', 3600))
                self._save(data)
                self.reconnect = False
            except Exception as exc:
                self.reconnect = True
                raise ConnectionError('Reconnect Hashmeta') from exc
        return data['access_token']

    def _rpc(self, method, params, notification=False):
        self.counter += 1
        ident = self.counter
        payload = {'jsonrpc': '2.0', 'method': method, 'params': params}
        if not notification:
            payload['id'] = ident
        for retry in range(2):
            headers = {'Accept': 'application/json, text/event-stream', 'Authorization': 'Bearer ' + self._token(refresh=bool(retry))}
            if self.session:
                headers['Mcp-Session-Id'] = self.session
            try:
                raw, response_headers = self._request(MCP, payload, headers)
                self.session = response_headers.get('Mcp-Session-Id') or self.session
                if notification:
                    return None
                result = parse_response(raw, ident)
                if result.get('error'):
                    raise ConnectionError('Service error: ' + json.dumps(result.get('error'))[:160])
                return result['result']
            except urllib.error.HTTPError as exc:
                if exc.code != 401 or retry or os.environ.get('HASHMETA_API_TOKEN'):
                    raise
        raise ConnectionError('Authorization failed')

    def _initialize(self):
        self.session = None
        self._rpc('initialize', {'protocolVersion': '2025-06-18', 'capabilities': {},
                                 'clientInfo': {'name': 'BidPilot', 'version': '1'}})
        self._rpc('notifications/initialized', {}, notification=True)

    def call(self, name, arguments):
        with self.lock:
            for attempt in range(2):
                try:
                    if not self.session:
                        self._initialize()
                    result = self._rpc('tools/call', {'name': name, 'arguments': arguments})
                    if result.get('isError'):
                        detail = ((result.get('content') or [{}])[0].get('text') or '')[:160]
                        raise ConnectionError(name + ' failed: ' + detail)
                    content = result['content'][0]['text']
                    try:
                        return json.loads(content)
                    except ValueError:
                        return content
                except (urllib.error.HTTPError, ConnectionError) as exc:
                    if attempt or (isinstance(exc, urllib.error.HTTPError) and exc.code not in (400, 404, 409)):
                        raise
                    self.session = None
