"""Mock Google token exchange; never contacts a real Google account."""
import io, os, sys, tempfile, urllib.parse
from pathlib import Path
from wsgiref.util import setup_testing_defaults
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ.pop('DATABASE_URL',None)
import portal, cloud
from backend import google_signin
with tempfile.TemporaryDirectory() as tmp:
    portal.DB=Path(tmp)/'oauth.db';portal.init()
    os.environ['GOOGLE_CLIENT_ID']='mock-client';os.environ['GOOGLE_CLIENT_SECRET']='mock-secret'
    origin='https://test.example';app=cloud.make_app(origin)
    def request(path,cookie=''):
        p=urllib.parse.urlsplit(path);env={};setup_testing_defaults(env)
        env.update(PATH_INFO=p.path,QUERY_STRING=p.query,HTTP_HOST='test.example',HTTP_COOKIE=cookie,**{'wsgi.url_scheme':'https','wsgi.input':io.BytesIO()})
        out=[];body=b''.join(app(env,lambda status,headers:out.extend([int(status.split()[0]),dict(headers)])))
        return out[0],out[1],body
    info={'sub':'mock-sub','email':'student@gmail.com','email_verified':True,'name':'Test Student'}
    google_signin.exchange=lambda *args:info.copy()
    assert b'Continue with Google' in request('/portal')[2]
    def start():
        status,h,_=request('/auth/google/start');assert status==303 and 'SameSite=Lax' in h['Set-Cookie']
        query=urllib.parse.parse_qs(urllib.parse.urlsplit(h['Location']).query);assert query['code_challenge_method']==['S256']
        return google_signin.CALLBACK+'?'+urllib.parse.urlencode({'state':query['state'][0],'code':'fake-code'}),h['Set-Cookie'].split(';')[0]
    path,cookie=start();assert request(path,'')[0]==403
    status,h,body=request(path,cookie);assert status==200 and 'Secure' in h['Set-Cookie'] and b'id="googleContinue"' in body
    session=h['Set-Cookie'].split(';')[0];assert request('/workplace',session)[0]==200
    assert request(path,cookie)[0]==403
    path,cookie=start();assert request(path,cookie)[0]==200
    with portal.connect() as c:
        assert c.execute('SELECT count(*) AS n FROM users').fetchone()['n']==1
        assert c.execute('SELECT email_verified FROM account_profiles').fetchone()['email_verified']==1
        uid=c.execute('SELECT id FROM users').fetchone()['id']
        c.execute('INSERT INTO account_suspensions VALUES(?)',(uid,))
    path,cookie=start();assert request(path,cookie)[0]==403
    assert request('/workplace',session)[0]==303
    info['sub']='another-sub';path,cookie=start();assert request(path,cookie)[0]==403
    info.update(sub='unverified-sub',email='other@gmail.com',email_verified=False)
    path,cookie=start();assert request(path,cookie)[0]==403
    print('PASS: Google mock flow, browser-bound state, PKCE, replay rejection, account creation, repeat login, collision and suspension protections.')
