"""Read-only production smoke: no accounts, sessions, email or AI requests are created."""
import hashlib
import pathlib
import sys
import urllib.error
import urllib.request

BASE = 'https://intern-v.onrender.com'
ROOT = pathlib.Path(__file__).resolve().parents[1]
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

opener = urllib.request.build_opener(NoRedirect())
failures = []
def check(path, expected, marker=None, local=None, redirect=None):
    try:
        request = urllib.request.Request(BASE + path, headers={'User-Agent': 'Intern-V production smoke/1.0', 'Accept-Encoding': 'identity'})
        try:
            response = opener.open(request, timeout=65)
        except urllib.error.HTTPError as exc:
            response = exc
        with response:
            status = response.code
            headers = response.headers
            data = response.read(2 * 1024 * 1024)
        assert status == expected, f'HTTP {status}; expected {expected}'
        if marker is not None:
            assert marker in data, 'expected content missing'
        if redirect is not None:
            assert headers.get('Location') == redirect, 'unexpected redirect'
        if local:
            assert hashlib.sha256(data).digest() == hashlib.sha256((ROOT / local).read_bytes()).digest(), 'deployed asset differs from tested commit'
        if path == '/login':
            assert headers.get('X-Content-Type-Options') == 'nosniff', 'missing nosniff'
            assert headers.get('X-Frame-Options') == 'DENY', 'missing frame protection'
            assert 'no-store' in headers.get('Cache-Control', ''), 'missing no-store'
        print(f'PASS {path} HTTP {status}')
    except Exception as exc:
        failures.append(path)
        print(f'FAIL {path}: {type(exc).__name__}: {exc}')
check('/health', 200, b'ok')
check('/', 200, b'action="/login"')
check('/login', 200, b'action="/login"')
check('/register', 200, b'action="/register"')
check('/forgot-password', 200, b'Forgot your password')
check('/privacy', 200)
check('/profile', 303, redirect='/login')
check('/account-data', 303, redirect='/login')
check('/my-library', 303, redirect='/login')
check('/admin/email', 303, redirect='/login')
for route in ('/api/backup', '/api/ai/status', '/api/announcement', '/account-data/export', '/account.js'):
    check(route, 403)
for name in ('styles.css', 'platform-upgrade.js', 'account-lifecycle.js', 'study-library.js', 'easy-workplace.js', 'app.js'):
    check('/' + name, 200, local='web/' + name)
check('/smoke-nonexistent-page', 404)
if failures:
    print('FAILED CHECKS: ' + ', '.join(failures))
    sys.exit(1)
print('PASS: all 22 read-only production smoke checks')
