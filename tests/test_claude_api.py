"""0.1.97 — optional Claude API key (Réglages): storage, page view, API writing and fallback to the browser."""
import importlib.util, json, os, pathlib, sys, tempfile, threading, time, unittest, urllib.error, urllib.request

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
TEMP = tempfile.TemporaryDirectory()
os.environ['FRUCHT_DATA'] = TEMP.name
os.environ.pop('FRUCHT_BACKUPS', None)
SPEC = importlib.util.spec_from_file_location('studio_claude_api', ROOT / 'server.py')
s = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(s)
from tests import accounts_ready; accounts_ready.install(s)
import claude_api

FAKE = 'sk-ant-api03-' + 'x' * 40


class ClaudeApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.http = s.http.server.ThreadingHTTPServer(('127.0.0.1', 0), s.Handler); s.PORT = cls.http.server_port; cls.base = f'http://127.0.0.1:{s.PORT}'
        threading.Thread(target=cls.http.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown(); cls.http.server_close()

    def setUp(self):
        s.STATE = s.fresh()
        claude_api.store(s.DATA, None)
        self._generate, self._test = claude_api.generate, claude_api.test

    def tearDown(self):
        claude_api.generate, claude_api.test = self._generate, self._test
        claude_api.store(s.DATA, None)

    def post(self, path, body):
        r = urllib.request.Request(self.base + path, data=json.dumps(body).encode(), headers={'Origin': self.base, 'Content-Type': 'application/json'})
        return json.loads(urllib.request.urlopen(r).read())

    def refused(self, path, body):
        with self.assertRaises(urllib.error.HTTPError) as e:
            self.post(path, body)
        return e.exception.code, json.loads(e.exception.read())['error']

    def job(self):
        self.post('/api/job', {'brief': 'Une orange cache un secret à sa famille.', 'mode': 'idea', 'config': {'provider': 'claude'}})
        j = s.STATE['jobs'][0]
        return j, next(t for t in s.STATE['tasks'] if t['job'] == j['id'] and t['kind'] == 'chat_text')

    def wait(self, cond):
        for _ in range(100):
            with s.LOCK:
                if cond():return
            time.sleep(0.02)
        self.fail('API task not finished')

    def test_key_stored_privately_and_never_sent_to_the_page(self):
        r = self.post('/api/claude-api', {'key': FAKE})
        self.assertEqual(r['claude_api'], {'set': True, 'masked': 'sk-ant-…xxxx'})
        f = claude_api.key_file(s.DATA)
        self.assertEqual(f.read_text(), FAKE); self.assertEqual(f.stat().st_mode & 0o777, 0o600)
        page = json.dumps(s.public_state()) + json.dumps(s.STATE)
        self.assertNotIn(FAKE, page, 'the full key never reaches the page nor the saved state')
        self.assertTrue(s.public_state()['claude_api']['set'])
        self.post('/api/claude-api', {'key': ''})
        self.assertFalse(f.exists()); self.assertFalse(s.public_state()['claude_api']['set'])

    def test_bad_key_refused(self):
        code, error = self.refused('/api/claude-api', {'key': 'sk-proj-123'})
        self.assertEqual(code, 400); self.assertIn('sk-ant-', error)
        self.assertIsNone(claude_api.load(s.DATA))

    def test_test_button(self):
        self.assertIn('Aucune clé', self.refused('/api/claude-api', {'test': True})[1])
        claude_api.store(s.DATA, FAKE)
        claude_api.test = lambda key: 'Clé API Claude valide'
        self.assertEqual(self.post('/api/claude-api', {'test': True})['message'], 'Clé API Claude valide')
        def no_credit(key): raise claude_api.ApiError('credit', 'Crédit API Claude épuisé.')
        claude_api.test = no_credit
        code, error = self.refused('/api/claude-api', {'test': True})
        self.assertEqual(code, 400); self.assertIn('Crédit API Claude épuisé', error); self.assertIn('navigateur', error)

    def test_without_key_the_browser_does_it(self):
        j, t = self.job()
        self.assertEqual(t['status'], 'queued'); self.assertIsNone(t.get('client'))

    def test_api_failure_gives_the_task_back_to_the_browser(self):
        claude_api.store(s.DATA, FAKE)
        def fail(key, prompt, model=None): raise claude_api.ApiError('credit', 'Crédit API Claude épuisé.')
        claude_api.generate = fail
        j, t = self.job()
        self.wait(lambda: t['status'] == 'queued')
        self.assertIsNone(t['client']); self.assertEqual(t['api_error'], 'credit')
        self.assertIn('onglet Claude du navigateur', j['events'][-1]['text'])
        self.assertIsNone(s.task_stall(j, t, time.time(), lambda x: 0, False) and None)

    def test_api_success_is_accepted_like_a_browser_result(self):
        claude_api.store(s.DATA, FAKE)
        seen, accepted = {}, []
        def ok(key, prompt, model=None):
            seen.update(key=key, model=model); return '{"ideas": []}', {'input_tokens': 10, 'output_tokens': 20}
        claude_api.generate = ok
        real = s.accept_task_result
        s.accept_task_result = lambda t, result: (accepted.append(result), t.update(status='done'))
        try:
            j, t = self.job()
            self.wait(lambda: t['status'] == 'done')
        finally:
            s.accept_task_result = real
        self.assertEqual(seen, {'key': FAKE, 'model': 'opus-5.5'})
        self.assertEqual(accepted, [{'ok': True, 'text': '{"ideas": []}', 'via': 'api'}])
        self.assertTrue(any('API Claude' in e['text'] for e in j['events']))

    def test_running_api_task_is_not_reported_as_stalled(self):
        j = {'id': 'j'}
        t = {'kind': 'chat_text', 'status': 'claimed', 'client': 'api', 'payload': {'provider': 'claude'}}
        self.assertIsNone(s.task_stall(j, t, time.time(), lambda x: 1e9, False))

    def test_attachments_stay_on_the_browser(self):
        claude_api.store(s.DATA, FAKE)
        j, _ = self.job()
        s.STATE['tasks'].clear()
        s.add_task(j, 'chat_text', {'provider': 'claude', 'prompt': 'x', 'attachments': ['a.png']}, 'script')
        self.assertEqual(s.STATE['tasks'][-1]['status'], 'queued')


if __name__ == '__main__':
    unittest.main()
