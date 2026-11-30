"""Exercise the WSGI HTTPS gateway using a temporary SQLite test database.
PostgreSQL and live HTTPS require a provisioned service and separate smoke test.
"""
import os
if os.environ.get("DATABASE_URL"):raise SystemExit("Unset DATABASE_URL before running local tests.")
import io, json, os, sys, tempfile, urllib.parse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import portal, cloud
from wsgiref.util import setup_testing_defaults
from wsgiref.validate import validator
with tempfile.TemporaryDirectory() as tmp:
    portal.DB=Path(tmp)/'cloud-test.sqlite3';portal.init()
    os.environ['CWE_INVITE_CODE']='sample-only-invite-1234'
    app=validator(cloud.make_app('https://beta.example.test'))
    origin='https://beta.example.test';host='beta.example.test'
    def request(path,method='GET',form=None,body=None,cookie='',csrf='',org=origin,hostname=host):
        env={};setup_testing_defaults(env);p=urllib.parse.urlsplit(path)
        if form is not None:raw=urllib.parse.urlencode(form).encode();kind='application/x-www-form-urlencoded'
        elif body is not None:raw=json.dumps(body).encode();kind='application/json'
        else:raw=b'';kind=''
        env.update(PATH_INFO=p.path,QUERY_STRING=p.query,REQUEST_METHOD=method,HTTP_HOST=hostname,HTTP_COOKIE=cookie,HTTP_ORIGIN=org,HTTP_X_CWE_CSRF=csrf,CONTENT_LENGTH=str(len(raw)),CONTENT_TYPE=kind,**{'wsgi.input':io.BytesIO(raw),'wsgi.url_scheme':'https'})
        out=[]
        it=app(env,lambda status,headers,exc_info=None:out.extend([int(status.split()[0]),dict(headers)]))
        try:data=b''.join(it)
        finally:it.close()
        return (*out,data)
    def register(name,invite):return request('/register','POST',form={'username':name,'name':name,'password':'TestingPassword123!','invite':invite})
    assert request('/health')[0]==200
    assert request('/',hostname='evil.example')[0]==403
    assert request('/portal.py')[0]==404
    assert request('/workplace')[0]==303
    assert request('/portal')[0]==200
    assert request('/portal')[1]['Referrer-Policy']=='same-origin'
    assert request('/register','POST',form={'username':'blocked','name':'Blocked','password':'TestingPassword123!','invite':os.environ['CWE_INVITE_CODE']},org='null')[0]==403
    assert request('/register','POST',form={'username':'blocked','name':'Blocked','password':'TestingPassword123!','invite':os.environ['CWE_INVITE_CODE']},org='https://evil.example')[0]==403
    assert register('alice','wrong')[0]==403
    assert register('alice',os.environ['CWE_INVITE_CODE'])[0]==303
    assert register('bob',os.environ['CWE_INVITE_CODE'])[0]==303
    def login(name):
        status,h,_=request('/login','POST',form={'username':name,'password':'TestingPassword123!'})
        assert status==303 and 'Secure' in h['Set-Cookie'] and 'HttpOnly' in h['Set-Cookie']
        cookie=h['Set-Cookie'].split(';')[0];data=json.loads(request('/api/ai/status',cookie=cookie)[2]);return cookie,data['csrf']
    a,ac=login('alice');b,bc=login('bob')
    assert request('/workplace',cookie=a)[0]==200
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
    for i in range(3):assert portal.reserve_limit('test',3600,3)
    assert not portal.reserve_limit('test',3600,3)
    # Re-create WSGI application; database survives app restarts.
    app=validator(cloud.make_app(origin));assert json.loads(request('/api/backup',cookie=a)[2])['snapshot']==snapshot
    print('PASS: WSGI routing, pinned host/origin, invite gate, Secure cookies, CSRF, private snapshots, persistence across app reload, durable quota and worker CSP. SQLite test database only.')
