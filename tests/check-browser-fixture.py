"""Optional browser-fixture test: pip install playwright; playwright install chromium.
No navigation to local server; this intentionally omits CSP and mocks storage.
For full verification, also serve and open the real website locally.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
root=Path(__file__).resolve().parents[1]/'web'
with sync_playwright() as p:
    opts={'headless':True}; exe=os.environ.get('CHROMIUM_PATH')
    if exe:opts['executable_path']=exe
    b=p.chromium.launch(**opts);page=b.new_page(viewport={'width':1440,'height':900});page.set_default_timeout(5000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content((root/'index.html').read_text().replace('<meta http-equiv="Content-Security-Policy"','<meta data-disabled="Content-Security-Policy"').replace('defer src=','data-unused='));page.evaluate("Object.defineProperty(window,'localStorage',{value:{_data:{},getItem(k){return this._data[k]||null},setItem(k,v){this._data[k]=v}}});window.scrollTo=()=>{}")
    page.add_style_tag(content='\n'.join((root/css).read_text() for css in ['styles.css','easy-workplace.css','platform-upgrade.css']))
    for js in ['account.js','missions.js','projects.js','app.js','workplace.js','team-engine.js','ai-lab.js','onboarding.js','cloud-backup.js','easy-workplace.js','platform-upgrade.js']:page.add_script_tag(content=(root/js).read_text())
    def check_progress(done):
        bar=page.get_by_role('progressbar',name='Assignments completed',exact=True)
        total=int(bar.get_attribute('aria-valuemax'))
        assert bar.get_attribute('aria-valuenow')==str(done)
        assert bar.get_attribute('aria-valuetext')==f'{done} of {total} assignments complete'
        assert bar.is_visible()
        fill=bar.locator('.assignment-progress-fill')
        if done==0:
            assert fill.count()==0
        else:
            assert abs(fill.bounding_box()['width']-bar.bounding_box()['width']*done/total)<1
            color='rgb(168, 183, 255)' if page.locator('html').get_attribute('data-theme')=='dark' else 'rgb(32, 91, 70)'
            assert fill.evaluate('(el)=>getComputedStyle(el).backgroundColor')==color

    page.locator('#moreNav summary').click()
    assert 'Welcome,' in page.locator('h1').inner_text()
    assert page.locator('.home-next .eyebrow').inner_text()=='First assignment'
    assert page.locator('.home-next [data-open]').inner_text()=='Start new assignment'
    # Rendering Home and allocating an untouched record must not count as starting.
    page.evaluate('record(recommend());render("home")')
    assert page.locator('.home-next [data-open]').inner_text()=='Start new assignment'
    saved_state=page.evaluate('JSON.stringify(state)')
    page.locator('.home-next [data-open]').click()
    assert page.evaluate('view==="workspace"&&status(mission(state.current))==="In progress"')
    page.locator('[data-view="home"]').click()
    assert page.locator('.home-next [data-open]').inner_text()=='Continue assignment'
    assert page.locator('.home-next .eyebrow').inner_text()=='Assignment in progress'
    page.evaluate('record(recommend()).status="Needs revision";render("home")')
    assert page.locator('.home-next [data-open]').inner_text()=='Revise assignment'
    assert page.locator('.home-next .eyebrow').inner_text()=='Needs revision'
    page.evaluate('record(recommend()).status="Complete";render("home")')
    assert page.locator('.home-next [data-open]').inner_text()=='Start new assignment'
    check_progress(1)
    page.evaluate('MISSIONS.forEach(m=>record(m).status="Complete");render("home")')
    assert page.locator('.home-next [data-open]').inner_text()=='Review assignment'
    check_progress(page.evaluate('MISSIONS.length'))
    page.evaluate('(saved)=>{state=JSON.parse(saved);save();render("home")}',saved_state)
    assert page.locator('.home-next .primary').count()==1
    check_progress(0)
    assert not page.locator('#homeStudy a[href="/my-library"]').is_visible()
    page.locator('#homeStudy summary').focus()
    page.keyboard.press('Enter')
    assert page.locator('#homeStudy a[href="/my-library"]').is_visible()
    assert page.locator('#homeStudy [data-go="interview"]').is_visible()
    page.locator('#homeStudy summary').click()
    page.locator('#homeTeam summary').click()
    assert page.locator('#homeTeam [data-go="incident"]').is_visible()
    page.locator('#homeTeam summary').click()
    page.locator('.home-next [data-go="backlog"]').click()
    assert page.get_by_role('heading',name='Assignments',exact=True).is_visible()
    assert page.locator('[data-view="backlog"]').get_attribute('aria-current')=='page'
    page.locator('[data-view="home"]').click()
    page.locator('.home-progress [data-go="skills"]').click()
    assert page.locator('[data-view="skills"]').get_attribute('aria-current')=='page'
    page.locator('[data-view="home"]').click()
    page.set_viewport_size({'width':320,'height':667})
    start_box=page.locator('.home-next [data-open]').bounding_box()
    assert 0<=start_box['y'] and start_box['y']+start_box['height']<page.locator('.mobile-tabs').bounding_box()['y']
    assert page.evaluate('document.documentElement.scrollWidth===window.innerWidth')
    assert page.locator('.mobile-tabs button').all_text_contents()==['Home','Assignments','Projects','Progress']
    page.locator('.mobile-tabs [data-go="backlog"]').click()
    assert page.get_by_role('heading',name='Assignments',exact=True).is_visible()
    page.locator('.mobile-tabs [data-go="home"]').click()
    page.locator('#headerAccount summary').click()
    page.locator('[data-iv-theme]').click()
    assert page.locator('html').get_attribute('data-theme')=='dark'
    assert page.locator('.home-next').evaluate('(el)=>getComputedStyle(el).borderInlineStartColor')=='rgb(168, 183, 255)'
    assert not page.locator('#homeTeam [data-go="incident"]').is_visible()
    check_progress(0)
    page.evaluate('MISSIONS.slice(0,12).forEach(m=>record(m).status="Complete");render("home")')
    check_progress(12)
    page.evaluate('MISSIONS.forEach(m=>record(m).status="Complete");render("home")')
    check_progress(page.evaluate('MISSIONS.length'))
    page.evaluate('(saved)=>{state=JSON.parse(saved);save();render("home")}',saved_state)
    page.set_viewport_size({'width':1440,'height':900})
    page.locator('#headerAccount summary').click();assert page.locator('#headerAccount').evaluate('(el)=>el.open');page.keyboard.press('Escape');assert not page.locator('#headerAccount').evaluate('(el)=>el.open')
    page.locator('[data-view="ai-tools"]').click();assert page.locator('.ai-hub-card').count()==3
    assert not page.locator('.ai-hub-card .ux-detail p').first.is_visible()
    page.locator('.ai-hub-card .ux-detail summary').first.click()
    assert page.locator('.ai-hub-card .ux-detail p').first.is_visible()
    assert page.locator('[data-view="ai"], [data-view="interview"], [data-view="reviews"]').count()==0
    assert page.locator('#content [data-go="ai"]').count()==1 and page.locator('#content [data-go="interview"]').count()==1
    page.locator('[data-view="roadmap"]').click()
    assert page.locator('.learn-week').count()==12
    assert page.locator('.learn-phase').count()==3
    assert page.locator('.learn-week[data-learn-week="0"] .learn-reading').is_visible()
    page.locator('#learnFilter').select_option('completed');assert page.locator('.learn-week').count()==0
    page.locator('[data-learn-all]').click();assert page.locator('.learn-week').count()==12
    page.locator('[data-learn-toggle="1"]').click();assert page.locator('#learn-body-1').is_visible()
    page.locator('[data-learn-toggle="1"]').click();assert not page.locator('#learn-body-1').is_visible()
    page.locator('[data-learn-jump="0"]').click();assert page.locator('#learn-body-0').is_visible()
    page.locator('#learn-body-0 [data-open="ENG-101"]').click();assert page.evaluate('view==="workspace"&&state.current==="ENG-101"')
    for v in ['inbox','roadmap','projects','backlog','sprint','incident','team','skills','library','portfolio','settings','home']:
        page.locator(f'[data-view="{v}"]').click();assert page.locator('h1').count()==1,v
    page.locator('[data-view="projects"]').click();page.locator('[data-work="repo"][data-val="campusflow"]').click();page.locator('[data-work="repotest"]').click();page.wait_for_function('R(P(state.repo)).tests!==null');assert page.evaluate('R(P(state.repo)).tests.some(t=>!t.pass)')
    page.locator('[data-work="file"][data-val="service.js"]').click();page.locator('#repoCode').fill(page.evaluate('PROJECTS[0].fix["service.js"]'));page.locator('[data-work="repotest"]').click();page.wait_for_function('R(P(state.repo)).tests?.every(t=>t.pass)')
    page.locator('[data-work="preview"]').click();page.wait_for_function('R(P(state.repo)).preview!==null');assert '201' in page.evaluate('R(P(state.repo)).preview.text')
    page.locator('input[name="repoDecision"][value="1"]').check();page.locator('#repoNotes').fill('Root cause: missing eligibility and capacity checks. Added service validation and verified regression tests.');page.locator('#commitMessage').fill('fix: validate eligibility');page.locator('[data-work="commit"]').click();page.locator('[data-work="reviewrepo"]').click();assert page.get_by_text('Review passed',exact=True).count();assert page.evaluate('state.teamSim.events.some(e=>e.id==="campusflow-handoff")')
    page.locator('[data-view="incident"]').click()
    for k in ['logs','metrics','changes']:page.locator(f'[data-work="inspect"][data-val="{k}"]').click()
    page.locator('[data-work="mitigate"][data-val="rollback"]').click();page.locator('[data-work="verify"]').click();page.locator('#incidentReport').fill('A leaked handle exhausted the pool after deployment. Rolled back and verified recovery. Add lifecycle tests and alerts.');page.locator('[data-work="closeincident"]').click();assert page.get_by_text('Incident closed',exact=True).count()
    page.locator('[data-view="ai-tools"]').click();page.locator('#content [data-go="interview"]').click()
    page.locator('[data-work="interviewstart"]').click()
    assert page.get_by_text('Offline · Question 1 of 10',exact=True).count()==1
    sound=page.locator('[data-work="interviewsound"]')
    assert sound.get_attribute('aria-pressed')=='true'
    sound.click();assert sound.get_attribute('aria-pressed')=='false'
    assert page.evaluate("localStorage.getItem(KEY+'::interview-sound')")=='off'
    sound.click();assert sound.get_attribute('aria-pressed')=='true'
    assert page.locator('.interview-question').count()==1 and page.locator('.ai-shortcut').count()==0
    page.locator('[data-work="interviewnext"]').click()
    assert page.get_by_text('Offline · Question 1 of 10',exact=True).count()==1
    page.locator('#interviewAnswer').fill('A stack uses LIFO; a queue uses FIFO.')
    page.locator('[data-work="interviewnext"]').click()
    assert page.locator('.interview-feedback').count()==1
    assert page.get_by_text('Model answer',exact=True).count()==1
    page.locator('[data-work="interviewcontinue"]').click()
    assert page.get_by_text('Offline · Question 2 of 10',exact=True).count()==1
    assert page.evaluate('state.interview.cs01.answer.includes("LIFO")')
    page.locator('#interviewAnswer').fill('My draft response')
    page.locator('[data-view="home"]').click();page.locator('[data-view="ai-tools"]').click();page.locator('#content [data-go="interview"]').click()
    assert page.locator('#interviewAnswer').input_value()=='My draft response'
    for _ in range(9):page.locator('[data-work="interviewskip"]').click()
    assert page.get_by_text('Interview complete',exact=True).count()==1
    assert page.evaluate('interviewCount()===1')
    assert page.locator('.interview-report-score').count()==1
    assert page.evaluate('state.interviewSession.answers.length===10')
    page.locator('[data-work="interviewstart"]').click()
    assert page.get_by_text('Offline · Question 1 of 10',exact=True).count()==1
    assert page.evaluate('state.interviewSession.ids[0]==="cs06"')
    # Mock live provider: verify the next request includes the preceding answer.
    page.evaluate("""()=>{window.CWE_ACCOUNT={id:1,name:'Fixture'};window.confirm=()=>true;window.interviewRequests=[];window.fetch=async(url,opt)=>{if(url.endsWith('/status'))return {ok:true,json:async()=>({enabled:true,csrf:'fixture'})};const sent=JSON.parse(opt.body);window.interviewRequests.push(sent);if(sent.mode==='interview_evaluation')return {ok:true,json:async()=>({evaluation:{score:90,feedback:'Correct techniques.',modelAnswer:'Chaining and open addressing handle collisions.',improvement:'Explain trade-offs.'},provider:'mock',model:'mock'})};return {ok:true,json:async()=>({question:sent.context.number===1?'How does a hash table handle collisions?':'When would you prefer a tree to a hash table?',topic:'Data structures',difficulty:sent.context.number===1?'foundation':'intermediate',model:'mock'})}};state.interviewActive='live';state.liveInterview={questions:[],answers:[],index:0,draft:'',roundId:'fixture'};render();}""")
    page.locator('[data-work="interviewretry"]').click()
    page.get_by_text('How does a hash table handle collisions?',exact=True).wait_for()
    page.locator('#interviewAnswer').fill('Live draft before switching')
    page.locator('[data-work="interviewsource"][data-val="local"]').click()
    assert page.get_by_text('Offline · Question 1 of 10',exact=True).count()==1
    page.locator('#interviewAnswer').fill('Local draft before switching')
    page.locator('[data-work="interviewsource"][data-val="live"]').click()
    assert page.get_by_text('How does a hash table handle collisions?',exact=True).count()==1
    assert page.locator('#interviewAnswer').input_value()=='Live draft before switching'
    assert page.evaluate('interviewRequests.length===1')
    page.locator('[data-work="interviewsource"][data-val="local"]').click()
    assert page.locator('#interviewAnswer').input_value()=='Local draft before switching'
    page.locator('[data-work="interviewsource"][data-val="live"]').click()
    page.locator('#interviewAnswer').fill('Use chaining or open addressing.')
    page.locator('[data-work="interviewlivenext"]').click()
    page.locator('.interview-feedback').wait_for()
    assert page.locator('.interview-feedback').get_by_text('90%',exact=True).count()==1
    assert page.evaluate('interviewRequests[1].mode==="interview_evaluation"')
    page.locator('[data-work="interviewcontinue"]').click()
    page.get_by_text('When would you prefer a tree to a hash table?',exact=True).wait_for()
    assert page.evaluate('interviewRequests[2].context.recentAnswers[0].answer==="Use chaining or open addressing."')
    assert page.evaluate('interviewRequests[2].context.previousQuestions.includes("How does a hash table handle collisions?")')
    page.evaluate("()=>{window.fetch=async(url,opt)=>url.endsWith('/status')?{ok:true,json:async()=>({enabled:true,csrf:'fixture'})}:{ok:false,json:async()=>({error:'Mock quota exhausted'})};}")
    page.locator('[data-work="interviewliveskip"]').click()
    page.get_by_text('Mock quota exhausted',exact=True).wait_for()
    assert page.locator('[data-work="interviewretry"]').count()==1
    assert page.locator('[data-work="interviewstart"]').count()==1
    assert page.evaluate('JSON.parse(localStorage.getItem(KEY)).repos.campusflow.reviews[0].complete');assert not errors,errors
    b.close();print('PASS: navigation, browser Worker, starter failure, repair, preview, review, incident, mocked storage.')
