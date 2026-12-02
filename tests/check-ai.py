"""HTTP + provider adapter contract test, no billable API calls."""
import os
if os.environ.get("DATABASE_URL"):raise SystemExit("Unset DATABASE_URL before running local tests.")
import sys, json, os, tempfile, threading, urllib.request, urllib.parse, urllib.error, http.cookiejar
from pathlib import Path
from unittest.mock import patch
from http.server import ThreadingHTTPServer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));import portal
from backend import ai_service
class FakeResponse:
 def __enter__(self):return self
 def __exit__(self,*args):pass
 def read(self,n):return json.dumps({'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':'Inspect a failing regression check.'}]}]}).encode()
class FakeProvider:
 def open(self,req,timeout):
  assert req.full_url=='https://api.openai.com/v1/responses'
  assert req.get_header('Authorization')=='Bearer test-only-key'
  data=json.loads(req.data);assert data['store'] is False and 'tools' not in data and data['max_output_tokens']==1400
  assert 'untrusted data' in data['instructions'];assert 'Synthetic sample' in data['input'];return FakeResponse()
with tempfile.TemporaryDirectory() as temp:
 portal.DB=Path(temp)/'test.db';portal.init();portal.add_user('student','Test Student','TestPassword123','student');portal.add_user('mentor','Test Mentor','TestPassword123','mentor')
 server=ThreadingHTTPServer(('127.0.0.1',0),portal.Handler);threading.Thread(target=server.serve_forever,daemon=True).start();origin=f'http://127.0.0.1:{server.server_port}'
 def browser():return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
 def login(b,name):b.open(urllib.request.Request(origin+'/login',urllib.parse.urlencode({'username':name,'password':'TestPassword123'}).encode(),headers={'Origin':origin})).read()
 def get(b,path):return b.open(origin+path)
 def post(b,p,csrf,org=origin):return b.open(urllib.request.Request(origin+'/api/ai/ask',json.dumps(p).encode(),headers={'Origin':org,'Content-Type':'application/json','X-CWE-CSRF':csrf})).read()
 def reject(fn,status):
  try:fn();raise AssertionError('Expected rejection')
  except urllib.error.HTTPError as e:assert e.code==status,e.code
 try:
  anon=browser();student=browser();mentor=browser();login(student,'student');login(mentor,'mentor')
  reject(lambda:get(anon,'/api/ai/status'),403);reject(lambda:get(mentor,'/api/ai/status'),403)
  with patch.dict(os.environ,{'CWE_AI_PROVIDER':'openai','OPENAI_API_KEY':''}):
   config=json.load(get(student,'/api/ai/status'));assert not config['enabled'];csrf=config['csrf']
   payload={'mode':'debug','role':'DK','trainingMode':'workplace','question':'Help me debug','context':{'brief':'Synthetic sample'},'consent':True}
   reject(lambda:post(student,payload,csrf),503)
  with patch.dict(os.environ,{'CWE_AI_PROVIDER':'openai','OPENAI_API_KEY':'test-only-key'}):
   config=json.load(get(student,'/api/ai/status'));assert config['enabled'] and 'test-only-key' not in json.dumps(config)
   assert "connect-src 'self'" in get(student,'/workplace').headers['Content-Security-Policy'];assert "connect-src 'none'" in get(student,'/runner.js').headers['Content-Security-Policy']
   reject(lambda:post(student,payload,'wrong'),403);reject(lambda:post(student,payload,csrf,'https://other.example'),403);reject(lambda:post(anon,payload,csrf),403);reject(lambda:post(student,{**payload,'consent':False},csrf),400);reject(lambda:post(student,{**payload,'trainingMode':'assessment'},csrf),403)
   # patch only provider factory, not HTTP browser construction
   with patch.object(ai_service.urllib.request,'build_opener',return_value=FakeProvider()):
    for i in range(5):assert json.loads(post(student,payload,csrf))['answer']=='Inspect a failing regression check.'
    reject(lambda:post(student,payload,csrf),429)
    # Client flags cannot bypass the server limit.
    reject(lambda:post(student,{**payload,'developerMode':True},csrf),429)
    with portal.connect() as c:
     uid=c.execute("SELECT id FROM users WHERE username='student'").fetchone()['id']
     c.execute('INSERT INTO ai_test_accounts(user_id) VALUES(?)',(uid,))
    assert json.load(get(student,'/api/ai/status'))['developerMode']
    for i in range(12):assert json.loads(post(student,payload,csrf))['answer']=='Inspect a failing regression check.'
    with portal.connect() as c:c.execute("UPDATE ai_test_settings SET value='false' WHERE setting='enabled'")
    assert not json.load(get(student,'/api/ai/status'))['developerMode']
    reject(lambda:post(student,payload,csrf),429)
 finally:server.shutdown()
# Direct interview adapter tests with mock provider.
with patch.dict(os.environ,{'CWE_AI_PROVIDER':'openai','OPENAI_API_KEY':'test-only-key'}):
 ai_service.per.clear();ai_service.all_calls.clear()
 payload={'mode':'interview_question','role':'DK','trainingMode':'workplace','question':'Generate next question','context':{'number':2,'previousQuestions':['What is a stack?'],'recentAnswers':[{'question':'What is a stack?','answer':'LIFO'}]},'consent':True}
 class InterviewResponse(FakeResponse):
  def read(self,n):return json.dumps({'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':json.dumps({'question':'When would you choose a queue?','topic':'Data structures','difficulty':'intermediate'})}]}]}).encode()
 class InterviewProvider:
  def open(self,req,timeout):
   data=json.loads(req.data);assert 'exactly ONE' in data['instructions'];assert 'LIFO' in data['input'];return InterviewResponse()
 with patch.object(ai_service.urllib.request,'build_opener',return_value=InterviewProvider()):
  answer=ai_service.ask(999,payload);assert answer['question']=='When would you choose a queue?' and 'answer' not in answer
  try:ai_service.ask(999,{**payload,'context':{**payload['context'],'previousQuestions':['When would you choose a queue?']}});raise AssertionError('Expected repeat rejection')
  except ai_service.AIError as exc:assert exc.status==502
print('PASS: authenticated AI endpoints, no-key fallback, consent, CSRF, role/origin checks, worker CSP, mocked provider contract and rate limit.')
