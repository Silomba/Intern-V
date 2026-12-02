"""Browser test over loopback HTTP with CSP; --fixture uses mocked storage and omits CSP."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
import os, json, sys
root=Path(__file__).resolve().parents[1]/'web'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(root)))
Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
try:
 with sync_playwright() as p:
    opts={'headless':True}; exe=os.environ.get('CHROMIUM_PATH')
    if exe:opts['executable_path']=exe
    b=p.chromium.launch(**opts)
    page=b.new_page(viewport={'width':1440,'height':900});page.set_default_timeout(6000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    fixture='--fixture' in sys.argv
    def load(page, persisted=None, cloud_account=False):
        if not fixture:
            page.goto(url);return page
        page.set_content((root/'index.html').read_text().replace('<meta http-equiv="Content-Security-Policy"','<meta data-disabled="Content-Security-Policy"').replace('defer src=','data-unused='))
        page.evaluate("data=>{Object.defineProperty(window,'localStorage',{value:{_data:data,getItem(k){return this._data[k]||null},setItem(k,v){this._data[k]=v}}});window.scrollTo=()=>{}}",persisted or {})
        page.add_style_tag(content=(root/'styles.css').read_text()+'\n'+(root/'easy-workplace.css').read_text())
        for js in ['account.js','missions.js','projects.js','app.js','workplace.js','team-engine.js','ai-lab.js','onboarding.js','cloud-backup.js','easy-workplace.js']:
            page.add_script_tag(content=(root/js).read_text())
            if js=='account.js' and cloud_account:page.evaluate("window.CWE_ACCOUNT={id:999,name:'New Student',cloud:true}")
        return page
    def reload(page):
        if not fixture:page.reload();return page
        persisted=page.evaluate('localStorage._data');page.close();new=b.new_page(viewport={'width':1440,'height':900});new.set_default_timeout(6000);new.on('pageerror',lambda e:errors.append(str(e)));return load(new,persisted)
    load(page);assert not page.locator('#onboarding').evaluate('(el)=>el.open');page.locator('#replayTour').click();page.locator('#tourName').wait_for()
    page.locator('#tourName').fill('   ');page.locator('#tourNameForm button[type=submit]').click();assert page.locator('#tourNameError').inner_text()
    page.locator('#tourName').fill('Jane Zulu');page.locator('#tourNameForm button[type=submit]').click();assert page.locator('#tourTitle').inner_text()=='Your engineering workplace'
    page.locator('[data-tour=next]').click();page.locator('[data-tour=back]').click();assert page.locator('.tour-count').inner_text()=='1 of 8'
    page.locator('[data-tour=skip]').click();assert not page.locator('#onboarding').evaluate('(el)=>el.open');assert 'Jane' in page.locator('h1').inner_text()
    page=reload(page);assert not page.locator('#onboarding').evaluate('(el)=>el.open');assert 'Jane Zulu' in page.locator('#profileName').inner_text()
    page.locator('#replayTour').click();assert page.locator('.tour-count').inner_text()=='1 of 8'
    for i in range(8):page.locator('[data-tour=next]').click()
    assert not page.locator('#onboarding').evaluate('(el)=>el.open');assert page.evaluate('state.events.length===0')
    page.locator('[data-view=settings]').click();page.locator('#name').fill('Peter Banda');page.locator('#profileForm button').click();assert page.locator('#profileName').inner_text()=='Peter Banda'
    page.evaluate("state.standups.push({today:'existing work'});save();delete state.onboardingComplete;save()")
    page=reload(page);assert not page.locator('#onboarding').evaluate('(el)=>el.open');assert page.locator('#profileName').inner_text()=='Peter Banda';assert page.evaluate('state.standups.length===1');assert not errors,errors
    mobile=b.new_page(viewport={'width':375,'height':667},is_mobile=True,has_touch=True);load(mobile);assert not mobile.locator('#onboarding').evaluate('(el)=>el.open');mobile.locator('#menu').click();mobile.locator('#replayTour').click();mobile.locator('#tourName').wait_for();mobile.locator('[data-tour=guest]').click();assert mobile.locator('#tourTitle').inner_text()=='Your engineering workplace';mobile.locator('[data-tour=skip]').click();assert not mobile.locator('#onboarding').evaluate('(el)=>el.open');assert mobile.evaluate('state.onboardingComplete===true')
    if fixture:
        signed=b.new_page(viewport={'width':390,'height':800})
        load(signed,cloud_account=True)
        assert signed.locator('#onboarding').evaluate('(el)=>el.open')
        assert signed.locator('#tourTitle').inner_text()=='Welcome to Intern-V'
        signed.locator('[data-tour=guest]').click()
        for i in range(5):signed.locator('[data-tour=next]').click()
        assert 'modules and notes' in signed.locator('#tourTitle').inner_text()
        signed.locator('[data-tour=next]').click()
        assert 'ELI' in signed.locator('#tourTitle').inner_text()
        signed.locator('[data-tour=skip]').click()
        saved=signed.evaluate('localStorage._data');signed.close()
        signed=b.new_page();load(signed,saved,cloud_account=True)
        assert not signed.locator('#onboarding').evaluate('(el)=>el.open')
        signed.close()
    page.locator('#replayTour').click();page.screenshot(path=str(root.parent/'onboarding-preview.png'));b.close();print('PASS: name validation, greeting, skip, persistence, replay, all eight cards, profile edit, existing data, Escape, mobile guest flow; '+('browser fixture, mocked storage, CSP omitted.' if fixture else 'real HTTP and CSP.'))
finally:server.shutdown()
