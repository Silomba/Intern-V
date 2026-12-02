"""Mocked exam adapter, no real API calls."""
import os,sys,json,pathlib
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from backend import ai_service
source='A queue follows first-in first-out ordering. A stack follows last-in first-out ordering.'
q={'level':'analyze','command':'Analyze','question':'Analyze how queue ordering differs from stack ordering.','marks':4,'modelAnswer':'Queues remove the earliest item; stacks remove the latest item.','rubric':[{'criterion':'Queue ordering','marks':2},{'criterion':'Stack ordering','marks':2}],'evidence':'A queue follows first-in first-out ordering. A stack follows last-in first-out ordering.'}
payload={'mode':'study_exam','role':'DK','question':'Generate a practice exam','context':{'excerpt':source,'level':'analyze'},'consent':True,'consentProvider':'groq','trainingMode':'learning'}
class Provider:
    def __init__(self,item):self.item=item
    def open(self,req,timeout):
        request=json.loads(req.data);assert request['response_format']=={'type':'json_object'}
        return self
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def read(self,n):return json.dumps({'choices':[{'message':{'content':json.dumps({'questions':[self.item]})},'finish_reason':'stop'}]}).encode()
with patch.dict(os.environ,{'CWE_AI_PROVIDER':'groq','GROQ_API_KEY':'mock','CWE_AI_MODEL':'openai/gpt-oss-120b'}):
    with patch.object(ai_service.urllib.request,'build_opener',return_value=Provider(q)):
        assert ai_service.ask(1,payload,developer=True)['questions']==[q]
    for bad in ({**q,'marks':5},{**q,'command':'Create'},{**q,'evidence':'Fabricated source evidence.'},{**q,'level':'create'}):
        with patch.object(ai_service.urllib.request,'build_opener',return_value=Provider(bad)):
            try:ai_service.ask(1,payload,developer=True);raise AssertionError('Invalid exam accepted')
            except ai_service.AIError as e:assert e.status==502
print('PASS: Bloom level, command, exact excerpt, marks and rubric validation')
