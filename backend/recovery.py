"""Password recovery and verified contact enrollment; never store raw recovery codes."""
import hashlib, secrets, time, re
from backend import registration

SCHEMA="""CREATE TABLE IF NOT EXISTS password_resets(
user_id INTEGER PRIMARY KEY REFERENCES users(id),
token_hash TEXT NOT NULL UNIQUE, expires BIGINT NOT NULL);
CREATE TABLE IF NOT EXISTS recovery_enrollments(
user_id INTEGER PRIMARY KEY REFERENCES users(id),
email TEXT NOT NULL, token_hash TEXT NOT NULL, expires BIGINT NOT NULL);
CREATE TABLE IF NOT EXISTS email_changes(
user_id INTEGER PRIMARY KEY REFERENCES users(id),
email TEXT NOT NULL, token_hash TEXT NOT NULL, expires BIGINT NOT NULL);"""

def digest(value):return hashlib.sha256(value.encode()).hexdigest()
def valid_code(value):return isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9_-]{43}',value) is not None

def request_reset(connect,email,origin):
    # The public caller always receives the same response, regardless of eligibility or delivery.
    if not registration.mail_ready():return
    now=int(time.time())
    with connect() as c:
        row=c.execute('SELECT users.id,username,users.role FROM users JOIN account_profiles ON account_profiles.user_id=users.id WHERE email=? AND email_verified=1 AND NOT EXISTS (SELECT 1 FROM account_suspensions WHERE user_id=users.id)',(email,)).fetchone()
        if not row or (row['role']=='student' and not registration.student_email_enabled()):return
        code=secrets.token_urlsafe(32)
        c.execute('INSERT INTO password_resets(user_id,token_hash,expires) VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE SET token_hash=excluded.token_hash,expires=excluded.expires',(row['id'],digest(code),now+900))
    sent=registration.deliver_message(email,'Intern-V password reset','A password reset was requested for your Intern-V account.\n\nUsername: '+row['username']+'\nOpen '+origin+'/reset-password and enter this single-use code:\n'+code+'\n\nThis code expires in 15 minutes. If you did not request a reset, ignore this email. Never share the code.')
    if not sent:
        with connect() as c:c.execute('DELETE FROM password_resets WHERE user_id=? AND token_hash=?',(row['id'],digest(code)))

def reset_password(connect,email,code,new_hash,postgres=False,*,privileged_password_ok):
    if not valid_code(code):return False
    with connect() as c:
        row=c.execute('SELECT users.id,users.role FROM users JOIN account_profiles ON account_profiles.user_id=users.id WHERE email=? AND email_verified=1 AND NOT EXISTS (SELECT 1 FROM account_suspensions WHERE user_id=users.id)'+(' FOR UPDATE OF users' if postgres else ''),(email,)).fetchone()
        if not row or (row['role']=='student' and not registration.student_email_enabled()) or (row['role']!='student' and not privileged_password_ok):return False
        uid=row['id']
        used=c.execute('DELETE FROM password_resets WHERE user_id=? AND token_hash=? AND expires>? RETURNING user_id',(uid,digest(code),int(time.time()))).fetchone()
        if not used:return False
        c.execute('UPDATE users SET password=? WHERE id=?',(new_hash,uid))
        c.execute('DELETE FROM sessions WHERE user_id=?',(uid,))
        c.execute('DELETE FROM recovery_enrollments WHERE user_id=?',(uid,))
        c.execute('DELETE FROM email_changes WHERE user_id=?',(uid,))
    return True

def start_enrollment(connect,uid,email,origin):
    if not registration.mail_ready():return False
    code=secrets.token_urlsafe(32)
    with connect() as c:
        # Legacy accounts only. Existing verified addresses are never replaced here.
        if c.execute('SELECT 1 FROM account_profiles WHERE user_id=? OR email=?',(uid,email)).fetchone():return False
        c.execute('INSERT INTO recovery_enrollments(user_id,email,token_hash,expires) VALUES(?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET email=excluded.email,token_hash=excluded.token_hash,expires=excluded.expires',(uid,email,digest(code),int(time.time())+900))
    sent=registration.deliver_message(email,'Verify your Intern-V recovery email','A signed-in Intern-V user requested to add this recovery email.\nOpen '+origin+'/account-security and enter this code:\n'+code+'\n\nExpires in 15 minutes. Ignore this email if you did not request it.')
    if not sent:
        with connect() as c:c.execute('DELETE FROM recovery_enrollments WHERE user_id=? AND token_hash=?',(uid,digest(code)))
    return sent

def finish_enrollment(connect,uid,code,postgres=False):
    if not valid_code(code):return False
    with connect() as c:
        c.execute('SELECT id FROM users WHERE id=?'+(' FOR UPDATE' if postgres else ''),(uid,)).fetchone()
        row=c.execute('DELETE FROM recovery_enrollments WHERE user_id=? AND token_hash=? AND expires>? RETURNING email',(uid,digest(code),int(time.time()))).fetchone()
        if not row:return False
        if c.execute('SELECT 1 FROM account_profiles WHERE user_id=? OR email=?',(uid,row['email'])).fetchone():return False
        c.execute('INSERT INTO account_profiles(user_id,email,email_verified) VALUES(?,?,1)',(uid,row['email']))
    return True
