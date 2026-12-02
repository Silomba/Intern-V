"""Mocked Groq adapter checks. No external API requests or billing."""
import os, sys, json, io, urllib.error
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend import ai_service
payload={'mode':'debug','role':'DK','trainingMode':'learning','question':'Explain regression tests','context':{'brief':'Synthetic sample'},'consent':True,'consentProvider':'groq'}
class Response:
 def __init__(self,content,finish='stop'):self.content=content;self.finish=finish
 def __enter__(self):return self
 def __exit__(self,*args):pass
 def read(self,n):return json.dumps({'choices':[{'message':{'content':self.content,'reasoning':'PRIVATE REASONING'},'finish_reason':self.finish}]}).encode()
class Provider:
 def __init__(self,content,structured=False,finish='stop'):self.content=content;self.structured=structured;self.finish=finish
 def open(self,req,timeout):
  assert req.full_url=='https://api.groq.com/openai/v1/chat/completions'
  assert req.get_header('Authorization')=='Bearer mock-groq-key'
  assert req.get_header('User-agent').startswith('Intern-V/')
  data=json.loads(req.data)
  assert data['model']=='openai/gpt-oss-120b' and data['reasoning_effort']=='low'
  assert 'tools' not in data and data['stream'] is False
  assert 'untrusted data' in data['messages'][0]['content']
  assert ('response_format' in data)==self.structured
  if self.structured:assert data['response_format']=={'type':'json_object'}
  return Response(self.content,self.finish)
def reject(p,status):
 try:ai_service.ask(999,p,developer=True);raise AssertionError('Expected rejection')
 except ai_service.AIError as e:assert e.status==status,e.status
with patch.dict(os.environ,{'CWE_AI_PROVIDER':'groq','CWE_AI_MODEL':'openai/gpt-oss-120b','GROQ_API_KEY':'mock-groq-key','OPENAI_API_KEY':'wrong-provider-key'}):
 assert ai_service.configured() and ai_service.provider_name()=='Groq'
 reject({**payload,'consentProvider':'openai'},409)
 reject({**payload,'consentProvider':None},409)
 reject({**payload,'consent':False},400)
 reject({**payload,'trainingMode':'assessment'},403)
 with patch.object(ai_service.urllib.request,'build_opener',return_value=Provider('Check a failing test.')):
  result=ai_service.ask(999,payload,developer=True)
  assert result['answer']=='Check a failing test.' and result['provider']=='groq' and 'PRIVATE REASONING' not in str(result)
 interview={**payload,'mode':'interview_question','context':{'number':1,'previousQuestions':[],'recentAnswers':[]}}
 question={'question':'How does a hash table handle collisions?','topic':'Data structures','difficulty':'foundation'}
 with patch.object(ai_service.urllib.request,'build_opener',return_value=Provider(json.dumps(question),True)):
  assert ai_service.ask(999,interview,developer=True)['question']==question['question']
  reject({**interview,'context':{**interview['context'],'previousQuestions':[question['question']]}},502)
 evaluation={**payload,'mode':'interview_evaluation','context':{'interviewQuestion':'What is a stack?','submittedAnswer':'A LIFO data structure.'}}
 grade={'score':95,'feedback':'Accurate ordering.','modelAnswer':'A stack uses LIFO.','improvement':'Add an example.'}
 with patch.object(ai_service.urllib.request,'build_opener',return_value=Provider(json.dumps(grade),True)):
  assert ai_service.ask(999,evaluation,developer=True)['evaluation']==grade
 with patch.object(ai_service.urllib.request,'build_opener',return_value=Provider(json.dumps({**grade,'score':101}),True)):
  reject(evaluation,502)
 with patch.object(ai_service.urllib.request,'build_opener',return_value=Provider(json.dumps({**grade,'score':True}),True)):
  reject(evaluation,502)
 reject({**evaluation,'context':{'interviewQuestion':'What is a stack?','submittedAnswer':''}},400)
 review={**payload,'mode':'code_review'}
 report={'summary':'Check tests','verdict':'insufficient_evidence','findings':[],'next_step':'Record tests.'}
 with patch.object(ai_service.urllib.request,'build_opener',return_value=Provider(json.dumps(report),True)):
  assert ai_service.ask(999,review,developer=True)['report']==report
 with patch.object(ai_service.urllib.request,'build_opener',return_value=Provider(json.dumps(report),True,'length')):
  reject(review,502)
 class Limited:
  def open(self,req,timeout):raise urllib.error.HTTPError(req.full_url,429,'Rate limited',{'Retry-After':'12'},io.BytesIO(b'{"error":{"code":"rate_limit_exceeded"}}'))
 with patch.object(ai_service.urllib.request,'build_opener',return_value=Limited()):
  try:ai_service.ask(999,payload,developer=True);raise AssertionError('Expected limit')
  except ai_service.AIError as e:assert e.status==429 and '12 seconds' in str(e)
 ai_service.COOLDOWN.clear()
 class Forbidden:
  def __init__(self,body):self.body=body
  def open(self,req,timeout):raise urllib.error.HTTPError(req.full_url,403,'Forbidden',{},io.BytesIO(self.body))
 for body,expected in [(b'{"error":{"code":"model_permission_blocked_org","type":"permissions_error"}}','organization settings'),(b'{"error":{"code":"model_permission_blocked_project"}}','project settings'),(b'{"error":{"code":"model_terms_required"}}','model terms'),(b'error code: 1010','gateway rejected')]:
  with patch.object(ai_service.urllib.request,'build_opener',return_value=Forbidden(body)):
   try:ai_service.ask(999,payload,developer=True);raise AssertionError('Expected forbidden response')
   except ai_service.AIError as e:assert e.status==502 and expected in str(e)
 with patch.dict(os.environ,{'GROQ_API_KEY':''}):assert not ai_service.configured() and 'GROQ_API_KEY' in ai_service.configuration_error()
 with patch.dict(os.environ,{'CWE_AI_MODEL':'gpt-5-mini'}):assert not ai_service.configured() and 'OpenAI API' in ai_service.configuration_error()
print('PASS: Groq endpoint, provider consent, isolated credentials, structured reviews/interviews, rate limits and no reasoning exposure.')
