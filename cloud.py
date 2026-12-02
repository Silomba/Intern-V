"""Production WSGI entry point. Run with Gunicorn; never expose portal.py directly."""
import io, os, logging, re
from email.message import Message
from http import HTTPStatus
from urllib.parse import urlsplit
import portal

class Gateway(portal.Handler):
    def __init__(self, environ, origin):
        self.origin=origin
        self.path=environ.get('PATH_INFO','/')+('?' + environ['QUERY_STRING'] if environ.get('QUERY_STRING') else '')
        self.headers=Message()
        for k,v in environ.items():
            if k.startswith('HTTP_'):self.headers[k[5:].replace('_','-')]=v
        for k in ('CONTENT_TYPE','CONTENT_LENGTH'):
            if environ.get(k):self.headers[k.replace('_','-')]=environ[k]
        self.rfile=environ['wsgi.input'];self.wfile=io.BytesIO();self.out=[];self.status=500
    def allowed_host(self):return self.headers.get('Host','').lower()==urlsplit(self.origin).netloc.lower()
    def send_response(self,status,message=None):self.status=status
    def send_header(self,k,v):self.out.append((k,str(v)))
    def end_headers(self):pass

def make_app(origin):
    """Cloud request handling; origin pinned to deployment URL, not forwarded client headers."""
    origin=origin.rstrip('/')
    parts=urlsplit(origin)
    if parts.scheme!='https' or not parts.hostname or parts.username or parts.password or parts.path or parts.query or parts.fragment or not re.fullmatch(r'[a-zA-Z0-9.-]+(?::[0-9]+)?',parts.netloc):raise RuntimeError('Set a valid HTTPS public origin.')
    portal.CLOUD=True;portal.ORIGIN=origin
    def app(env,start_response):
        h=Gateway(env,origin)
        try:
            method=env.get('REQUEST_METHOD','GET');path=env.get('PATH_INFO','/')
            if path=='/health' and method in ('GET','HEAD'):
                h.reply(200,'ok','text/plain; charset=utf-8')
            elif not h.allowed_host():h.reply(403,'Invalid host','text/plain; charset=utf-8')
            elif method not in ('GET','HEAD','POST'):h.reply(405,'Method not allowed','text/plain; charset=utf-8',{'Allow':'GET, HEAD, POST'})
            elif method=='POST':
                try:n=int(env.get('CONTENT_LENGTH','0'))
                except ValueError:n=-1
                limit=portal.study_library.MAX_REQUEST if path=='/api/library/extract' else portal.MAX
                if not 0<n<=limit:h.reply(413,'Missing or excessive request body','text/plain; charset=utf-8')
                else:h.do_POST()
            elif path[1:] in portal.STATIC and path!='/index.html':
                # No database connection for static assets, no arbitrary path serving.
                import mimetypes
                h.reply(200,(portal.ROOT/path[1:]).read_bytes(),mimetypes.guess_type(path)[0] or 'application/octet-stream')
            else:h.do_GET()
        except Exception as exc:
            # No request bodies, credentials, database URLs or exception messages in logs.
            logging.error('Request failed: %s',type(exc).__name__)
            h.out=[];h.wfile=io.BytesIO();h.reply(503,'Service temporarily unavailable. Please try again later.','text/plain; charset=utf-8')
        start_response(f'{h.status} {HTTPStatus(h.status).phrase}',h.out)
        return [b'' if env.get('REQUEST_METHOD')=='HEAD' else h.wfile.getvalue()]
    return app

def production_app():
    if not portal.DATABASE_URL:raise RuntimeError('DATABASE_URL required; cloud cannot use ephemeral SQLite.')
    origin=os.environ.get('CWE_PUBLIC_ORIGIN') or os.environ.get('RENDER_EXTERNAL_URL','')
    app=make_app(origin)
    portal.init()
    portal.ai_service.configuration_log()
    username=os.environ.get('CWE_ADMIN_USERNAME','').strip().lower();password=os.environ.get('CWE_ADMIN_PASSWORD','')
    if username or password:
        if not username or len(password)<16:raise RuntimeError('Set both admin variables and a password of at least 16 characters.')
        with portal.connect() as c:existing=c.execute('SELECT id FROM users WHERE role=?',('admin',)).fetchone()
        if not existing:portal.add_user(username,'Workplace Administrator',password,'admin')
    return app
