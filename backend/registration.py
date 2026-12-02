"""Account metadata, optional HTTPS email verification and suspension support."""
import hashlib, json, os, re, secrets, time, urllib.request, urllib.error, logging

SCHEMA = """CREATE TABLE IF NOT EXISTS account_profiles(
user_id INTEGER PRIMARY KEY REFERENCES users(id), email TEXT UNIQUE NOT NULL,
email_verified INTEGER NOT NULL DEFAULT 0 CHECK(email_verified IN (0,1)),
verification_hash TEXT, verification_expires BIGINT);
CREATE TABLE IF NOT EXISTS account_suspensions(user_id INTEGER PRIMARY KEY REFERENCES users(id));
CREATE TABLE IF NOT EXISTS email_admin_tests(user_id INTEGER PRIMARY KEY REFERENCES users(id), tested_at BIGINT NOT NULL, accepted INTEGER NOT NULL CHECK(accepted IN (0,1)));"""
HONEYPOT='<div hidden aria-hidden="true"><label for="website">Leave blank</label><input id="website" name="website" tabindex="-1" autocomplete="off"></div>'

def normalize_email(value):
    email=value.strip().lower()
    if len(email)>254 or not re.fullmatch(r"[a-z0-9.!#$%&'*+/=?^_\x60{|}~-]+@[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+",email) or len(email.split('@')[0])>64:
        raise ValueError('Enter a valid email address.')
    return email

def student_email_enabled():
    # Independent from provider availability. Staff verification is unaffected.
    return os.environ.get('CWE_STUDENT_EMAIL_VERIFICATION','false').strip().lower()=='true'

def mail_ready():
    return bool(os.environ.get('RESEND_API_KEY','').strip() and os.environ.get('CWE_EMAIL_FROM','').strip())

def deliver_message(email,subject,text):
    """Send only to a validated address. No credentials, recipient or message body in logs."""
    if not mail_ready():return False
    email=normalize_email(email)
    payload={'from':os.environ['CWE_EMAIL_FROM'].strip(),'to':[email],'subject':subject,'text':text}
    req=urllib.request.Request('https://api.resend.com/emails',data=json.dumps(payload).encode(),headers={'Authorization':'Bearer '+os.environ['RESEND_API_KEY'].strip(),'Content-Type':'application/json','User-Agent':'Intern-V/3.5'},method='POST')
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*a,**k):return None
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=10) as res:
            return 200<=res.status<300
    except urllib.error.HTTPError as exc:
        logging.warning('Email provider rejected request: HTTP %s',exc.code)
        return False
    except (OSError,ValueError):
        logging.warning('Email provider connection failed')
        return False

def deliver(email,code):
    return deliver_message(email,'Intern-V email verification','Your Intern-V verification code is: '+code+'\n\nIt expires in 30 minutes. If you did not create this account, ignore this message.')

def issue_code(connect,user_id,email):
    code=secrets.token_urlsafe(24)
    digest=hashlib.sha256(code.encode()).hexdigest()
    with connect() as c:
        c.execute('UPDATE account_profiles SET verification_hash=?,verification_expires=? WHERE user_id=? AND email_verified=0',(digest,int(time.time())+1800,user_id))
    return deliver(email,code)

def verify_code(connect,user_id,code):
    if not 1<=len(code)<=80:return False
    digest=hashlib.sha256(code.encode()).hexdigest()
    with connect() as c:
        row=c.execute('UPDATE account_profiles SET email_verified=1,verification_hash=NULL,verification_expires=NULL WHERE user_id=? AND email_verified=0 AND verification_hash=? AND verification_expires>? RETURNING user_id',(user_id,digest,int(time.time()))).fetchone()
        return row is not None
