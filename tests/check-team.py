"""Team workflows: fixture by default; --http checks real HTTP and CSP."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
import os,sys
root=Path(__file__).resolve().parents[1]
http='--http' in sys.argv
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
try:
 with sync_playwright() as p:
    opts={'headless':True};exe=os.environ.get('CHROMIUM_PATH')
    if exe:opts['executable_path']=exe
    b=p.chromium.launch(**opts); page=b.new_page(viewport={'width':1440,'height':950});page.set_default_timeout(6000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    def load(page,persisted=None):
        if http:page.goto(f'http://127.0.0.1:{server.server_port}/');return
        page.set_content((root/'index.html').read_text().replace('<meta http-equiv="Content-Security-Policy"','<meta data-disabled="Content-Security-Policy"').replace('defer src=','data-unused='))
        page.evaluate("data=>{Object.defineProperty(window,'localStorage',{value:{_data:data,getItem(k){return this._data[k]||null},setItem(k,v){this._data[k]=v}}});window.scrollTo=()=>{}}",persisted or {})
        page.add_style_tag(content=(root/'styles.css').read_text()+'\n'+(root/'easy-workplace.css').read_text())
        for js in ['account.js','missions.js','projects.js','app.js','workplace.js','team-engine.js','ai-lab.js','onboarding.js','cloud-backup.js','easy-workplace.js']:page.add_script_tag(content=(root/js).read_text())
    load(page);page.locator('#replayTour').click();page.locator('#tourName').fill('Jane');assert page.locator('#tourMode').input_value()=='solo';page.locator('#tourNameForm button[type=submit]').click();page.locator('[data-tour=skip]').click();page.locator('#moreNav summary').click();page.locator('[data-view=team]').click();assert page.get_by_text('Solo internship',exact=True).count()>=1
    assert page.evaluate('state.teamSim.events.length===2');page.locator('[data-team=readall]').click();assert page.evaluate('state.teamSim.read.length===2')
    page.locator('#internshipMode').select_option('collaborative');assert page.get_by_text('External collaboration workflow').count();page.locator('#internshipMode').select_option('mentored');assert page.get_by_text('Human review workflow').count();page.locator('#internshipMode').select_option('solo')
    f=page.locator('[data-meeting=planning]');f.locator('input[value="0"]').check();f.locator('textarea').fill('Keep the fix focused and estimate the waitlist separately.');f.locator('button').click();assert page.evaluate('state.teamSim.meetings.planning.choice===0');assert page.evaluate('state.teamSim.events.some(e=>e.id==="scope-change")')
    page.locator('#changeNotes').fill('Notify the registrar and schedule a separate estimate.');page.locator('#changeForm button').click();assert page.evaluate('state.teamSim.change.choice==="defer"')
    page.locator('[data-team=merge-start]').click();page.locator('#mergeNotes').fill('Preserve the QA status and internal warning together.');page.locator('[data-team=merge-check]').click();assert not page.evaluate('state.teamSim.merge.resolved')
    page.locator('#mergeText').fill('function releaseLabel(version) {\n  return `CampusFlow ${version} / QA checked / internal only`;\n}');page.locator('[data-team=merge-check]').click();assert page.evaluate('state.teamSim.merge.resolved')
    page.locator('#escRisk').select_option('Release blocked');page.locator('#escEvidence').fill('Regression tests fail and release capacity checks need review.');page.locator('#escalateForm button').click();assert page.evaluate('state.teamSim.escalations.length===1')
    page.evaluate('document.scrollingElement.scrollTop=0');page.screenshot(path=str(root.parent/'team-preview.png'))
    page.locator('[data-view=projects]').click();page.locator('[data-work=repo][data-val=campusflow]').click();page.locator('[data-work=repotest]').click();page.wait_for_function('state.teamSim.events.some(e=>e.id==="campusflow-fails")');page.locator('[data-view=inbox]').click();page.locator('#teamContext').select_option('campusflow');page.locator('#mentorText').fill('Why are the tests failing?');page.locator('#mentorForm button').click();assert 'current visible regression checks fail' in page.evaluate('state.messages.at(-1).text')
    page.locator('[data-view=team]').click();page.locator('#internshipMode').select_option('mentored');page.locator('#yesterday').fill('Investigated failing tests');page.locator('#today').fill('Repair the defect');page.locator('#blockers').fill('Need transaction guidance');page.locator('#standupForm button').click();assert page.evaluate('state.teamSim.events.some(e=>e.id.startsWith("blocker-"))')
    if http:page.reload()
    else:
        persisted=page.evaluate('localStorage._data');page.close();page=b.new_page();page.on('pageerror',lambda e:errors.append(str(e)));load(page,persisted)
    assert page.evaluate('state.teamSim.merge.resolved && state.internshipMode==="mentored" && state.standups.length===1 && state.teamSim.change.choice==="defer"');assert not errors,errors
    b.close();print('PASS: mode choice, read state, meetings, change request, merge rejection and acceptance, escalation, test-triggered updates, project-aware mentor, blocker events, reload persistence; '+('HTTP/CSP' if http else 'mocked storage and CSP omitted'))
finally:server.shutdown()
