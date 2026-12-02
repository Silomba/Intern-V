"""Small additive operations tables. No credentials, messages or source in audit rows."""
import time, logging
SCHEMA="""CREATE TABLE IF NOT EXISTS activity_days(user_id INTEGER NOT NULL REFERENCES users(id),day BIGINT NOT NULL,PRIMARY KEY(user_id,day));
CREATE TABLE IF NOT EXISTS admin_audit(actor_id INTEGER NOT NULL REFERENCES users(id),action TEXT NOT NULL,target_id INTEGER,created BIGINT NOT NULL);
CREATE TABLE IF NOT EXISTS platform_settings(setting TEXT PRIMARY KEY,value TEXT NOT NULL);"""
def record_login(connect,uid):
    day=int(time.time())//86400
    try:
        with connect() as c:
            c.execute('INSERT INTO activity_days(user_id,day) VALUES(?,?) ON CONFLICT(user_id,day) DO NOTHING',(uid,day))
            c.execute('DELETE FROM activity_days WHERE day<?',(day-90,))
    except Exception:
        logging.warning('Login activity metric unavailable')
def audit(c,actor,action,target=None):
    now=int(time.time())
    c.execute('INSERT INTO admin_audit(actor_id,action,target_id,created) VALUES(?,?,?,?)',(actor,action,target,now))
    c.execute('DELETE FROM admin_audit WHERE created<?',(now-90*86400,))
def announcement(connect):
    with connect() as c:
        row=c.execute("SELECT value FROM platform_settings WHERE setting='announcement'").fetchone()
        return row['value'] if row else ''
def dashboard(connect,u,E,form,field):
    if u['role']!='admin':return ''
    day=int(time.time())//86400
    with connect() as c:
        counts=[c.execute('SELECT count(DISTINCT user_id) AS n FROM activity_days WHERE day>=?',(day-n+1,)).fetchone()['n'] for n in (1,7,30)]
        rows=c.execute('SELECT admin_audit.action,admin_audit.target_id,admin_audit.created,users.username FROM admin_audit JOIN users ON users.id=admin_audit.actor_id ORDER BY created DESC LIMIT 30').fetchall()
        backups=c.execute('SELECT count(*) AS n FROM backups').fetchone()['n']
    html='<section class="card admin-section" id="operations"><h2>Operations and audit</h2><p class="muted">Unique password sign-ins, UTC windows, collected from this release onward; not live presence or Google sign-ins.</p><div class="admin-metrics">'
    for label,count in zip(('Today','Last 7 days','Last 30 days','Accounts with cloud backup'),counts+[backups]):
        html+='<article class="admin-metric"><small>'+E(label)+'</small><strong>'+str(count)+'</strong></article>'
    html+='</div><h3>Workspace announcement</h3><p>Publish a plain-text service notice to signed-in students. Clear the field to remove the notice.</p>'+form('/admin-announcement','<label for="platform-message">Message (500 characters maximum)</label><textarea id="platform-message" name="message" maxlength="500" rows="3">'+E(announcement(connect))+'</textarea>',u,'Save announcement')
    html+='<h3>Recent administrator actions</h3><p class="muted">Last 30 recorded operations; retained for up to 90 days on writes. No passwords or email contents recorded.</p><div class="admin-table-wrap"><table><thead><tr><th>UTC</th><th>Actor</th><th>Action</th><th>Target ID</th></tr></thead><tbody>'
    for r in rows:
        html+='<tr><td>'+E(time.strftime('%Y-%m-%d %H:%M',time.gmtime(r['created'])))+'</td><td>'+E(r['username'])+'</td><td>'+E(r['action'])+'</td><td>'+E(r['target_id'] if r['target_id'] is not None else '—')+'</td></tr>'
    if not rows:html+='<tr><td colspan="4">No recorded actions yet.</td></tr>'
    return html+'</tbody></table></div></section>'
def session_panel(connect,u,E,form,field):
    with connect() as c:
        count=c.execute('SELECT count(*) AS n FROM sessions WHERE user_id=? AND expires>?',(u['id'],int(time.time()))).fetchone()['n']
    return '<hr class="divider"><h2>Session security</h2><p>Unexpired sessions: '+str(count)+'. You can sign out other devices while keeping this session.</p>'+form('/sessions-revoke',field('password','Current password to revoke other sessions','password',128),u,'Sign out other sessions')
