"""Transactional closure and export of an account. No password hashes in exports."""
import sqlite3, time, hashlib, json
SCHEMA="""CREATE TABLE IF NOT EXISTS retired_user_highwater(slot INTEGER PRIMARY KEY,highest INTEGER NOT NULL);"""
def create_user(c,username,name,password,role):
    # SQLite otherwise reuses the greatest deleted row ID, which is also a browser storage namespace.
    if isinstance(c,sqlite3.Connection):
        return c.execute('INSERT INTO users(id,username,name,password,role) SELECT max(COALESCE((SELECT max(id) FROM users),0),COALESCE((SELECT highest FROM retired_user_highwater WHERE slot=1),0))+1,?,?,?,? RETURNING id',(username,name,password,role)).fetchone()
    return c.execute('INSERT INTO users(username,name,password,role) VALUES(?,?,?,?) RETURNING id',(username,name,password,role)).fetchone()
def progress(c,uid):
    c.execute('DELETE FROM eli_reviews WHERE evidence_id IN (SELECT id FROM evidence WHERE user_id=?)',(uid,))
    c.execute('DELETE FROM reviews WHERE evidence_id IN (SELECT id FROM evidence WHERE user_id=?)',(uid,))
    c.execute('DELETE FROM evidence WHERE user_id=?',(uid,))
    c.execute('DELETE FROM backups WHERE user_id=?',(uid,))
    c.execute('DELETE FROM ai_response_cache WHERE user_id=?',(uid,))
def close(c,target,mode):
    uid=target['id']
    if target['role']=='admin':raise ValueError('Administrator accounts are protected.')
    if mode not in ('deactivate','reset','delete'):raise ValueError('Choose an account action.')
    if mode=='reset' and target['role']!='student':raise ValueError('Progress reset is for student accounts only.')
    c.execute('DELETE FROM sessions WHERE user_id=?',(uid,))
    for table in ('password_resets','recovery_enrollments','email_changes'):
        c.execute('DELETE FROM '+table+' WHERE user_id=?',(uid,))
    if mode=='deactivate':
        c.execute('INSERT INTO account_suspensions(user_id) VALUES(?) ON CONFLICT(user_id) DO NOTHING',(uid,))
        return
    progress(c,uid)
    if mode=='reset':return
    # Remove all known foreign-key dependents; in-flight inserts fail rather than resurrect deleted account data.
    c.execute('DELETE FROM reviews WHERE mentor_id=?',(uid,))
    profile=c.execute('SELECT email FROM account_profiles WHERE user_id=?',(uid,)).fetchone()
    for table in ('account_profiles','account_suspensions','email_admin_tests','google_identities','ai_test_accounts','activity_days'):
        c.execute('DELETE FROM '+table+' WHERE user_id=?',(uid,))
    c.execute('DELETE FROM admin_audit WHERE actor_id=? OR target_id=?',(uid,uid))
    for prefix in ('ai-user','ai-interview-evaluation','eli-review','review-submit','backup','library-extract','email-send','sessions-revoke','profile-name','profile-security','profile-email-send','mail-test','recovery-enroll-attempt','recovery-enroll-send','ai-provider-test','account-close'):
        c.execute('DELETE FROM limits WHERE bucket=?',(prefix+':'+str(uid),))
    for prefix in ('login-user','email-user'):
        c.execute('DELETE FROM limits WHERE bucket=?',(prefix+':'+hashlib.sha256(target['username'].encode()).hexdigest(),))
    if profile:
        for prefix in ('register-email','reset-mail','reset-attempt'):
            c.execute('DELETE FROM limits WHERE bucket=?',(prefix+':'+hashlib.sha256(profile['email'].encode()).hexdigest(),))
    if isinstance(c,sqlite3.Connection):
        c.execute('INSERT INTO retired_user_highwater(slot,highest) VALUES(1,?) ON CONFLICT(slot) DO UPDATE SET highest=max(retired_user_highwater.highest,excluded.highest)',(uid,))
    c.execute('DELETE FROM users WHERE id=?',(uid,))
