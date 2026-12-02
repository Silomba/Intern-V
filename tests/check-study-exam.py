"""Mocked examination adapter: coverage is internal, never shown to students."""
import os,sys,json,pathlib
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from backend import ai_service
source='A queue follows first-in first-out ordering. A stack follows last-in first-out ordering.'
pairs=[('remember','Define','Define a queue.'),('understand','Explain','Explain how a queue removes items.'),('apply','Apply','Apply queue ordering to items A then B.'),('analyze','Analyze','Analyze how a stack differs from a queue.'),('evaluate','Evaluate','Evaluate which structure is suitable for arrival-order processing.'),('create','Design','Design a hypothetical arrival-order task list.')]
questions=[{'level':lv,'command':cmd,'question':question,'marks':4,'modelAnswer':'Use FIFO for arrival order and LIFO for reverse order.','rubric':[{'criterion':'Correct ordering','marks':4}],'evidence':source} for lv,cmd,question in pairs]
payload={'mode':'study_exam','role':'DK','question':'Generate a practice exam','context':{'document':source},'consent':True,'consentProvider':'groq','trainingMode':'learning'}
class Provider:
    def __init__(self,items):self.items=items
    def open(self,req,timeout):
        request=json.loads(req.data);assert request['response_format']=={'type':'json_object'}
        return self
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def read(self,n):return json.dumps({'choices':[{'message':{'content':json.dumps({'questions':self.items})},'finish_reason':'stop'}]}).encode()
with patch.dict(os.environ,{'CWE_AI_PROVIDER':'groq','GROQ_API_KEY':'mock','CWE_AI_MODEL':'openai/gpt-oss-120b'}):
    with patch.object(ai_service.urllib.request,'build_opener',return_value=Provider(list(reversed(questions)))):
        result=ai_service.ask(1,payload,developer=True)['questions']
        assert result==[{k:v for k,v in q.items() if k not in ('level','command')} for q in questions]
        # Older clients cannot override the balanced examination.
        assert len(ai_service.ask(1,{**payload,'context':{**payload['context'],'level':'remember'}},developer=True)['questions'])==6
    for bad in (questions[:-1],questions[:5]+[questions[0]],questions[:5]+[{**questions[-1],'marks':5}],questions[:5]+[{**questions[-1],'command':'List'}],questions[:5]+[{**questions[-1],'evidence':'Fabricated source evidence.'}],questions[:5]+[{**questions[-1],'modelAnswer':'Bloom taxonomy'}]):
        with patch.object(ai_service.urllib.request,'build_opener',return_value=Provider(bad)):
            try:ai_service.ask(1,payload,developer=True);raise AssertionError('Invalid exam accepted')
            except ai_service.AIError as e:assert e.status==502
assert ai_service.grounded_quote('individuals\nor\ngroups working together','individuals or groups working together')
assert not ai_service.grounded_quote('individuals or groups working together','individuals working together')
print('PASS: all six levels required, ordered questions, private level metadata, marks, rubric and evidence checks')
