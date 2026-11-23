"""Optional Claude API provider for the story texts (« Écrite par » = Claude).

Each student may paste their own Anthropic API key in Réglages. With a key, the studio writes the story texts
directly through the API (no claude.ai tab). Without a key, or when the API fails (no credit, wrong key, busy,
network, refusal), the task goes back to the browser tab exactly as before.

The key lives in data/claude_api.key (mode 600): never in the state sent to the page, never in the reports,
never in the testers' zip (package.py ships no data/ file). Only standard library: nothing to install.
"""
from __future__ import annotations

import json
import os
import pathlib
import urllib.error
import urllib.request

URL = 'https://api.anthropic.com/v1/messages'
VERSION = '2023-06-01'
# « Modèle Claude » of the creation form → API model id
MODELS = {'opus-5.5': 'claude-opus-5-5', 'sonnet-5.5': 'claude-sonnet-5-5', 'fable-5.1': 'claude-fable-5-2'}
DEFAULT_MODEL = 'claude-opus-5-5'
TEST_MODEL = 'claude-haiku-5-5'
MAX_TOKENS = 16000
TIMEOUT = 600
SYSTEM = ('You write short fiction videos for adults with fruit characters (TikTok). Follow the request exactly, '
          'including the requested answer format (JSON included). Answer in the language of the request.')


class ApiError(Exception):
    """kind: 'key' (wrong key), 'credit' (no credit), 'busy' (429/529/5xx), 'network', 'refusal', 'empty', 'other'."""

    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind


def key_file(data: pathlib.Path) -> pathlib.Path:
    return pathlib.Path(data) / 'claude_api.key'


def load(data: pathlib.Path) -> str | None:
    try:
        key = key_file(data).read_text(encoding='utf-8').strip()
    except OSError:
        return None
    return key or None


def store(data: pathlib.Path, key: str | None) -> None:
    """Saves the key (empty or None: removes it). Refuses something that is not an Anthropic API key."""
    path = key_file(data)
    key = (key or '').strip()
    if not key:
        path.unlink(missing_ok=True)
        return
    if not key.startswith('sk-ant-') or len(key) < 40 or any(c.isspace() for c in key):
        raise ValueError('Clé API Claude invalide : elle commence par « sk-ant- » (console.anthropic.com › API Keys).')
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        f.write(key)
    os.replace(tmp, path)


def masked(key: str | None) -> str:
    return ('sk-ant-…' + key[-4:]) if key else ''


def _post(key: str, body: dict, timeout: float) -> dict:
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), method='POST', headers={
        'x-api-key': key, 'anthropic-version': VERSION, 'content-type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read()).get('error', {}).get('message', '')
        except (ValueError, OSError):
            msg = ''
        if e.code in (401, 403):
            raise ApiError('key', 'Clé API refusée par Anthropic (' + str(e.code) + ').') from e
        if e.code == 400 and 'credit' in msg.lower():
            raise ApiError('credit', 'Crédit API Claude épuisé (console.anthropic.com › Billing).') from e
        if e.code in (429, 529) or e.code >= 500:
            raise ApiError('busy', 'API Claude occupée (' + str(e.code) + ').') from e
        raise ApiError('other', 'API Claude : erreur ' + str(e.code) + (' : ' + msg[:160] if msg else '')) from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise ApiError('network', 'API Claude injoignable (réseau).') from e


def generate(key: str, prompt: str, model: str | None = None, timeout: float = TIMEOUT) -> tuple[str, dict]:
    """Sends the prompt, returns (text, usage). Raises ApiError on any failure: the caller then uses the browser."""
    answer = _post(key, {'model': MODELS.get(model or '', DEFAULT_MODEL), 'max_tokens': MAX_TOKENS, 'system': SYSTEM,
                         'messages': [{'role': 'user', 'content': prompt}]}, timeout)
    if answer.get('stop_reason') == 'refusal':
        raise ApiError('refusal', 'Claude (API) a refusé cette demande.')
    text = ''.join(b.get('text', '') for b in answer.get('content', []) if b.get('type') == 'text').strip()
    if not text or answer.get('stop_reason') == 'max_tokens':
        raise ApiError('empty', 'Réponse de l’API Claude vide ou coupée.')
    return text, answer.get('usage', {})


def test(key: str) -> str:
    """Smallest real call (a few hundredths of a cent): proves the key works and has credit."""
    _post(key, {'model': TEST_MODEL, 'max_tokens': 5, 'messages': [{'role': 'user', 'content': 'OK'}]}, 30)
    return 'Clé API Claude valide : les histoires « Écrite par Claude » passeront par l’API.'
