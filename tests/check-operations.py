"""Run with python tests/check-operations.py; no production database."""
import sys, tempfile, pathlib, os
os.environ.pop('DATABASE_URL',None)
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import portal
from backend import operations
with tempfile.TemporaryDirectory() as tmp:
    portal.DB=pathlib.Path(tmp)/'test.sqlite3'
    portal.init()
    portal.add_user('test_admin','Admin','LongTestPassword1','admin')
    portal.add_user('test_student','Student','Student1','student')
    with portal.connect() as c:
        a=c.execute("SELECT id FROM users WHERE username='test_admin'").fetchone()['id']
        s=c.execute("SELECT id FROM users WHERE username='test_student'").fetchone()['id']
        operations.audit(c,a,'account_suspend',s)
        c.execute("INSERT INTO platform_settings VALUES('announcement','<script>test</script>')")
    operations.record_login(portal.connect,s)
    operations.record_login(portal.connect,s)
    with portal.connect() as c:
        assert c.execute('SELECT count(*) AS n FROM activity_days').fetchone()['n']==1
        assert c.execute('SELECT count(*) AS n FROM admin_audit').fetchone()['n']==1
    u={'id':a,'role':'admin','csrf':'test'}
    page=operations.dashboard(portal.connect,u,portal.E,portal.form,portal.field)
    assert '&lt;script&gt;test&lt;/script&gt;' in page and '<script>test</script>' not in page
    assert operations.dashboard(portal.connect,{'role':'student'},portal.E,portal.form,portal.field)==''
    assert 'Sign out other sessions' in operations.session_panel(portal.connect,u,portal.E,portal.form,portal.field)
    assert operations.announcement(portal.connect)=='<script>test</script>'
print('operations checks passed')
