"""Mocked examination provider. No live calls or personal data."""
import os,sys,json,pathlib
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from backend import ai_service
source='A queue follows first-in first-out ordering. A stack follows last-in first-out ordering.'
verbs=['Define','Explain','Apply','Analyze','Evaluate','Design']
qs=[v+' how the supplied structures work.' for v in verbs]
questions=[{'question':q,'modelAnswer':'Use FIFO for arrival order and LIFO for reverse order.','criteria':['Correct ordering','Reasoning'],'source':1} for q in qs]
payload={'mode':'study_exam','role':'DK','question':'Generate a practice exam','context':{'document':source},'consent':True,'consentProvider':'groq','trainingMode':'learning'}
class Provider:
    def __init__(self,items):self.items=items
    def open(self,req,timeout):
        request=json.loads(req.data);assert request['response_format']=={'type':'json_object'}
        assert ''.join(p['text'] for p in json.loads(request['messages'][1]['content'])['context']['passages'])==source
        return self
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def read(self,n):return json.dumps({'choices':[{'message':{'content':json.dumps({'questions':self.items})},'finish_reason':'stop'}]}).encode()
with patch.dict(os.environ,{'CWE_AI_PROVIDER':'groq','GROQ_API_KEY':'mock','CWE_AI_MODEL':'openai/gpt-oss-120b'}):
    with patch.object(ai_service.urllib.request,'build_opener',return_value=Provider(list(reversed(questions)))):
        result=ai_service.ask(1,payload,developer=True)['questions']
        assert [q['question'] for q in result]==qs
        assert [q['marks'] for q in result]==[2,4,4,6,6,8]
        assert all(sum(c['marks'] for c in q['rubric'])==q['marks'] and q['evidence']==source for q in result)
        assert all('level' not in q for q in result)
    normalized=[{**questions[0],'question':'1. define how the supplied structures work.','source':'1'},*questions[1:]]
    with patch.object(ai_service.urllib.request,'build_opener',return_value=Provider(normalized)):
        assert ai_service.ask(1,payload,developer=True)['questions'][0]['question']==qs[0]
    for bad in (questions[:-1],questions[:5]+[questions[0]],questions[:5]+[{**questions[-1],'source':99}],questions[:5]+[{**questions[-1],'criteria':[]}],questions[:5]+[{**questions[-1],'modelAnswer':'Bloom taxonomy'}]):
        with patch.object(ai_service.urllib.request,'build_opener',return_value=Provider(bad)):
            try:ai_service.ask(1,payload,developer=True);raise AssertionError('Invalid exam accepted')
            except ai_service.AIError as e:assert e.status==502
long_source=source*200
assert ''.join(x['text'] for x in ai_service.exam_passages(long_source))==long_source
assert ai_service.grounded_quote('individuals\nor\ngroups working together','individuals or groups working together')
print('PASS: all six commands, full source coverage, server marks, valid references and normalized formatting')