def export(c,uid):
    account=c.execute('SELECT username,name,role FROM users WHERE id=?',(uid,)).fetchone()
    if not account:raise ValueError('Account unavailable.')
    profile=c.execute('SELECT email,email_verified FROM account_profiles WHERE user_id=?',(uid,)).fetchone()
    backup=c.execute('SELECT data,updated FROM backups WHERE user_id=?',(uid,)).fetchone()
    evidence=[]
    for r in c.execute('SELECT id,label,data,created FROM evidence WHERE user_id=? ORDER BY id',(uid,)).fetchall():
        item=dict(r);item['reviews']=[dict(x) for x in c.execute('SELECT feedback,created FROM reviews WHERE evidence_id=? ORDER BY id',(r['id'],)).fetchall()];item['eli_review']=[dict(x) for x in c.execute('SELECT feedback,source,created FROM eli_reviews WHERE evidence_id=?',(r['id'],)).fetchall()];evidence.append(item)
    return {'account':dict(account),'email':dict(profile) if profile else None,'backup':dict(backup) if backup else None,'submissions':evidence,'sign_in_days':[r['day'] for r in c.execute('SELECT day FROM activity_days WHERE user_id=? ORDER BY day',(uid,)).fetchall()],'generated_at':int(time.time())}
def page(target,u,E,form,field,google=False,admin=False):
    title='Manage @'+E(target['username']) if admin else 'Manage your account'
    h='<article class="card"><h2>'+title+'</h2><p>Choose what happens to the account and its progress. No action is taken until you confirm.</p>'
    if not admin:h+='<div class="actions"><a class="btn" href="/account-data/export">Export server progress and profile</a><button type="button" class="btn" data-account-export data-user="'+E(u['id'])+'">Export this browser’s local data</button></div>'
    h+='<p class="muted">Deactivation keeps progress and account details; an administrator can restore access. Permanent deletion removes the account, profile, cloud backup, submissions and associated feedback, sessions, identity links and account-specific activity from the active database. Mentor deletion also removes reviews authored by that mentor. Provider logs, backups and copies already downloaded may remain under their separate retention policies.</p>'
    h+='<p>Only the signed-in user’s current browser can be cleared by this page. Other devices and downloaded files must be cleared separately. Administrator deletion cannot erase a student’s device remotely.</p>'
    fields='<input type="hidden" name="target" value="'+E(target['username'])+'"><label for="closureMode">Choose action</label><select class="field" id="closureMode" name="mode" required><option value="">Choose an option</option><option value="deactivate">Deactivate account — retain data and progress</option>'
    if not admin and target['role']=='student':fields+='<option value="reset">Delete learning progress and library — keep account</option>'
    fields+='<option value="delete">Permanently delete account and server data</option></select>'
    if google and not admin:fields+='<p class="note">If you use Google only, sign out and sign in again with Google immediately before confirming (within five minutes). Or enter your current local password if you have one.</p><label for="closurePassword">Current local password (optional after recent sign-in)</label><input class="field" id="closurePassword" type="password" name="password" maxlength="128" autocomplete="current-password">'
    else:fields+=field('password','Your current password to confirm','password',128).replace('type="password"','type="password" autocomplete="current-password"')
    fields+='<label class="option" for="closureAck" style="display:flex;align-items:center;gap:12px;margin:18px 0;padding:12px"><input id="closureAck" type="checkbox" name="ack" value="yes" required style="width:22px;height:22px;flex:none"><span>I confirm the selected action. I understand deletion and reset cannot be undone.</span></label>'
    return h+form('/account-data',fields,u,'Confirm selected action').replace('<form method="post"', '<form data-account-action method="post"',1)+'<p><a class="btn" href="'+('/portal#accounts' if admin else '/profile')+'">Cancel</a></p></article><script defer src="/account-lifecycle.js"></script>'
