"""Exercise the WSGI HTTPS gateway using a temporary SQLite test database.
PostgreSQL and live HTTPS require a provisioned service and separate smoke test.
"""
import os
os.environ['CWE_STUDENT_EMAIL_VERIFICATION']='true'
if os.environ.get("DATABASE_URL"):raise SystemExit("Unset DATABASE_URL before running local tests.")
import io, json, os, sys, tempfile, urllib.parse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import portal, cloud
from backend import registration
from wsgiref.util import setup_testing_defaults
from wsgiref.validate import validator
with tempfile.TemporaryDirectory() as tmp:
    portal.DB=Path(tmp)/'cloud-test.sqlite3';portal.init()
    os.environ.pop('RESEND_API_KEY',None);os.environ.pop('CWE_EMAIL_FROM',None)
    app=validator(cloud.make_app('https://beta.example.test'))
    origin='https://beta.example.test';host='beta.example.test'
    def request(path,method='GET',form=None,body=None,cookie='',csrf='',org=origin,hostname=host,backup_version=None):
        env={};setup_testing_defaults(env);p=urllib.parse.urlsplit(path)
        if form is not None:raw=urllib.parse.urlencode(form).encode();kind='application/x-www-form-urlencoded'
        elif body is not None:raw=json.dumps(body).encode();kind='application/json'
        else:raw=b'';kind=''
        env.update(PATH_INFO=p.path,QUERY_STRING=p.query,REQUEST_METHOD=method,HTTP_HOST=hostname,HTTP_COOKIE=cookie,HTTP_ORIGIN=org,HTTP_X_CWE_CSRF=csrf,CONTENT_LENGTH=str(len(raw)),CONTENT_TYPE=kind,**{'wsgi.input':io.BytesIO(raw),'wsgi.url_scheme':'https'})
        if backup_version is not None:env['HTTP_X_CWE_BACKUP_VERSION']=backup_version
        out=[]
        it=app(env,lambda status,headers,exc_info=None:out.extend([int(status.split()[0]),dict(headers)]))
        try:data=b''.join(it)
        finally:it.close()
        return (*out,data)
    def register(name,email):return request('/register','POST',form={'username':name,'name':name,'password':'TestingPassword123!','email':email})
    for invalid in ('abcde','abcdef','abc de'):
        assert request('/register','POST',form={'username':'invalidpw','name':'Invalid','password':invalid,'email':'invalidpw@example.test'})[0]==400
    for good in ('Abcdef','abcdef1','abcde!','Test1!'):
        assert portal.valid_password(good) and not portal.valid_password(good,'admin')
    assert request('/health')[0]==200
    assert request('/',hostname='evil.example')[0]==403
    assert request('/portal.py')[0]==404
    assert request('/workplace')[0]==303
    assert request('/portal')[0]==200
    login_page=request('/login')[2]
    register_page=request('/register')[2]
    assert b'action="/login"' in login_page and b'action="/register"' not in login_page
    assert b'href="/register"' in login_page
    assert b'action="/register"' in register_page and b'action="/login"' not in register_page
    assert b'href="/login"' in register_page
    assert b'autocomplete="current-password"' in login_page
    assert b'autocomplete="new-password"' in register_page
    assert request('/login','POST',form={'username':'nonexistent','password':'WrongPassword123'})[0]==403
    assert b'portal-brand' in request('/portal')[2]
    assert b'CodeWithEli / Review portal' not in request('/portal')[2]
    assert request('/portal')[1]['Referrer-Policy']=='same-origin'
    assert request('/register','POST',form={'username':'blocked','name':'Blocked','password':'TestingPassword123!','email':'blocked@example.test'},org='null')[0]==403
    assert request('/register','POST',form={'username':'blocked','name':'Blocked','password':'TestingPassword123!','email':'blocked@example.test'},org='https://evil.example')[0]==403
    assert register('alice','wrong')[0]==400
    assert register('alice','alice@example.test')[0]==200
    assert register('bob','bob@example.test')[0]==200
    assert register('duplicate','ALICE@example.test')[0]==400
    assert b'Beta invitation code' not in request('/portal')[2]
    assert request('/register','POST',form={'username':'bot','name':'Bot','password':'TestingPassword123!','email':'bot@example.test','website':'spam'})[0]==400
    portal.add_user('admin','Admin','TestingPassword123!','admin')
    def login(name):
        status,h,_=request('/login','POST',form={'username':name,'password':'TestingPassword123!'})
        assert status==303 and h['Location']=='/workplace' and 'Secure' in h['Set-Cookie'] and 'HttpOnly' in h['Set-Cookie']
        cookie=h['Set-Cookie'].split(';')[0];data=json.loads(request('/api/ai/status',cookie=cookie)[2]);return cookie,data['csrf']
    a,ac=login('alice');b,bc=login('bob')
    assert request('/workplace',cookie=a)[0]==200
    assert request('/portal',cookie=a)[1]['Location']=='/workplace'
    assert request('/register',cookie=a)[1]['Location']=='/workplace'
    assert request('/api/reviews')[0]==403
    payload={'kind':'assignment','workId':'ENG-101','title':'Test evidence','snapshot':{'complete':True,'notes':'Synthetic review'},'comment':'Please review'}
    assert request('/api/reviews','POST',body=payload,cookie=a,csrf='wrong')[0]==403
    assert request('/api/reviews','POST',body={**payload,'snapshot':{'complete':False}},cookie=a,csrf=ac)[0]==400
    assert request('/api/reviews','POST',body=payload,cookie=a,csrf=ac)[0]==201
    assert request('/api/reviews','POST',body=payload,cookie=a,csrf=ac)[0]==409
    assert len(json.loads(request('/api/reviews',cookie=a)[2])['items'])==1
    assert json.loads(request('/api/reviews',cookie=b)[2])['items']==[]
    eli_payload={**payload,'title':'ELI review test','snapshot':{**payload['snapshot'],'complete':False},'trainingMode':'workplace','liveConsent':False,'criteria':['Check boundary inputs']}
    assert request('/api/mentor/review','POST',body=eli_payload,cookie=a,csrf='wrong')[0]==403
    assert request('/api/mentor/review','POST',body={**eli_payload,'trainingMode':'assessment'},cookie=a,csrf=ac)[0]==403
    assert request('/api/mentor/review','POST',body=eli_payload,cookie=a,csrf=ac)[0]==201
    items=json.loads(request('/api/reviews',cookie=a)[2])['items']
    assert items[0]['feedback'][0]['mentor']=='ELI' and items[0]['feedback'][0]['source']=='local'
    assert 'not a live AI review' in items[0]['feedback'][0]['text']
    assert request('/api/mentor/review','POST',body=eli_payload,cookie=a,csrf=ac)[0]==409
    # Mock live provider. No external request or billing.
    original_configured=portal.ai_service.configured
    original_ask=portal.ai_service.ask
    try:
        portal.ai_service.configured=lambda:True
        portal.ai_service.ask=lambda uid,data:{'report':{'summary':'Add a boundary test.','verdict':'insufficient_evidence','findings':[{'category':'testing','severity':'minor','title':'Boundary test','file':None,'line':None,'evidence':'No individual test evidence.','recommendation':'Add a boundary test.'}],'next_step':'Record results.'},'incomplete':False}
        live_payload={**eli_payload,'title':'Mock live review','liveConsent':True}
        assert request('/api/mentor/review','POST',body=live_payload,cookie=a,csrf=ac)[0]==201
        saved=json.loads(request('/api/reviews',cookie=a)[2])['items'][0]['feedback'][0]
        assert saved['source']=='live' and 'boundary test' in saved['text'] and saved['report']['findings'][0]['category']=='testing'
        def quota_error(uid,data):raise portal.ai_service.AIError('Mock provider quota exhausted.',429)
        live_mock=portal.ai_service.ask
        portal.ai_service.ask=quota_error
        fallback={**live_payload,'title':'Mock quota fallback'}
        status,_,reply=request('/api/mentor/review','POST',body=fallback,cookie=a,csrf=ac)
        assert status==201 and 'quota' in json.loads(reply)['notice']
        offline=json.loads(request('/api/reviews',cookie=a)[2])['items'][0]
        assert offline['feedback'][0]['source']=='local' and offline['retryLive']
        retry={'retryId':offline['id'],'trainingMode':'workplace','liveConsent':True}
        assert request('/api/mentor/review','POST',body=retry,cookie=b,csrf=bc)[0]==404
        portal.ai_service.ask=live_mock
        status,_,reply=request('/api/mentor/review','POST',body=retry,cookie=a,csrf=ac)
        assert status==201 and json.loads(reply)['id']==offline['id']
        assert json.loads(request('/api/reviews',cookie=a)[2])['items'][0]['feedback'][0]['source']=='live'
    finally:
        portal.ai_service.configured=original_configured
        portal.ai_service.ask=original_ask
    assert json.loads(request('/api/reviews',cookie=b)[2])['items']==[]
    assert 'unsafe-eval' not in request('/workplace',cookie=a)[1]['Content-Security-Policy']
    assert "connect-src 'none'" in request('/runner.js')[1]['Content-Security-Policy']
    snapshot={'name':'Alice','records':{},'repos':{},'events':[]}
    assert request('/api/backup','POST',body=snapshot,cookie=a,csrf='wrong')[0]==403
    assert request('/api/backup','POST',body=snapshot,cookie=a,csrf=ac,org='https://evil.example')[0]==403
    assert request('/api/backup','POST',body=snapshot,cookie=a,csrf=ac)[0]==200
    assert json.loads(request('/api/backup',cookie=a)[2])['snapshot']==snapshot
    assert json.loads(request('/api/backup',cookie=b)[2])['snapshot'] is None
    assert request('/api/backup')[0]==403
    assert request('/api/backup','POST',body={'bad':True},cookie=a,csrf=ac)[0]==400
    ver=json.loads(request('/api/backup',cookie=a)[2])['updated']
    assert request('/api/backup','POST',body=snapshot,cookie=a,csrf=ac,backup_version='none')[0]==409
    status,_,payload=request('/api/backup','POST',body=snapshot,cookie=a,csrf=ac,backup_version=str(ver))
    assert status==200 and json.loads(payload)['updated']>ver
    assert request('/api/backup','POST',body=snapshot,cookie=a,csrf=ac,backup_version=str(ver))[0]==409
    for i in range(3):assert portal.reserve_limit('test',3600,3)
    assert not portal.reserve_limit('test',3600,3)
    with portal.connect() as conn:
        admin_id=conn.execute('SELECT id FROM users WHERE username=?',('admin',)).fetchone()['id']
        conn.execute('INSERT INTO sessions VALUES(?,?,?,?)',('admin-test',admin_id,'admin-csrf',9999999999))
    admin_cookie='cwe_session=admin-test'
    assert request('/portal',cookie=admin_cookie)[0]==200
    admin_page=request('/portal',cookie=admin_cookie)[2]
    assert all(x in admin_page for x in (b'Administrator dashboard',b'Awaiting human review',b'Account management',b'AI Developer Mode',b'Create mentor account',b'AI resource manager',b'Service configuration'))
    assert b'Administrator dashboard' not in request('/portal',cookie=a)[2]
    assert b'Administrator dashboard' not in request('/portal')[2]
    assert b'@alice' in admin_page and b'@bob' in admin_page

    assert request('/api/reviews',cookie=admin_cookie)[0]==403
    rid=next(x['id'] for x in json.loads(request('/api/reviews',cookie=a)[2])['items'] if x['title']=='Test evidence')
    assert request('/review','POST',form={'csrf':'admin-csrf','id':rid,'feedback':'Check edge cases.'},cookie=admin_cookie)[0]==303
    assert next(x for x in json.loads(request('/api/reviews',cookie=a)[2])['items'] if x['id']==rid)['feedback'][0]['text']=='Check edge cases.'
    assert request('/download?id='+str(rid),cookie=b)[0]==403
    assert request('/account-state','POST',form={'target':'bob','action':'suspend','csrf':bc},cookie=b)[0]==403
    assert request('/account-state','POST',form={'target':'bob','action':'suspend','csrf':'admin-csrf'},cookie=admin_cookie)[0]==303
    assert request('/workplace',cookie=b)[0]==303
    assert request('/login','POST',form={'username':'bob','password':'TestingPassword123!'})[0]==403
    assert request('/account-state','POST',form={'target':'bob','action':'restore','csrf':'admin-csrf'},cookie=admin_cookie)[0]==303
    b,bc=login('bob')
    # Mock the email delivery, never send to real addresses.
    os.environ['RESEND_API_KEY']='mock';os.environ['CWE_EMAIL_FROM']='mock@example.test'
    assert request('/workplace',cookie=a)[0]==303
    delivered={}
    registration.deliver=lambda email,code:delivered.update({email:code}) or True
    assert register('charlie','charlie@example.test')[0]==200
    assert request('/login','POST',form={'username':'charlie','password':'TestingPassword123!'})[0]==403
    form_data={'username':'charlie','password':'TestingPassword123!','code':'wrong'}
    assert request('/verify-email','POST',form=form_data)[0]==400
    form_data['code']=delivered['charlie@example.test']
    assert request('/verify-email','POST',form=form_data)[0]==200
    login('charlie')
    # Disabled mode: no student mail, login allowed, direct verification endpoints blocked.
    os.environ['CWE_STUDENT_EMAIL_VERIFICATION']='false'
    before=dict(delivered)
    assert register('delta','delta@example.test')[0]==200
    assert delivered==before
    d,dc=login('delta')
    assert request('/workplace',cookie=d)[0]==200
    assert request('/workplace',cookie=a)[0]==200
    assert b'Send verification code' not in request('/profile',cookie=d)[2]
    assert request('/verify-email','POST',form={'username':'delta','password':'TestingPassword123!','code':'wrong'})[0]==403
    assert request('/recovery-enroll','POST',form={'csrf':dc,'email':'delta2@example.test','password':'TestingPassword123!'},cookie=d)[0]==403
    assert request('/profile-email-start','POST',form={'csrf':dc,'email':'delta2@example.test','password':'TestingPassword123!'},cookie=d)[0]==403
    with portal.connect() as conn:
        assert conn.execute('SELECT email_verified FROM account_profiles WHERE email=?',('delta@example.test',)).fetchone()['email_verified']==0
    os.environ.pop('RESEND_API_KEY');os.environ.pop('CWE_EMAIL_FROM')
    # Re-create WSGI application; database survives app restarts.
    app=validator(cloud.make_app(origin));assert json.loads(request('/api/backup',cookie=a)[2])['snapshot']==snapshot
    print('PASS: WSGI routing, pinned host/origin, public registration, email verification, suspension, Secure cookies, CSRF, private snapshots, persistence across app reload, durable quota and worker CSP. SQLite test database only.')
