"""Synthetic account lifecycle regression. Never uses production data."""
import io, os, sys, tempfile, pathlib, json, urllib.parse, time
os.environ.pop('DATABASE_URL',None);os.environ['CWE_STUDENT_EMAIL_VERIFICATION']='false'
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import portal,cloud
from wsgiref.util import setup_testing_defaults
from backend import account_lifecycle
with tempfile.TemporaryDirectory() as tmp:
    portal.DB=pathlib.Path(tmp)/'test.db';portal.init()
    for user,role,pw in [('admin','admin','AdminPassword123!'),('student','student','Student1'),('other','student','Student2'),('mentor','mentor','MentorPassword123!')]:portal.add_user(user,user,pw,role)
    app=cloud.make_app('https://test.example')
    def request(path,username='',form=None,origin='https://test.example'):
        parts=urllib.parse.urlsplit(path);env={};setup_testing_defaults(env)
        raw=urllib.parse.urlencode(form).encode() if form is not None else b''
        env.update(PATH_INFO=parts.path,QUERY_STRING=parts.query,REQUEST_METHOD='POST' if form is not None else 'GET',HTTP_HOST='test.example',HTTP_ORIGIN=origin,HTTP_COOKIE='cwe_session='+username+'-token' if username else '',CONTENT_TYPE='application/x-www-form-urlencoded',CONTENT_LENGTH=str(len(raw)),**{'wsgi.input':io.BytesIO(raw),'wsgi.url_scheme':'https'})
        out=[];body=b''.join(app(env,lambda status,headers:out.extend([int(status.split()[0]),dict(headers)])))
        return out[0],out[1],body
    def session(name):
        with portal.connect() as c:
            uid=c.execute('SELECT id FROM users WHERE username=?',(name,)).fetchone()['id']
            c.execute('INSERT INTO sessions VALUES(?,?,?,?)',(name+'-token',uid,name+'-csrf',int(time.time())+28800))
            return uid
    a,s,o,m=[session(x) for x in ('admin','student','other','mentor')]
    def action(actor,target,mode,password,**changes):
        return request('/account-data',actor,{'csrf':actor+'-csrf','target':target,'mode':mode,'password':password,'confirmation':'CONFIRM','ack':'yes',**changes})
    with portal.connect() as c:
        c.execute('INSERT INTO account_profiles(user_id,email,email_verified) VALUES(?,?,0)',(s,'student@example.test'))
        c.execute('INSERT INTO backups VALUES(?,?,?)',(s,'{}',123))
        e=c.execute('INSERT INTO evidence(user_id,label,data) VALUES(?,?,?) RETURNING id',(s,'Synthetic','{}')).fetchone()['id']
        c.execute('INSERT INTO reviews(evidence_id,mentor_id,feedback) VALUES(?,?,?)',(e,m,'Review'))
        c.execute("INSERT INTO eli_reviews(evidence_id,feedback,source,created) VALUES(?,?,'local',0)",(e,'AI'))
        c.execute('INSERT INTO activity_days VALUES(?,?)',(s,1))
        c.execute('INSERT INTO ai_response_cache VALUES(?,?,?,?)',(s,'sample','{}',9999999999))
    assert request('/account-data')[0]==303
    assert request('/account-data?target=other','student')[0]==403
    assert request('/account-data?target=admin','admin')[0]==404
    status,_,page=request('/account-data','student')
    assert status==200 and b'data-account-action' in page and b'id="closureAck"' in page and b'name="confirmation"' not in page
    ex=json.loads(request('/account-data/export','student')[2]);assert ex['account']['username']=='student' and len(ex['submissions'])==1 and 'password' not in ex['account']
    assert action('student','other','delete','Student1')[0]==400
    assert action('student','student','delete','Student1',confirmation='wrong')[0]==400
    assert action('student','student','delete','Student1',ack='')[0]==400
    assert action('student','student','delete','Student1',mode='')[0]==400
    with portal.connect() as c:
        assert c.execute('SELECT 1 FROM users WHERE id=?',(s,)).fetchone()
        assert c.execute('SELECT 1 FROM backups WHERE user_id=?',(s,)).fetchone()
    assert action('student','student','delete','WrongPassword')[0]==403
    assert action('student','student','deactivate','Student1')[0]==200
    with portal.connect() as c:
        assert c.execute('SELECT 1 FROM account_suspensions WHERE user_id=?',(s,)).fetchone()
        assert c.execute('SELECT 1 FROM backups WHERE user_id=?',(s,)).fetchone()
        assert not c.execute('SELECT 1 FROM sessions WHERE user_id=?',(s,)).fetchone()
        c.execute('DELETE FROM account_suspensions WHERE user_id=?',(s,))
    session('student')
    status,headers,body=request('/account-data','student',{'csrf':'student-csrf','target':'student','mode':'reset','password':'Student1','ack':'yes'})
    assert status==200 and b'Learning progress removed' in body and b'id="closureLocal"' in body
    assert 'Max-Age=0' in headers['Set-Cookie']
    with portal.connect() as c:
        assert c.execute('SELECT 1 FROM users WHERE id=?',(s,)).fetchone()
        assert not c.execute('SELECT 1 FROM backups WHERE user_id=?',(s,)).fetchone()
        assert not c.execute('SELECT 1 FROM evidence WHERE user_id=?',(s,)).fetchone()
        assert not c.execute('SELECT 1 FROM eli_reviews WHERE evidence_id=?',(e,)).fetchone()
    session('student')
    assert action('admin','student','delete','AdminPassword123!')[0]==303
    with portal.connect() as c:
        assert not c.execute('SELECT 1 FROM users WHERE id=?',(s,)).fetchone()
        assert not c.execute('SELECT 1 FROM account_profiles WHERE user_id=?',(s,)).fetchone()
        assert not c.execute('SELECT 1 FROM activity_days WHERE user_id=?',(s,)).fetchone()
        assert c.execute('SELECT 1 FROM users WHERE id=?',(o,)).fetchone()
    assert action('admin','admin','delete','AdminPassword123!')[0]==404
    status,_,body=request('/account-data','mentor',{'csrf':'mentor-csrf','target':'mentor','mode':'delete','password':'MentorPassword123!','ack':'yes'})
    assert status==200 and b'Account and associated data removed' in body
    portal.add_user('newuser','New user','Student3','student')
    with portal.connect() as c:
        assert c.execute("SELECT id FROM users WHERE username='newuser'").fetchone()['id']>m
    print('PASS: account export, isolation, password/confirmation, preserve progress, reset, admin deletion, protected admin and ID non-reuse')
