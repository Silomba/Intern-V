"""Google OpenID Connect, authorization-code flow with browser-bound one-time state."""
import base64, hashlib, hmac, json, os, secrets, time, urllib.parse, urllib.request
from backend import registration

SCHEMA="""CREATE TABLE IF NOT EXISTS google_identities(
google_sub TEXT PRIMARY KEY, user_id INTEGER UNIQUE NOT NULL REFERENCES users(id));
CREATE TABLE IF NOT EXISTS google_auth_state(
state_hash TEXT PRIMARY KEY, nonce TEXT NOT NULL, verifier TEXT NOT NULL, expires BIGINT NOT NULL);"""
CALLBACK='/auth/google/callback'
class OAuthError(Exception):pass
def ready():
    return bool(os.environ.get('GOOGLE_CLIENT_ID','').strip() and os.environ.get('GOOGLE_CLIENT_SECRET','').strip())
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def begin(connect,origin):
    state=secrets.token_urlsafe(32);nonce=secrets.token_urlsafe(32);verifier=secrets.token_urlsafe(64)
    challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
    with connect() as c:
        c.execute('DELETE FROM google_auth_state WHERE expires<=?',(int(time.time()),))
        c.execute('INSERT INTO google_auth_state VALUES(?,?,?,?)',(digest(state),nonce,verifier,int(time.time())+600))
    params={'client_id':os.environ['GOOGLE_CLIENT_ID'].strip(),'redirect_uri':origin+CALLBACK,'response_type':'code','scope':'openid email profile','state':state,'nonce':nonce,'code_challenge':challenge,'code_challenge_method':'S256','prompt':'select_account'}
    return 'https://accounts.google.com/o/oauth2/v2/auth?'+urllib.parse.urlencode(params),state
def exchange(code,origin,verifier,nonce):
    from google.oauth2 import id_token
    from google.auth.transport import requests
    data=urllib.parse.urlencode({'code':code,'client_id':os.environ['GOOGLE_CLIENT_ID'].strip(),'client_secret':os.environ['GOOGLE_CLIENT_SECRET'].strip(),'redirect_uri':origin+CALLBACK,'grant_type':'authorization_code','code_verifier':verifier}).encode()
    req=urllib.request.Request('https://oauth2.googleapis.com/token',data=data,headers={'Content-Type':'application/x-www-form-urlencoded'},method='POST')
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*a,**k):return None
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=12) as res:
            raw=res.read(65537)
        if len(raw)>65536:raise ValueError()
        token=json.loads(raw)['id_token']
        info=id_token.verify_oauth2_token(token,requests.Request(),os.environ['GOOGLE_CLIENT_ID'].strip())
        if not isinstance(info.get('nonce'),str) or not hmac.compare_digest(info['nonce'],nonce):raise ValueError()
        if info.get('azp',os.environ['GOOGLE_CLIENT_ID'].strip())!=os.environ['GOOGLE_CLIENT_ID'].strip():raise ValueError()
        return info
    except Exception:
        raise OAuthError('Google authentication could not be verified. Try again.') from None
def finish(connect,origin,state,browser_state,code):
    if not state or len(state)>128 or not browser_state or not hmac.compare_digest(state,browser_state) or not code or len(code)>4096:
        raise OAuthError('Sign-in expired or could not be validated. Start again.')
    with connect() as c:
        row=c.execute('DELETE FROM google_auth_state WHERE state_hash=? AND expires>? RETURNING nonce,verifier',(digest(state),int(time.time()))).fetchone()
    if not row:raise OAuthError('Sign-in expired or was already used. Start again.')
    return exchange(code,origin,row['verifier'],row['nonce'])
def account(connect,info,hash_password):
    sub=info.get('sub')
    if not isinstance(sub,str) or not 1<=len(sub)<=255:raise OAuthError('Google identity is missing.')
    if info.get('email_verified') is not True:raise OAuthError('A verified Google email is required.')
    try:email=registration.normalize_email(info.get('email',''))
    except (ValueError,AttributeError):raise OAuthError('A valid Google email is required.') from None
    # Google is authoritative for Gmail and managed Workspace addresses.
    if not email.endswith('@gmail.com') and not info.get('hd'):
        raise OAuthError('Use a Gmail or managed Google Workspace account.')
    name=info.get('name')
    name=name.strip()[:60] if isinstance(name,str) else ''
    name=name or 'Google student'
    with connect() as c:
        row=c.execute('SELECT users.id,users.role FROM google_identities JOIN users ON users.id=google_identities.user_id WHERE google_sub=?',(sub,)).fetchone()
        if row:
            if row['role']!='student' or c.execute('SELECT 1 FROM account_suspensions WHERE user_id=?',(row['id'],)).fetchone():raise OAuthError('This account cannot sign in.')
            return row['id']
        if c.execute('SELECT 1 FROM account_profiles WHERE email=?',(email,)).fetchone():
            raise OAuthError('An account with this email already exists. Sign in with your existing username and password; automatic account linking is disabled.')
        username='google_'+secrets.token_hex(10)
        row=c.execute('INSERT INTO users(username,name,password,role) VALUES(?,?,?,?) RETURNING id',(username,name,hash_password(secrets.token_urlsafe(48)),'student')).fetchone()
        uid=row['id']
        c.execute('INSERT INTO account_profiles(user_id,email,email_verified) VALUES(?,?,1)',(uid,email))
        c.execute('INSERT INTO google_identities(google_sub,user_id) VALUES(?,?)',(sub,uid))
        return uid
