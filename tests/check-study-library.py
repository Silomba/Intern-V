"""Temporary SQLite and synthetic files. No live API requests."""
import os,sys,pathlib,tempfile,io,base64,zipfile,json,urllib.parse
os.environ.pop('DATABASE_URL',None)
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import portal, cloud
from backend import study_library
from wsgiref.util import setup_testing_defaults
from unittest.mock import patch
with tempfile.TemporaryDirectory() as tmp:
    portal.DB=pathlib.Path(tmp)/'test.sqlite3';portal.init()
    portal.add_user('student','Test student','Student1','student')
    portal.add_user('admin','Test admin','LongPassword123','admin')
    app=cloud.make_app('https://beta.example.test')
    def request(path,body=None,cookie='',csrf='',origin='https://beta.example.test'):
        env={};setup_testing_defaults(env)
        raw=json.dumps(body).encode() if body is not None else b''
        env.update(PATH_INFO=path,REQUEST_METHOD='POST' if body is not None else 'GET',HTTP_HOST='beta.example.test',HTTP_ORIGIN=origin,HTTP_COOKIE=cookie,HTTP_X_CWE_CSRF=csrf,CONTENT_TYPE='application/json',CONTENT_LENGTH=str(len(raw)),**{'wsgi.input':io.BytesIO(raw),'wsgi.url_scheme':'https'})
        out=[];result=b''.join(app(env,lambda status,headers:out.extend([int(status.split()[0]),dict(headers)])))
        return out[0],out[1],result
    with portal.connect() as c:
        for username in ('student','admin'):
            uid=c.execute('SELECT id FROM users WHERE username=?',(username,)).fetchone()['id']
            c.execute('INSERT INTO sessions VALUES(?,?,?,?)',(username+'-session',uid,username+'-csrf',9999999999))
    cookie='cwe_session=student-session';admin='cwe_session=admin-session'
    assert request('/my-library')[0]==303
    assert request('/my-library',cookie=admin)[0]==303
    status,headers,body=request('/my-library',cookie=cookie)
    assert status==200 and b'My Library' in body and b'study-clock.js' in body and "connect-src 'self'" in headers['Content-Security-Policy']
    assert request('/study-library.js')[0]==200
    assert request('/privacy')[0]==200
    assert b'Erase library and history' in body
    assert b'6 MB' in body
    assert request('/backend/study_library.py')[0]==404
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:z.writestr('word/document.xml','<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Study test notes.</w:t></w:r></w:p></w:body></w:document>')
    payload={'kind':'docx','data':base64.b64encode(buf.getvalue()).decode()}
    assert request('/api/library/extract',payload)[0]==403
    assert request('/api/library/extract',payload,admin,'admin-csrf')[0]==403
    assert request('/api/library/extract',payload,cookie,'wrong')[0]==403
    assert request('/api/library/extract',payload,cookie,'student-csrf','https://evil.example')[0]==403
    status,_,body=request('/api/library/extract',payload,cookie,'student-csrf')
    assert status==200 and json.loads(body)['text']=='Study test notes.'
    assert request('/api/library/extract',{'kind':'pdf','data':'bad'},cookie,'student-csrf')[0]==400
    assert request('/api/library/extract',{'kind':'html','data':'bad'},cookie,'student-csrf')[0]==400
    # Exercise a valid file exceeding the former gateway limit.
    large=io.BytesIO()
    with zipfile.ZipFile(large,'w') as z:
        z.writestr('word/document.xml','<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Large import.</w:t></w:r></w:p></w:body></w:document>')
        z.writestr('padding.bin',b'x'*(5*1024*1024))
    status,_,body=request('/api/library/extract',{'kind':'docx','data':base64.b64encode(large.getvalue()).decode()},cookie,'student-csrf')
    assert status==200 and json.loads(body)['text']=='Large import.',(status,body[:200])
    oversized={'kind':'docx','data':base64.b64encode(b'x'*(study_library.MAX_FILE+1)).decode()}
    assert request('/api/library/extract',oversized,cookie,'student-csrf')[0] in (400,413)
    assert request('/api/ai/ask',oversized,cookie,'student-csrf')[0]==413
    assert 'study_explain' not in portal.CACHE_MODES and 'study_quiz' not in portal.CACHE_MODES
    with patch.object(portal.ai_service,'configured',return_value=True):
        assert request('/api/ai/ask',{'mode':'study_explain','consent':False},cookie,'student-csrf')[0]==400
    # Make a tiny text PDF; offsets calculated from actual byte positions.
    stream=b'BT /F1 12 Tf 30 100 Td (Study PDF notes.) Tj ET'
    objs=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',b'<< /Length '+str(len(stream)).encode()+b' >>\nstream\n'+stream+b'\nendstream']
    pdf=bytearray(b'%PDF-1.4\n');offsets=[]
    for i,obj in enumerate(objs,1):
        offsets.append(len(pdf));pdf.extend(str(i).encode()+b' 0 obj\n'+obj+b'\nendobj\n')
    xref=len(pdf);pdf.extend(b'xref\n0 6\n0000000000 65535 f \n')
    for x in offsets:pdf.extend(f'{x:010d} 00000 n \n'.encode())
    pdf.extend(f'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode())
    status,_,body=request('/api/library/extract',{'kind':'pdf','data':base64.b64encode(pdf).decode()},cookie,'student-csrf')
    assert status==200 and 'Study PDF notes.' in json.loads(body)['text'],(status,body)
print('PASS: study library route, authorization, consent, bounded DOCX/PDF extraction')
