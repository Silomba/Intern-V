"""Password recovery integration checks using temporary SQLite and mocked email delivery."""
import os
os.environ['CWE_STUDENT_EMAIL_VERIFICATION']='true'
if os.environ.get('DATABASE_URL'):raise SystemExit('Unset DATABASE_URL before tests.')
import io, re, sys, tempfile, urllib.parse
from pathlib import Path
from unittest.mock import patch
from wsgiref.util import setup_testing_defaults
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import portal, cloud
from backend import recovery, registration
with tempfile.TemporaryDirectory() as tmp:
    portal.DB=Path(tmp)/'recovery.sqlite3'
    portal.init()
    app=cloud.make_app('https://beta.example.test')
    portal.add_user('student','Student','OriginalPassword123','student')
    portal.add_user('admin','Admin','OriginalPassword123','admin')
    with portal.connect() as c:
        student=c.execute("SELECT id FROM users WHERE username='student'").fetchone()['id']
        admin=c.execute("SELECT id FROM users WHERE username='admin'").fetchone()['id']
        c.execute('INSERT INTO account_profiles(user_id,email,email_verified) VALUES(?,?,1)',(student,'student@example.test'))
    sent=[]
    def mock_mail(email,subject,text):
        sent.append((email,subject,text));return True
    def request(path,form=None,cookie='',origin='https://beta.example.test'):
        env={};setup_testing_defaults(env)
        raw=urllib.parse.urlencode(form).encode() if form is not None else b''
        env.update(PATH_INFO=path,REQUEST_METHOD='POST' if form is not None else 'GET',HTTP_HOST='beta.example.test',HTTP_COOKIE=cookie,HTTP_ORIGIN=origin,CONTENT_LENGTH=str(len(raw)),CONTENT_TYPE='application/x-www-form-urlencoded' if form is not None else '',**{'wsgi.input':io.BytesIO(raw),'wsgi.url_scheme':'https'})
        out=[]
        data=b''.join(app(env,lambda status,headers:out.extend([int(status.split()[0]),dict(headers)])))
        return (*out,data)
    def login(name,password='OriginalPassword123'):
        status,headers,_=request('/login',{'username':name,'password':password})
        assert status==303
        return headers['Set-Cookie'].split(';')[0]
    def csrf(cookie):
        return re.search(rb'name="csrf" value="([^"]+)"',request('/account-security',cookie=cookie)[2]).group(1).decode()
    def code():
        return re.search(r'(?m)^[A-Za-z0-9_-]{43}$',sent[-1][2]).group()
    with patch.object(registration,'mail_ready',return_value=True),patch.object(registration,'deliver_message',side_effect=mock_mail):
        s=login('student');a=login('admin')
        assert b'Forgot password?' in request('/login')[2]
        for path in ('/forgot-password','/reset-password'):
            assert request(path)[1]['Referrer-Policy']=='same-origin'
        assert request('/account-security',cookie=a)[1]['Referrer-Policy']=='same-origin'
        assert request('/profile',cookie=a)[1]['Referrer-Policy']=='same-origin'
        assert request('/forgot-password',{'email':'missing@example.test'})[0]==200 and not sent
        assert request('/forgot-password',{'email':'student@example.test'})[0]==200
        reset=code()
        with portal.connect() as c:
            row=c.execute('SELECT token_hash FROM password_resets WHERE user_id=?',(student,)).fetchone()
            assert row['token_hash']==recovery.digest(reset) and reset!=row['token_hash']
        form={'email':'student@example.test','code':reset,'password':'Test1!','confirm_password':'Test1!'}
        assert request('/reset-password',form,origin='https://evil.example')[0]==403
        assert request('/reset-password',{**form,'code':'x'*43})[0]==400
        assert request('/reset-password',{**form,'password':'abcdef','confirm_password':'abcdef'})[0]==400
        assert request('/reset-password',form)[0]==200
        assert request('/reset-password',form)[0]==400
        assert request('/workplace',cookie=s)[0]==303
        assert request('/login',{'username':'student','password':'OriginalPassword123'})[0]==403
        login('student','Test1!')
        # Legacy administrator: current password, verified code, then email recovery.
        ac=csrf(a)
        enroll={'csrf':ac,'email':'admin@example.test','password':'OriginalPassword123'}
        page=request('/account-security',cookie=a)[2]
        assert b'<form data-email-submit method="post" action="/recovery-enroll">' in page and b'formmethod="post" formaction="/recovery-enroll"' in page
        before=len(sent)
        assert request('/recovery-enroll',cookie=a)[0]==400 and len(sent)==before
        assert request('/recovery-enroll',enroll,cookie=a,origin='null')[0]==403
        assert request('/recovery-enroll',enroll,cookie=a,origin='https://evil.example')[0]==403
        assert request('/recovery-enroll',{**enroll,'csrf':'bad'},cookie=a)[0]==403
        assert request('/recovery-enroll',{**enroll,'password':'wrong'},cookie=a)[0]==403
        assert request('/recovery-enroll',enroll,cookie=a)[0]==200
        enroll_code=code()
        assert request('/recovery-confirm',{'csrf':ac,'code':enroll_code,'password':'OriginalPassword123'},cookie=a)[0]==200
        assert request('/admin/email')[0]==303
        student_cookie=login('student','Test1!')
        assert request('/admin/email',cookie=student_cookie)[0]==403
        assert request('/email-test',{'csrf':csrf(student_cookie)},cookie=student_cookie)[0]==403
        assert request('/email-test',{'csrf':'wrong'},cookie=a)[0]==403
        assert b'No test results recorded' in request('/admin/email',cookie=a)[2]
        assert request('/email-test',{'csrf':ac,'email':'other@example.test'},cookie=a)[0]==200
        assert sent[-1][0]=='admin@example.test'
        assert b'Provider accepted' in request('/admin/email',cookie=a)[2]
        with patch.object(registration,'deliver_message',return_value=False):
            assert request('/email-test',{'csrf':ac},cookie=a)[0]==503
        assert b'Provider rejected or unavailable' in request('/admin/email',cookie=a)[2]
        with portal.connect() as c:assert c.execute('SELECT accepted FROM email_admin_tests WHERE user_id=?',(admin,)).fetchone()['accepted']==0
        assert request('/forgot-password',{'email':'admin@example.test'})[0]==200
        admin_code=code()
        assert request('/reset-password',{**form,'email':'admin@example.test','code':admin_code})[0]==400
        with portal.connect() as c:assert c.execute('SELECT 1 FROM password_resets WHERE user_id=?',(admin,)).fetchone()
        with portal.connect() as c:c.execute('UPDATE password_resets SET expires=0 WHERE user_id=?',(admin,))
        assert request('/reset-password',{**form,'email':'admin@example.test','code':admin_code})[0]==400
        assert request('/recovery-enroll',{**enroll,'email':'other@example.test'},cookie=a)[0]==400
print('PASS: password reset, hashed codes, replay/expiry, old session revocation, admin enrollment, CSRF, email test.')
