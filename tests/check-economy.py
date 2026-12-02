"""Private exact-cache isolation and quota regression (mocked provider)."""
import os, sys, tempfile
from pathlib import Path
from unittest.mock import patch
if os.environ.get('DATABASE_URL'):raise SystemExit('Unset DATABASE_URL before tests.')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import portal
from backend import ai_service
with tempfile.TemporaryDirectory() as tmp:
    portal.DB=Path(tmp)/'economy.sqlite3';portal.init();portal.CLOUD=True
    portal.add_user('one','One','ExamplePassword123','student');portal.add_user('two','Two','ExamplePassword123','student')
    with portal.connect() as c:
        one=c.execute("SELECT id,role FROM users WHERE username='one'").fetchone()
        two=c.execute("SELECT id,role FROM users WHERE username='two'").fetchone()
    payload={'mode':'task_mentor','role':'DK','trainingMode':'learning','question':'Help me start','context':{'taskKey':'ticket:ENG-101','hintLevel':1,'intent':'start','brief':'Example'},'consent':True,'consentProvider':'groq'}
    with patch.dict(os.environ,{'CWE_AI_PROVIDER':'groq','GROQ_API_KEY':'mock-key','CWE_AI_MODEL':'openai/gpt-oss-120b'}),patch.object(ai_service,'ask',return_value={'answer':'A hint','provider':'groq','model':'openai/gpt-oss-120b','incomplete':False}) as ask:
        assert not portal.call_ai(one,payload).get('cached')
        assert portal.call_ai(one,payload)['cached']
        assert ask.call_count==1
        assert not portal.call_ai(two,payload).get('cached') and ask.call_count==2
        for change in ({'consent':False},{'trainingMode':'assessment'},{'consentProvider':'openai'}):
            try:portal.call_ai(one,{**payload,**change});raise AssertionError('Expected rejection')
            except ai_service.AIError:pass
        with portal.connect() as c:
            c.execute('UPDATE ai_response_cache SET expires=0 WHERE user_id=?',(one['id'],))
        assert not portal.call_ai(one,payload).get('cached') and ask.call_count==3
        with portal.connect() as c:
            assert c.execute('SELECT hits FROM ai_usage_daily WHERE mode=?',('task_mentor',)).fetchone()['hits']==1
print('PASS: private exact cache, expiry, consent, assessment restrictions and hit metrics.')
