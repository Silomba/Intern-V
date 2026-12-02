"""Profile operations using an isolated temporary database and mock mail service."""
import os
os.environ['CWE_STUDENT_EMAIL_VERIFICATION']='true'
if os.environ.get('DATABASE_URL'):raise SystemExit('Unset DATABASE_URL before tests.')
import io, re, sys, tempfile, urllib.parse
from pathlib import Path
from unittest.mock import patch
from wsgiref.util import setup_testing_defaults
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import portal, cloud
from backend import registration
with tempfile.TemporaryDirectory() as tmp:
    portal.DB=Path(tmp)/'profile.sqlite3';portal.init()
    app=cloud.make_app('https://beta.example.test')
    portal.add_user('student','Original Name','OriginalPassword123','student')
    portal.add_user('other','Other Student','OriginalPassword123','student')
    with portal.connect() as c:
        uid=c.execute("SELECT id FROM users WHERE username='student'").fetchone()['id']
        other=c.execute("SELECT id FROM users WHERE username='other'").fetchone()['id']
        c.execute('INSERT INTO account_profiles(user_id,email,email_verified) VALUES(?,?,1)',(uid,'old@example.test'))
        c.execute('INSERT INTO account_profiles(user_id,email,email_verified) VALUES(?,?,1)',(other,'other@example.test'))
    sent=[]
    def mock_mail(email,subject,text):sent.append((email,subject,text));return True
    def request(path,form=None,cookie='',origin='https://beta.example.test'):
        env={};setup_testing_defaults(env)
        raw=urllib.parse.urlencode(form).encode() if form is not None else b''
        env.update(PATH_INFO=path,REQUEST_METHOD='POST' if form is not None else 'GET',HTTP_HOST='beta.example.test',HTTP_COOKIE=cookie,HTTP_ORIGIN=origin,CONTENT_LENGTH=str(len(raw)),CONTENT_TYPE='application/x-www-form-urlencoded' if form is not None else '',**{'wsgi.input':io.BytesIO(raw),'wsgi.url_scheme':'https'})
        out=[];data=b''.join(app(env,lambda status,headers:out.extend([int(status.split()[0]),dict(headers)])))
        return (*out,data)
    def login(password='OriginalPassword123'):
        status,headers,_=request('/login',{'username':'student','password':password})
        assert status==303
        return headers['Set-Cookie'].split(';')[0]
    def csrf(cookie):return re.search(rb'name="csrf" value="([^"]+)"',request('/profile',cookie=cookie)[2]).group(1).decode()
    with patch.object(registration,'mail_ready',return_value=True),patch.object(registration,'deliver_message',side_effect=mock_mail):
        s=login();t=login();token=csrf(s)
        assert request('/profile')[0]==303
        assert request('/profile',cookie=s)[0]==200
        assert request('/profile',cookie=s)[1]['Referrer-Policy']=='same-origin'
        assert b'old@example.test' in request('/profile',cookie=s)[2]
        assert request('/profile-name',{'csrf':'bad','name':'New Name'},cookie=s)[0]==403
        assert request('/profile-name',{'csrf':token,'name':'New Name'},cookie=s,origin='https://evil.example')[0]==403
        assert request('/profile-name',{'csrf':token,'name':'New Name','user_id':other},cookie=s)[0]==200
        with portal.connect() as c:
            assert c.execute('SELECT name FROM users WHERE id=?',(uid,)).fetchone()['name']=='New Name'
            assert c.execute('SELECT name FROM users WHERE id=?',(other,)).fetchone()['name']=='Other Student'
        assert b'New Name' in request('/account.js',cookie=s)[2]
        change={'csrf':token,'email':'new@example.test','password':'OriginalPassword123'}
        assert request('/profile-email-start',{**change,'password':'wrong'},cookie=s)[0]==403
        assert request('/profile-email-start',change,cookie=s)[0]==200
        code=re.search(r'(?m)^[A-Za-z0-9_-]{43}$',sent[-1][2]).group()
        with portal.connect() as c:
            assert c.execute('SELECT email FROM account_profiles WHERE user_id=?',(uid,)).fetchone()['email']=='old@example.test'
        confirm={'csrf':token,'code':code,'password':'OriginalPassword123'}
        assert request('/profile-email-confirm',{**confirm,'code':'x'*43},cookie=s)[0]==400
        assert request('/profile-email-confirm',confirm,cookie=s)[0]==303
        assert request('/profile',cookie=s)[0]==303 and request('/profile',cookie=t)[0]==303
        s=login();t=login();token=csrf(s)
        assert b'new@example.test' in request('/profile',cookie=s)[2]
        assert request('/profile-email-confirm',{**confirm,'csrf':token},cookie=s)[0]==400
        password={'csrf':token,'current_password':'OriginalPassword123','new_password':'Test1!','confirm_password':'Test1!'}
        assert request('/profile-password',{**password,'confirm_password':'different'},cookie=s)[0]==400
        for invalid in ('abcde','abcdef','abc de'):
            assert request('/profile-password',{**password,'new_password':invalid,'confirm_password':invalid},cookie=s)[0]==400
        assert request('/profile-password',password,cookie=s)[0]==303
        assert request('/profile',cookie=s)[0]==303 and request('/profile',cookie=t)[0]==303
        assert request('/login',{'username':'student','password':'OriginalPassword123'})[0]==403
        s=login('Test1!')
        assert b'New Name' in request('/profile',cookie=s)[2]
print('PASS: authenticated profile, name isolation, CSRF, verified email change, session revocation and password change.')
