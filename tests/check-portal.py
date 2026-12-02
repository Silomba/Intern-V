"""Isolated HTTP smoke test; uses a temporary SQLite database, never real accounts."""
import os
if os.environ.get("DATABASE_URL"):raise SystemExit("Unset DATABASE_URL before running local tests.")
import sys, tempfile, threading, urllib.request, urllib.parse, http.cookiejar, re, importlib.util
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root));import portal
from http.server import ThreadingHTTPServer
with tempfile.TemporaryDirectory() as temp:
 portal.DB=Path(temp)/'test.db';portal.init();portal.add_user('admin','Admin Test','AdminTestPass123','admin');portal.add_user('student','Student Test','StudentTest123','student');portal.add_user('other','Other Test','OtherTestPass123','student')
 server=ThreadingHTTPServer(('127.0.0.1',0),portal.Handler);threading.Thread(target=server.serve_forever,daemon=True).start();origin=f'http://127.0.0.1:{server.server_port}'
 def browser():return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
 def get(b,path):return b.open(origin+path).read().decode()
 def post(b,path,data):return b.open(urllib.request.Request(origin+path,urllib.parse.urlencode(data).encode(),headers={'Origin':origin})).read().decode()
 def csrf(page):return re.search(r'name="csrf" value="([^"]+)"',page).group(1)
 def denied(fn):
  try:fn();raise AssertionError('Expected HTTP 403')
  except urllib.error.HTTPError as e:assert e.code==403,e.code
 a=browser();s=browser();o=browser();m=browser()
 admin=post(a,'/login',dict(username='admin',password='AdminTestPass123'));assert 'Create mentor account' in admin
 post(a,'/mentor',dict(csrf=csrf(admin),username='mentor',name='Mentor Test',password='MentorTestPass123'))
 student=post(s,'/login',dict(username='student',password='StudentTest123'));assert 'my-reviews.js' in student;assert 'CWE_ACCOUNT' in get(s,'/account.js');assert 'projects.js' in get(s,'/workplace');assert 'onboarding.js' in get(s,'/workplace');assert 'openTour' in get(s,'/onboarding.js')
 student_csrf=__import__('json').loads(get(s,'/api/reviews'))['csrf']
 denied(lambda:post(s,'/mentor',dict(csrf=student_csrf,username='bad',name='Bad',password='BadPassword123')))
 denied(lambda:post(s,'/submit',dict(csrf='invalid',label='Invalid',data='{}')))
 student_csrf=__import__('json').loads(get(s,'/api/reviews'))['csrf'];result=post(s,'/submit',dict(csrf=student_csrf,label='Test evidence',data='{"test":true}'));assert 'Test evidence' in get(s,'/api/reviews')
 other=post(o,'/login',dict(username='other',password='OtherTestPass123'));assert 'Test evidence' not in other;denied(lambda:get(o,'/download?id=1'))
 mentor=post(m,'/login',dict(username='mentor',password='MentorTestPass123'));assert 'Test evidence' in mentor;assert get(m,'/download?id=1')=='{"test":true}'
 post(m,'/review',dict(csrf=csrf(mentor),id=1,feedback='Check regression coverage.'));assert 'Check regression coverage.' in get(s,'/api/reviews');post(s,'/logout',dict(csrf=student_csrf));assert 'Create account' in get(s,'/portal') and 'action="/register"' not in get(s,'/portal');server.shutdown();print('PASS: account login, admin mentor creation, student submissions, mentor feedback, logout, CSRF and cross-student access checks.')
